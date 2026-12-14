# Third-party components

The source distribution contains no third-party binaries. The Windows build
bundles CPython, Tcl/Tk, and static FFmpeg and ffprobe. The executable
uses the Go runtime in its launcher. The alternate build uses PyInstaller.

- Go uses a BSD-style license.
- CPython uses the Python Software Foundation License.
- Tcl and Tk use permissive Tcl/Tk license terms.
- PyInstaller uses GPLv2 with a bootloader exception for packaged applications.
- The configured Gyan Essentials build of FFmpeg includes GPL components
  including x264. Its license file is bundled into the application.

When distributing a compiled EXE, retain the exact binary version and its
distribution notices and make the corresponding sources available according
to the bundled licenses. See the [FFmpeg build provider](https://www.gyan.dev/ffmpeg/builds/)
and [FFmpeg source](https://ffmpeg.org/download.html).
