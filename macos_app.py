"""Apple Silicon launcher and packaged application smoke test."""
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from tkinterdnd2 import DND_FILES, TkinterDnD

from app import App, make_runner
from repair import inspect


def install_drop(root, app):
    def receive(event):
        paths = root.tk.splitlist(event.data)
        if len(paths) == 1:
            app.load(paths[0])
        else:
            app.status.set('Drop one MP4 at a time.')

    root.drop_target_register(DND_FILES)
    root.dnd_bind('<<Drop>>', receive)


def wait_for_job(root, app):
    deadline = time.monotonic() + 120
    while app.runner is not None and time.monotonic() < deadline:
        root.update()
        time.sleep(0.02)
    if app.runner is not None:
        app.cancel()
        raise RuntimeError('The smoke test timed out.')
    root.update()


def smoke_test(root, app):
    runner = make_runner()
    with tempfile.TemporaryDirectory(prefix='HappyWanSmoke-') as folder:
        source = Path(folder) / 'smoke test.mp4'
        width, height = 96, 64
        frames = bytearray()
        position = 0
        for index in range(97):
            if index % 4 != 2:
                position = (position + 8) % width
            row = bytes(220 if (x - position) % width < 18 else 28 for x in range(width))
            frames.extend(row * height)
            frames.extend(bytes([128]) * (width * height // 2))
        subprocess.run(
            [runner.ffmpeg, '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'yuv420p',
             '-video_size', '96x64', '-framerate', '24', '-i', 'pipe:0',
             '-f', 'lavfi', '-i', 'sine=frequency=440:sample_rate=48000',
             '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'libx264', '-qp', '0',
             '-c:a', 'aac', '-shortest', str(source)],
            input=frames, check=True, timeout=30,
        )
        app.load(str(source))
        wait_for_job(root, app)
        if not app.result or app.result['eligible'] != list(range(2, 95, 4)):
            raise RuntimeError(f'Unexpected cadence result: {app.status.get()}')
        app.save()
        wait_for_job(root, app)
        if not app.export:
            raise RuntimeError(f'Repair failed: {app.status.get()}')
        _, audio, timestamps = inspect(runner, app.export)
        if len(timestamps) != 97 or not audio:
            raise RuntimeError('Export did not preserve the frame and audio streams.')
        print('Packaged Tk window, drop registration, analysis and 24 fps repair passed.')


def main():
    root = TkinterDnD.Tk()
    app = App(root)
    install_drop(root, app)
    if sys.argv[1:] == ['--smoke-test']:
        try:
            root.update()
            smoke_test(root, app)
        finally:
            app.close()
    else:
        root.mainloop()


if __name__ == '__main__':
    main()
