# December 14 MMC5 music import

The eight remaining roster entries have 14 Music Test choices apiece. Some
events reuse themes. The menu has 75 rows because some characters share a
playlist and Game Boy Pit already had a row.

| Row | Character | Music source | Adaptation |
|---|---|---|---|
| 42 | Game Boy Pit | Kid Icarus: Of Myths and Monsters | Handheld score converted for NES playback |
| 69 | Getsu Fuma | Getsu Fūma Den | Original driver and score with new area and event assignments |
| 70 | Shinobi | Shinobi, US unlicensed NES version | Five area cues and shorter event cues |
| 71 | Jay McCray | Journey to Silius | Original score with MMC5 pulse bass |
| 72 | Steve Hermann | Shatterhand | Five area cues and adapted event assignments |
| 73 | Mr. Gimmick | Mr. Gimmick, European NES version | Eight source themes, region conversion and adapted percussion. Time Low speeds up the current area. |
| 74 | Sonic | Sonic the Hedgehog 3 | Four NES voices, Act 1 arrangements |
| 75 | Super Sonic | Sonic the Hedgehog 3 | Four NES voices, Act 2 arrangements with shared event music |

## Verification

The installed build `39cd6be4` and the [public tester download](shared-nightly-current.json)
match. All 101 character entries now have music. The 75 Music Test rows
include two Zelda II Link entries with different sound effect lists.
Some characters intentionally share music. The count does not imply
101 different soundtracks.

The final revision changes exactly four Jay song IDs. Both Game Over slots
use Journey to Silius cue 13. Victory and Level Clear use the 210-tick
cue 3 as an adaptation. Castle Clear retains ending cue 12. The
[source comparison](jay-events-proof-1214.json) matched all 14 sets of
pulse, triangle and noise writes on ticks 2–250, starting each measurement
at the actual song change. The bass remains an MMC5 arrangement.
[Installed checks and recovery](jay-events-delivery-1214.json) cover Jay,
Mr. Gimmick and Sonic. Use this journal with the inverse function for
the current build. Unchanged entries retain their prior results.

The [earlier 68 rows](bassline-regression-1214.json) matched their reference
on all seven measured fields. [Jay's bass comparison](bassline-jay-mix-1214.json)
and [pause test](bassline-pause-1214.json) cover the unchanged overworld cue.
These are emulator and source checks. They do not establish waveform
identity, listening quality for every track, or performance on hardware.

The 10:58 AM nightly `e2586e84` changes one byte at file offset 1854436
from the first delivery. The Gimmick music host defers IRQ restoration
until the outer interrupt return. The [first room check](music-eight-rooms-1214.json)
had 39 matches and hung on Mr. Gimmick underground. The [retest](music-eight-fixed-1214.json)
passed all five of his rooms and all 14 cues. Other characters retain their
earlier checks. [Public download verification](shared-nightly-current.json)
matches the [installed file](music-eight-delivery-1214.json).

Build 106acc53 replaces the short percussion substitutes with MMC5 pulse
two. It measures the five donor samples and applies their original rate
commands. Low notes move up by octaves until the timer fits. The first
300 overworld ticks matched all 25 expected attacks across eight pitches.
The comparison measures writes, not waveform fidelity. The controller
pause test confirmed no new bass attacks during the measured pause and
four after resuming. It did not confirm a shot effect. The 68 prior music
rows matched the recorded regression fields. Use bassline-delivery-1214.json
for recovery of that earlier revision.

Jay's mixer fix shipped in c8376609. The previous mixer disabled all four
music voices on each of 366 ticks. The corrected host synchronizes both
enable masks. All 14 cues passed the channel check. The [overworld check](jay-mix-1214.json)
matched 299 of 300 ticks of source pulse, triangle and noise writes. Tick
one contained extra startup writes. This is a register comparison only.
The short substitute samples still lack the original pitched bass. The
optional shadow adapter is a separate experiment outside this build.
See [candidate tests](jay-proof-1214.json) and [installed tests and inverse](jay-delivery-1214.json).

The [combined receipt](music-eight-1214.json) covers the reconstructed banks,
112 menu selections, the eight 1-1 openings and eight comparison characters.
Menu tests check the selected song, audio writes, stable sampled pixels and
the Stop command. The checks do not assess every transition by ear or cover
full playthroughs. Some scene choices are provisional.

Mr. Gimmick needs an interrupt guard when a score cache miss lasts beyond a
frame. The largest measured interval in the menu was 55,896 CPU cycles. One
overworld test also saw a missed tick and a HUD interrupt. These counts are
in the receipt. A separate percussion keepalive experiment halved the tick
rate and broke Stop. It was discarded. Rebuilding restored the tested SHA-256.
The sample player fetched data in the opening, but sample tails still need
listening checks.

The [graphics comparison](music-art-check-1214.json) samples six frames during
attacks and movement. The Mega Man repack retains the first 13 projectile
patterns on each body page. Roll showed timing differences with the new
program. Using the old program with the new graphics reproduced her original
six-frame hash. This is a limited comparison, not a full graphics audit.

## Reproduction

Use the bounded runner with output directory `build/music-eight-1214` and
`python -B tools/audit/music_eight_1214.py build menu play` on the 6074f145
parent. Keep the root emulator queue exclusive. The installer requires the
matching receipts and rejects automatic sidecar patches. The inverse function
in `tools/audit/install_music_eight_1214.py` reconstructs the parent in memory
from the installed image, the delivery journal and existing graphics assets.
