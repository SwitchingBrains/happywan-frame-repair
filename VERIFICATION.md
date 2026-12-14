# Verification

The source processing pipeline was exercised with FFmpeg 7.1.6 on Linux.
On the supplied Sydney-and-Santa clip, the detector identified all 24
expected holds at zero-based indices 2, 6, 10, …, 94. The repair replaced
those slots with motion-compensated midpoints.

| Measurement | Original | Repaired |
|---|---:|---:|
| Frames | 97 | 97 |
| Frame rate | 24 fps | 24 fps |
| Video duration | 4.041667 s | 4.041667 s |
| Audio duration | 4.041000 s | 4.041000 s |
| Audio start relative to video | 0 s | 0 s |
| Median luma change at the 24 repaired slots | 0.060 | 0.433 |

The original and output AAC packet payload hashes matched. The output no
longer triggered the one-in-four cadence detector. Unit tests covered
steady motion, static footage, isolated near-matches, a strong cut, and a
terminal hold without a following frame.

The test establishes cadence repair for this sample. Actual perceived
smoothness and interpolation artifacts still need assessment in playback,
especially on rapid motion. Windows packaging, native drag-and-drop,
cancellation from the Windows UI, and Premiere import remain unverified.

## v1 portable build

Built a Windows x64 GUI executable with Go 1.24.12, CPython 3.12.10,
Tcl/Tk from the matching CPython distribution, and FFmpeg 9.1 Essentials.
Validated the PE format and CRCs of the embedded files. The Windows GUI
could not be started in this environment because its Wine process server
could not open a socket. A native Windows smoke test is pending.

The relative-cadence detector was also tested on the 45-second action
sample, where the experimental repair had replaced 242 weak-motion frames.

## Final strength controls

All levels use the same targeted midpoint repair and timing validation.
Medium retains the v1 selection threshold. The source engine selected
24/24/24 frames on Sydney’s clip at Low/Medium/High and 139/242/266
on the action clip. The Windows native GUI remains unverified.

## One-click export update

Verified the default source-folder path, the optional destination override,
and automatic filename suffixes on collision using the app's export handler.
The user's screenshot confirms the previous Windows GUI launched and analysed
the action clip. The updated Windows GUI has not been exercised on Windows.
