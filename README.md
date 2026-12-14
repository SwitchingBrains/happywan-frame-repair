# HappyWan Frame Repair

HappyWan Frame Repair reduces playback stutter in 24 fps HappyWan videos by replacing repeated or weak-motion frames with motion-interpolated ones. The repaired MP4 keeps the source frame count, runtime, and audio timing.

## Download

Get the current builds from **[Latest release](https://github.com/SwitchingBrains/happywan-frame-repair/releases/latest)**.

- **Windows x64:** [Download v1.3 portable EXE](https://github.com/SwitchingBrains/happywan-frame-repair/releases/download/v1.3/HappyWanFrameRepair-v1.3.exe).
- **macOS Apple Silicon:** [Download v1.2 app ZIP](https://github.com/SwitchingBrains/happywan-frame-repair/releases/download/v1.2/HappyWanFrameRepair-macOS-arm64.zip). Mac v1.3 is pending a runner and smoke test.

The Windows EXE runs directly. On Mac, unzip the archive and open the app. The Mac build has an ad-hoc signature and has not been notarized by Apple. Both bundles include FFmpeg and the required runtime. See the [release page](https://github.com/SwitchingBrains/happywan-frame-repair/releases/latest) for build sources and checksums.

## Before and after

[Watch or download the six-second canal comparison](https://github.com/SwitchingBrains/happywan-frame-repair/blob/main/examples/canal-before-after.mp4). The original is on the left and the repaired clip is on the right. Watch the café windows around the one- and five-second marks. The Windows test build replaced six of 145 frames while preserving the original 24 fps timeline and audio.

This example uses the motion-jump detector available in v1.3 and later.

## Repair a clip

1. Drop a HappyWan MP4 onto the app or select it with **Browse**.
2. Start with **Medium**. The app shows how many frames it selected for repair.
3. Click **Repair at 24 fps**. The repaired file saves beside the source unless you choose another folder.

The source build supports constant 24 fps, even-dimension, 8-bit 4:2:0 footage. It can repair a clear one-in-four repeat cadence or recurring once-per-second jumps. **Repair strength** controls the repeat repair selection. **Export quality** controls H.264 compression separately. Standard uses CRF 16 and High uses CRF 10. Higher repair strength can introduce smearing or warping in fast motion. Review the export around cuts and overlapping objects.

## Build from source

**Published Windows EXE.** Use Python 3 and Go 1.24 or later. Download the [CPython 3.12.10 Windows x64 embeddable ZIP and matching Tcl/Tk MSI](https://www.python.org/ftp/python/3.12.10/) and the [Gyan FFmpeg 9.1 Essentials Windows x64 ZIP](https://github.com/GyanD/codexffmpeg/releases/tag/9.1). Extract the MSI with its directory structure intact, then run:

```text
python package.py --python python-3.12.10-embed-amd64.zip --tcl extracted-tcltk --ffmpeg ffmpeg-9.1-essentials_build.zip --output HappyWanFrameRepair.exe
```

**Alternative Windows build.** The Windows GitHub Actions workflow and `build.ps1` use PyInstaller. This is a separate build route from the published Go-launcher EXE.

**Apple Silicon build.** The [Mac source ZIP](https://github.com/SwitchingBrains/happywan-frame-repair/releases/download/v1.2/HappyWanFrameRepair-macOS-build-source.zip) contains the source and GitHub Actions workflow for the published app. The workflow builds FFmpeg and x264, packages the app with PyInstaller, and runs an automated launch and export test on an M1 runner. See [verification](VERIFICATION.md) and [third-party components](THIRD-PARTY.md).

## Credit and license

Developed by Switching Brains with ChatGPT assistance. We tested the repair on real HappyWan clips and verified the Apple Silicon build with an automated launch and export test.

Switching Brains dedicates its original project code and documentation to the public domain under [CC0 1.0 Universal](LICENSE). Bundled dependencies retain their own licenses.
