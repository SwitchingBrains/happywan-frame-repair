# HappyWan Frame Repair

Drop a HappyWan MP4 on the Windows app or choose **Browse**. The app scans for
a repeating one-in-four hold in 24.000 fps footage. If it finds one, choose **Low**, **Medium**, or **High** and check the number of frames selected for replacement. **Medium** is the default and uses the original v1 thresholds. Low selects clearer dips in motion and High also includes less pronounced dips. Strong near-duplicates can qualify at all three settings. Choose **Repair at 24 fps** to save a new MP4 next to the original without a save dialog. Use **Change folder…** to send that clip’s export elsewhere. Higher repair strength can reduce picture quality, especially in fast motion. Import that file into your existing
24 fps Premiere sequence.

The app synthesizes only the detected repeated slots with FFmpeg's
motion-compensated midpoint interpolation. The original source is read-only.
Exports keep the timestamp grid and audio timing. The current detector
supports even-dimension, 8-bit 4:2:0 files. Cut detection uses a conservative
brightness-change heuristic, so review repairs near cuts or occlusion.

## Run

Double-click `HappyWanFrameRepair.exe` on Windows x64. No installation,
internet connection, or separate runtime is needed. The executable unpacks
its bundled tools into Windows TEMP while it runs and removes that folder
on normal exit. Forced termination can leave temporary files.

The detector recognizes both near-identical frames and a sustained
one-in-four pattern of weaker motion. Check the repaired clip in playback,
especially around fast movement and cuts.

## Reproduce the portable build

Use Python 3 and Go 1.24 or later on the build machine. Supply the official
CPython 3.12.10 Windows x64 embeddable ZIP, the matching CPython x64
`tcltk.msi` extracted with its directory layout intact, and the Gyan
FFmpeg 9.1 Essentials Windows x64 ZIP. Run:

```
python package.py --python python-3.12.10-embed-amd64.zip --tcl extracted-tcltk --ffmpeg ffmpeg-9.1-essentials_build.zip --output HappyWanFrameRepair.exe
```

The Python and Tcl/Tk packages are available from the [CPython release
directory](https://www.python.org/ftp/python/3.12.10/). The FFmpeg package is
available from [Gyan](https://www.gyan.dev/ffmpeg/builds/). The Windows
PyInstaller build script is an alternate build route.

## Test the processing code from source

With FFmpeg 7.1 or later and ffprobe on PATH, run
`python repair.py input.mp4 --output output.mp4`. Omit the output option
to analyse only. Run `python -m unittest -v` for the cadence tests.
