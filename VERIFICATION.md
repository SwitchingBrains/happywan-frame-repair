# Verification

| Check | Result |
| --- | --- |
| Cadence unit tests | Five tests passed, including static footage, cuts, terminal holds, and strength selection. |
| Real footage | Tested the engine on a 97-frame dialogue clip and a 1,081-frame action clip. |
| Windows packaging | Verified the x64 executable and embedded payload. A user screenshot confirmed the preceding Windows GUI build launched and analysed the action clip. The v1.2 GUI changes were tested at the handler level. |
| macOS packaging | [GitHub Actions M1 smoke test passed](https://github.com/SwitchingBrains/happywan-frame-repair/actions/runs/49301027613). The packaged app launched, registered file drops, detected the test cadence, and exported 97 frames at 24 fps with audio. |

The dialogue export preserved the 97-frame timestamp grid, 4.042-second video duration, and identical AAC packet payloads. Low, Medium, and High each selected 24 frames in the dialogue clip. The action clip selected 139, 242, and 266 respectively.

Manual Finder drag-and-drop, visual playback on macOS, and Premiere import remain unverified. A motion-interpolated export can still show artifacts, especially in fast action.


## Motion-jump detector and export quality

The original canal example contains six periodic jumps. The repaired example
keeps 145 frames at 24 fps, the 6.042-second video duration, and identical
AAC packet payloads. The detector flags six frames on the original and no
repairable cadence on the supplied repaired file. The Windows test build was
also tried on this clip, and the tester reported smoother motion. Seven source
tests pass, including the periodic-jump and cut-sized-outlier cases.

The published v1.3 builds passed an automated [Windows export smoke test](https://github.com/SwitchingBrains/happywan-frame-repair/actions/runs/49313160955) and an [Apple Silicon launch and export smoke test](https://github.com/SwitchingBrains/happywan-frame-repair/actions/runs/49315320729).
