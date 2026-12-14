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

## Private host tests

The local nightly remains unchanged. Both test hosts select MM2 requests
6, 7, 0, 11 and 23 in ground, water, underground, castle and sky starts.
These are adaptations. Mesen observed reads of the new score in 1-1.
The other three controls (Bass, Roll and Little Mac) made no MM2 requests
and had zero lag in their opening samples. The new dispatcher touches the
shared return path, so the three controls alone cannot qualify it.

| Lag frames per 64 Main updates | Ground | Water | Underground | Castle | Sky |
| --- | ---: | ---: | ---: | ---: | ---: |
| Installed parent | 36 | 35 | 64 | 34 | 64 |
| First host | 64 | 64 | 64 | 64 | 64 |
| Unrolled transfer | 63 | 64 | 64 | 64 | 64 |

The fast route averages 4,030 CPU cycles from $915B to $916C in the
opening sample versus 1,940 on the parent. The MM2 player already branches
around inactive effects in its channel loop. Neither host is approved for
delivery. The first host's earlier receipt predates the timing observer.

Use the bounded runner with output build/quick-host-1213, --resume,
--max-files 12 and --timeout 300. Run tools/audit/run_quick_host_1213.py
with --baseline, no argument, or --fast for the three cases respectively.
Only root can run this Mesen queue. See quick-host-1213.json for results.
