# Quick Man stage music

The December 13 Turtle nightly still routes Quick Man to Bass music. Its
bank 9 MM2 queue slot 6 (source song 7) points to the silence header.
The new test uses the project's existing Quick Man score and the same
macro names as the MM2 importer. It runs the nightly's MM2 player directly.

The 841-byte song fits in three gaps of the interrupt-compatible lower PRG
bank 104. Reserve these half-open ranges for the Quick Man integration.

| Start | End excluded | Contents |
| --- | --- | --- |
| $91CC | $92AF | Header and pulse 1 |
| $92CD | $943C | Pulse 2, noise and modulation |
| $996B | $9A62 | Triangle |

The checker excludes registered Kirby reads, the previous 7,229-byte
Turtles layout and all nine December 13 extension ranges. The three new
ranges match their original preimages. The rejected two-part layout
would overwrite relocated Turtles music beginning at $949E.

Run from the repository root with the December 13 local nightly installed.

    python -B tools/audit/run_bounded_build_v1.py --resume --output build/quick-score-1213 --max-files 8 --timeout 150 -- python -B tools/audit/check_quick_score_1213.py

The split score matched the two contiguous controls for 4,096 driver
updates apiece, including 29,008 dirty-register observations and 50 pitch
values. This verifies the score in a CPU fixture. It does not exercise the
lender of the lower window in gameplay. The host must map 104 for every
MM2 call that reads this song, restore the prior bank before returning,
preserve Bass and Roll, and retain shared effects and the other area and
event cues. Verify gameplay and the sound menu before marking it complete.
