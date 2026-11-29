# Shared engine optimization, November 30

The Downloads nightly is `f099c547ff4701dd7a3b77664f8a342457ba2944f3d48b1cff09033c1f4ac611`.
It retains the delivered renderer and Prince standing-climb repairs, then adds
two shared changes with disjoint native byte edits and an exact inverse.

The header check still compares all 32 decoded header bytes. Paired comparisons
and an existing return helper reduce a successful check from 573 to 528 CPU
cycles. The bank resolver removes repeated return work. Its Battletoads path
retains the original cycle count. An earlier version raised Rash's missed
controller reads from five to seven and was rejected.

| Normal-menu opening sample | CPU saving per gameplay update | Missed controller reads after change |
| --- | ---: | ---: |
| Prince | 45 | 96 over 96 updates / 144 video frames |
| Shinobi | 360 | 64 over 64 updates / 96 video frames |
| SMB3 Bowser | about 362.5, maximum 377 | 64 over 64 updates / 96 video frames |
| Burns | 58 | 64 over 64 updates / 96 video frames |
| Hulk Hogan | unchanged | 115 over 96 updates / 163 video frames |
| Rash | unchanged | 5 over 64 updates / 64 video frames |

These CPU reductions did not change the sampled update cadence. Several
characters still lag. Further work targets repeated shared validation and
foreign character dispatch gates before individual movement implementations.

The header instruction suite covers 10,208 cases, caller lifecycle transitions,
public rejection paths, and IRQ/NMI interruption. The resolver suite covers
20,596 mapped caller pairs and 544 interrupt cut points. One rejected wrestler
transport address differs but is never read before its next overwrite; actual
continuations, interrupt comparisons and subsequent public entries prove this.
Application state and mapper behavior agree.

Actual Downloads replays matched private receipts for Shinobi, SMB3 Bowser,
Burns and Rash. The Prince standing floating-brick replay also passed, ending
at X1274/Y112 with four health and both lives. SHA-256 receipts are:

| Downloads replay | Receipt SHA-256 |
| --- | --- |
| Shinobi | `a8ce3a6f5de7ba34aef5b2d49c408b010e89b43cc8e04874dd7cb11682ce73f7` |
| SMB3 Bowser | `3226f92fb5a63ea46edf74d0953ae4fefe71af4b2c3819bc13bb60ca5843ef82` |
| Burns | `4214de9974669d6c3c7bd1dc72f84d6d599bb02bcb45460e61cbbbf50a191ec1` |
| Rash | `0822c2af3ca1d4abed2a0add2ee57da0495956449f118d7b19e3faece6641a41` |
| Prince standing brick | `ca282f4af83cc1c583885761bc3e8fd1d2c5a6f5278e3671001bd2a59a9fd6c2` |

The automatic-patch guard was clear before and after direct replacement, and
the installed bytes equal the tested candidate. No backup, video, screenshot,
image sequence or release asset was created. The working build inventory was
2,905,774,434 bytes and 19,993 files after pruning two superseded generated ROMs.

Prince's walking-left Up input at the floating brick is still an open case.
The next private adapter is being checked for preservation of the existing
supported-recovery action before it enters the native emulator queue.
