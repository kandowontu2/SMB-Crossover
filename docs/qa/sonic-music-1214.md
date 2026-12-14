# Sonic and Super Sonic: Sonic 3 score extraction

`tools/audit/sonic_music_1214.py` reads music directly from the supplied retail
`C:/from laptop/Miyoo Onion Backup/Roms/MD/Sonic The Hedgehog 3 (USA).md`.
Its SHA-256 is `d6404843c5ba32486f4c8c744acb7e1932069376960d886b1de37969787d3f9c`.
The original bank table at ROM `$0E6B48` and pointer table at `$0E761A`
identify all source streams; no downloaded score bytes are used.

The parser follows original SMPS notes, durations, transposition, nested
subroutines, counted loops, loop exits, jumps, note holds, tempo commands and
stops. The source format was checked against the [Sonic Retro sound-driver
documentation](https://github.com/sonicretro/smps-rips/tree/master/Z80/Sonic%20The%20Hedgehog%203)
and [documented Z80 player](https://github.com/sonicretro/skdisasm/blob/master/Sound/Z80%20Sound%20Driver.asm).

Call `scores('sonic')` or `scores('super')` for the full normalized score and
per-track source receipts. Both use the schema consumed by
`compile_gb_music_1214.compile_bank`. Their five area choices are:

| Slot | Sonic | Super Sonic |
| --- | --- | --- |
| Ground | Angel Island 1 | Angel Island 2 |
| Underground | Marble Garden 1 | Marble Garden 2 |
| Underwater | Hydrocity 1 | Hydrocity 2 |
| Castle | Carnival Night 1 | Carnival Night 2 |
| Sky | IceCap 1 | IceCap 2 |

Both sets use the original Title Screen, Invincibility, Game Over, Act Clear,
Drowning, 1-Up and Chaos Emerald cues for shared events. Retail Sonic 3 has
no dedicated Super Sonic song in its music table; Invincibility is the common
Star cue. Death reuses Game Over; both clears reuse Act Clear. These event
assignments are adaptations for SMB.

The arrangement uses source FM2 for pulse 1, FM4 for pulse 2, FM1 for triangle,
and source DAC timing for NES noise. FM synthesis, modulation, instrument
envelopes, sample timbres and unselected source voices are adapted. Notes are
quantized to a three-source-tick grid. Error-diffused row tempos retain source
overflow-tempo timing to one frame at row boundaries. This is a source-score
arrangement, with no claim of exact original Genesis audio.

The complete arrangements exceed the current 8 KiB player-bank capacity.
Explicit `max_rows=256` limits long cues to their first 256 rows and loops
those excerpts from the beginning; shorter cues remain complete. Both excerpt
sets compile into the existing single-bank player. They pack to 4,482 bytes
(Sonic) and 4,321 bytes (Super Sonic) with the current fast codec.

`sonic-music-1214.json` includes both complete-extraction receipts and the
256-row candidate receipts. The candidate check executes the compiled 6502
host for all 14 cue requests in each set and compares 256 decoded rows per
cue, including order changes and silent terminal loops. Caller zero page is
changed each frame and must be restored. This qualifies score extraction and
compiled row delivery. It does not qualify mapper loading, audible output,
emulator playback, gameplay or installation.

Run through the bounded runner with output `build/sonic-music-1214` and
`--max-files 1`. Its sole build artifact is `proof.json`.
