# Third-party components

CC0 applies to Switching Brains’ original project materials. The components below retain their respective licenses.

## Windows v1.2

The portable Windows EXE bundles CPython 3.12.10, Tcl/Tk from the matching CPython distribution, and Gyan FFmpeg and ffprobe 9.1 Essentials. The launcher includes the Go 1.24.12 runtime.

- [CPython 3.12.10 release and runtime packages](https://www.python.org/downloads/release/python-31210/)
- [Tcl/Tk source and license information](https://www.tcl-lang.org/software/tcltk/)
- [Go 1.24.12 source and license](https://github.com/golang/go/tree/go1.24.12)
- [Exact Gyan 9.1 Windows build and its source reference](https://github.com/GyanD/codexffmpeg/releases/tag/9.1)
- [FFmpeg commit used by that Windows build](https://github.com/FFmpeg/FFmpeg/tree/74e4393595)
- [Gyan’s list of bundled libraries](https://www.gyan.dev/ffmpeg/builds/#libraries)

The Gyan build includes GPL components, including x264. Its FFmpeg license is included in the executable payload. The Gyan release identifies the FFmpeg revision and library list. Exact source revisions and build scripts for every dependency in the Gyan binary have not been independently verified by this project.

## Mac v1.2

The Apple Silicon app bundles CPython, Tcl/Tk, tkinterdnd2/TkDND, and a GPL-enabled build of FFmpeg 7.1.1 linked with x264. PyInstaller packages the app under its bootloader exception. The [v1.2 release](https://github.com/SwitchingBrains/happywan-frame-repair/releases/tag/v1.2) contains the exact FFmpeg and x264 archives used by the Mac workflow and the build source ZIP. Those archives are separate from the Gyan Windows distribution.

- [CPython license](https://docs.python.org/3/license.html)
- [tkinterdnd2 source and license](https://github.com/pmgagne/tkinterdnd2)
- [PyInstaller license](https://pyinstaller.org/en/stable/license.html)
- [FFmpeg licensing](https://ffmpeg.org/legal.html)
