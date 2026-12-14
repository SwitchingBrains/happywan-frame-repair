"""Portable Windows interface for targeted HappyWan frame repair."""
import ctypes
from ctypes import wintypes
import os
from pathlib import Path
import queue
import sys
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from repair import EXPORT_QUALITIES, STRENGTHS, Cancelled, Runner, analyse, repair


def install_drop(root, receive):
    """Receive Explorer file drops on Tk's native top-level window."""
    user = ctypes.WinDLL('user32')
    shell = ctypes.WinDLL('shell32')
    hwnd_type = wintypes.HWND
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, hwnd_type, wintypes.UINT,
                                      wintypes.WPARAM, wintypes.LPARAM)
    user.GetAncestor.argtypes = [hwnd_type, wintypes.UINT]
    user.GetAncestor.restype = hwnd_type
    user.SetWindowLongPtrW.argtypes = [hwnd_type, ctypes.c_int, ctypes.c_void_p]
    user.SetWindowLongPtrW.restype = ctypes.c_void_p
    user.CallWindowProcW.argtypes = [ctypes.c_void_p, hwnd_type, wintypes.UINT,
                                    wintypes.WPARAM, wintypes.LPARAM]
    user.CallWindowProcW.restype = ctypes.c_ssize_t
    shell.DragAcceptFiles.argtypes = [hwnd_type, wintypes.BOOL]
    shell.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT,
                                    wintypes.LPWSTR, wintypes.UINT]
    shell.DragQueryFileW.restype = wintypes.UINT
    shell.DragFinish.argtypes = [wintypes.HANDLE]
    root.update_idletasks()
    hwnd = user.GetAncestor(root.winfo_id(), 2)

    @callback_type
    def wndproc(handle, message, wparam, lparam):
        if message != 0x0233:
            return user.CallWindowProcW(original, handle, message, wparam, lparam)
        try:
            if shell.DragQueryFileW(wparam, 0xFFFFFFFF, None, 0) == 1:
                length = shell.DragQueryFileW(wparam, 0, None, 0)
                path = ctypes.create_unicode_buffer(length + 1)
                shell.DragQueryFileW(wparam, 0, path, length + 1)
                pending = path.value
                root.after_idle(receive, pending)
            else:
                root.after_idle(receive, '')
        finally:
            shell.DragFinish(wparam)
        return 0

    original = user.SetWindowLongPtrW(hwnd, -4, ctypes.cast(wndproc, ctypes.c_void_p))
    if not original:
        raise OSError('Could not register the Windows file drop handler.')
    root.drop_callback = wndproc
    shell.DragAcceptFiles(hwnd, True)

    def uninstall():
        shell.DragAcceptFiles(hwnd, False)
        user.SetWindowLongPtrW(hwnd, -4, original)

    return uninstall


def make_runner():
    base = getattr(sys, '_MEIPASS', None)
    if base is None and (Path(__file__).parent / 'ffmpeg.exe').is_file():
        base = Path(__file__).resolve().parent
    if base is None:
        return Runner()
    suffix = '.exe' if os.name == 'nt' else ''
    return Runner(str(Path(base) / f'ffmpeg{suffix}'), str(Path(base) / f'ffprobe{suffix}'))


class App:
    def __init__(self, root):
        self.root = root
        self.runner = None
        self.source = None
        self.result = None
        self.export = None
        self.output_directory = None
        self.closing = False
        self.events = queue.SimpleQueue()
        root.title('HappyWan Frame Repair')
        root.minsize(580, 520)
        root.protocol('WM_DELETE_WINDOW', self.close)
        panel = ttk.Frame(root, padding=24)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='HappyWan Frame Repair',
                  font=('Segoe UI', 20, 'bold')).pack(anchor='w')
        ttk.Label(panel, text='Drop one MP4 anywhere in this window.').pack(anchor='w', pady=(5, 16))
        self.info = tk.StringVar(value='No clip loaded')
        ttk.Label(panel, textvariable=self.info, wraplength=515,
                  justify='left').pack(anchor='w', pady=(0, 12))
        strengths = ttk.LabelFrame(panel, text='Repair strength', padding=(10, 4))
        strengths.pack(fill='x', pady=(0, 12))
        self.strength = tk.StringVar(value='Medium')
        self.strength_buttons = []
        for name in STRENGTHS:
            button = ttk.Radiobutton(strengths, text=name, value=name,
                                     variable=self.strength, command=self.update_buttons)
            button.pack(side='left', padx=(0, 10))
            self.strength_buttons.append(button)
        ttk.Label(panel, text='Higher repair strength can reduce picture quality, especially in fast motion.',
                  wraplength=515).pack(anchor='w', pady=(0, 8))
        quality_row = ttk.Frame(panel)
        quality_row.pack(fill='x', pady=(0, 10))
        ttk.Label(quality_row, text='Export quality').pack(side='left', padx=(0, 8))
        self.quality = tk.StringVar(value='Standard')
        self.quality_picker = ttk.Combobox(quality_row, textvariable=self.quality,
                                           values=list(EXPORT_QUALITIES), state='readonly',
                                           width=12)
        self.quality_picker.pack(side='left')
        ttk.Label(quality_row, text='High uses less compression and makes larger files.').pack(
            side='left', padx=(8, 0))
        destination = ttk.Frame(panel)
        destination.pack(fill='x', pady=(0, 10))
        self.output_label = tk.StringVar(value='Output: Same folder as source')
        ttk.Label(destination, textvariable=self.output_label, wraplength=290).pack(side='left')
        self.reset_output = ttk.Button(destination, text='Use source folder', command=self.use_source)
        self.reset_output.pack(side='right', padx=(6, 0))
        self.choose_output = ttk.Button(destination, text='Change folder…', command=self.choose_folder)
        self.choose_output.pack(side='right')
        self.selection = tk.StringVar()
        ttk.Label(panel, textvariable=self.selection).pack(anchor='w', pady=(0, 8))
        self.status = tk.StringVar(value='')
        ttk.Label(panel, textvariable=self.status, wraplength=515,
                  justify='left').pack(anchor='w', pady=(0, 12))
        self.bar = ttk.Progressbar(panel, maximum=100, mode='determinate')
        self.bar.pack(fill='x', pady=(0, 16))
        row = ttk.Frame(panel)
        row.pack(anchor='w')
        self.browse = ttk.Button(row, text='Browse…', command=self.choose)
        self.fix = ttk.Button(row, text='Repair at 24 fps', command=self.save)
        self.stop = ttk.Button(row, text='Cancel', command=self.cancel)
        self.folder = ttk.Button(row, text='Open output folder', command=self.open_folder)
        for button in (self.browse, self.fix, self.stop, self.folder):
            button.pack(side='left', padx=(0, 6))
        self.update_buttons()
        self.remove_drop = lambda: None
        if os.name == 'nt':
            try:
                self.remove_drop = install_drop(root, self.load)
            except OSError as error:
                self.status.set(f'{error} Use Browse to open a clip.')
        root.after(60, self.poll)

    def update_buttons(self):
        busy = self.runner is not None
        self.browse.configure(state='disabled' if busy else 'normal')
        self.quality_picker.configure(state='disabled' if busy else 'readonly')
        self.choose_output.configure(state='normal' if self.source and not busy else 'disabled')
        self.reset_output.configure(state='normal' if self.output_directory and not busy else 'disabled')
        self.stop.configure(state='normal' if busy else 'disabled')
        for button in self.strength_buttons:
            button.configure(state='disabled' if busy else 'normal')
        eligible = []
        self.selection.set('')
        if self.result and self.result['phase'] is not None:
            _, _, eligible = self.result['choices'][self.strength.get()]
            self.selection.set(f'{len(eligible):,} of {len(self.result["times"]):,} frames will be replaced')
        self.fix.configure(state='normal' if not busy and eligible else 'disabled')
        self.folder.configure(state='normal' if self.export and not busy and
                              (os.name == 'nt' or sys.platform == 'darwin') else 'disabled')

    def choose(self):
        path = filedialog.askopenfilename(filetypes=[('MP4 video', '*.mp4')])
        if path:
            self.load(path)

    def load(self, path):
        if self.runner or self.closing:
            return
        if not path or Path(path).suffix.lower() != '.mp4' or not Path(path).is_file():
            self.status.set('Choose one local MP4.')
            return
        self.source = Path(path).resolve()
        self.result = None
        self.export = None
        self.use_source()
        self.info.set(self.source.name)
        self.start('analyse', lambda runner, progress: analyse(runner, self.source, progress))

    def choose_folder(self):
        path = filedialog.askdirectory(initialdir=self.output_directory or self.source.parent,
                                       mustexist=True)
        if path:
            self.output_directory = Path(path)
            self.output_label.set(f'Output: {self.output_directory}')
            self.update_buttons()

    def use_source(self):
        self.output_directory = None
        self.output_label.set('Output: Same folder as source')
        self.update_buttons()

    def save(self):
        strength = self.strength.get()
        crf = EXPORT_QUALITIES[self.quality.get()]
        _, observed, eligible = self.result['choices'][strength]
        selected = {**self.result, 'eligible': eligible}
        folder = self.output_directory or self.source.parent
        stem = f'{self.source.stem}_repaired_{strength.lower()}_24fps'
        target = folder / f'{stem}.mp4'
        suffix = 2
        while target.exists():
            target = folder / f'{stem}_{suffix}.mp4'
            suffix += 1

        def export(runner, progress):
            repair(runner, self.source, target, selected, progress, crf=crf)
            return target, len(eligible), len(observed) - len(eligible)

        self.start('repair', export)

    def start(self, action, work):
        self.runner = make_runner()
        runner = self.runner
        self.bar.configure(value=0)
        self.status.set('Analysing cadence…' if action == 'analyse' else 'Interpolating frames…')
        self.update_buttons()

        def run():
            try:
                result = work(runner, lambda value: self.events.put(('progress', value)))
                self.events.put((action, result))
            except Exception as error:
                if isinstance(error, Cancelled) or runner.cancelled.is_set():
                    self.events.put(('error', 'Cancelled.'))
                else:
                    self.events.put(('error', str(error)))

        threading.Thread(target=run).start()

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get_nowait()
            if kind == 'progress':
                self.bar.configure(value=value)
                continue
            self.runner = None
            if self.closing:
                self.close()
                return
            if kind == 'analyse':
                self.result = value
                video = value['video']
                seconds = float(video.get('duration', len(value['times']) / float(value['fps'] or 24)))
                cadence = value['cadence'] or 'No confirmed repairable cadence'
                self.info.set(f'{self.source.name}\n{float(value["fps"]):.3f} fps  ·  '
                              f'{seconds:.3f} s  ·  {len(value["times"])} frames\n{cadence}')
                self.status.set(value['reason'] or 'Ready to repair at 24 fps.')
            elif kind == 'repair':
                self.export, count, skipped = value
                self.status.set(f'Saved {self.export.name}\n{count} frames replaced · {skipped} skipped')
            else:
                self.status.set(value)
            self.bar.configure(value=0 if kind == 'error' else 100)
            self.update_buttons()
        self.root.after(60, self.poll)

    def open_folder(self):
        if sys.platform == 'darwin':
            subprocess.Popen(['/usr/bin/open', str(self.export.parent)])
        else:
            os.startfile(str(self.export.parent))

    def cancel(self):
        if self.runner:
            self.status.set('Cancelling…')
            self.stop.configure(state='disabled')
            self.runner.cancel()

    def close(self):
        self.closing = True
        if self.runner:
            self.cancel()
        else:
            self.remove_drop()
            self.root.destroy()


if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    if len(sys.argv) == 2:
        root.after_idle(app.load, sys.argv[1])
    root.mainloop()
