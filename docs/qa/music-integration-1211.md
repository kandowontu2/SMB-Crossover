# Original music updates — December 12

The current MMC5 nightly in Downloads is **`4fa5043c`**. Reopen
`SMB-Crossover-Latest-WIP-MMC5.nes` in Mesen to load it. The
[installed replay](parodius-events-delivery-1212.json) checks nine characters
and all 42 Parodius menu selections. The build remains 2 MiB plus
the 16-byte header. The [tester download](https://drive.google.com/file/d/1B0E83IyBxbL-jfQm5_-cTYsmdlNlfs19/view)
uses a stable Google Drive file. Its public bytes match Downloads.

The three Parodius alternates now use original Parodius music for every
area and event slot. Their source selection, death and game-over tunes
are verified against the original cartridge. Star uses the Bonus Area
theme; SMB victory and hurry use documented choices from the same game.

Sunny and Celeste still use fallback music in this nightly. Their original
players now have passing standalone CPU proofs, including Celeste's MMC5
pulses. Storage, loading and sound mixing still need integration. The
live sheet has 62 completed entries, three partial entries, 34 missing
original soundtracks, and two custom Mario soundtracks needing comparison.

The latest Final Fantasy wrapper saves 385 CPU cycles per music Init or
Play call. Its 23-byte routine avoids copying fourteen unused scratch
values. The [source checks](ff-transport-1212.json) cover the original
notes, live registers and stack, sound effects and interrupt returns.
The removed pushes change unused stack history. Actual gameplay lag stays
at 64 frames per 64 updates for every FF class in the opening test.

The [Final Fantasy playlists](#final-fantasy-class-playlists) use 14 songs
across four classes. In each of the five areas, all four classes have
different music. The intro and Star selections also change with your class.

The [roster check](character-music-gaps-1211.md#december-12-area-check)
found five different area openings for each of the 101 entries.
The [WWF table](#wwf-wrestlemania) shows how the six entrance songs rotate.
There are still 34 characters using music from another game for every cue.
This includes Sunny and Celeste Mario, whose original soundtracks are missing.

## Final Fantasy class playlists

Each class has seven different themes, introduced in `470ba0d6`.
Switching classes also changes the music in each of these seven situations.
The four playlists draw on 14 songs. For example, Town plays on the ground
for White Mage, in bonus rooms for Black Mage and underwater for Thief.
Death, game over, stage clear, castle clear and the hurry cue stay shared.

**Try it in Options → Audio Test.** From Mario, press Up twice for Thief,
three times for Black Mage, four times for White Mage or five times for Fighter.
Left and Right change the cue. A plays it, Start stops it and B goes back.

| Area or cue | Fighter | White Mage | Black Mage | Thief |
| --- | --- | --- | --- | --- |
| Ground | Overworld | Town | Dwarf Cave | Airship |
| Water | Ship | Crystal | Sky Palace | Town |
| Underground | Marsh Cave | Dwarf Cave | Earth Cave | Temple of Fiends |
| Castle | Castle | Sky Palace | Temple of Fiends revisited | Earth Cave |
| Bonus | Shop | Airship | Town | Menu |
| Intro | Crystal | Overworld | Temple of Fiends | Ship |
| Star | Airship | Ship | Crystal | Overworld |

The [December 12 replay](tmnt-delivery-1212.json) verified all 28 choices
from Downloads. The 14 songs produced 14 different pitch sequences.
Each test ran for 313 audio updates and checked 30 frames for menu flicker.
The gameplay checks also compared the first 64 audio frames in all 20
class and area combinations. The four ground starts used Downloads. The
other rooms used a private entrance change. The class menus stayed steady,
but each character still measured 64 lag frames in 64 gameplay updates
at the start of 1-1.

These are crossover selections from the existing NES score. Track labels follow
the [FF1 music index](https://github.com/FiendsOfTheElements/FF1Randomizer/blob/master/FF1Lib/Music.cs).
The [bank 0D disassembly](https://github.com/Entroper/FF1Disassembly/blob/master/Final%20Fantasy%20Disassembly/bank_0D.asm)
documents the score commands. The [source checks](ff-class-music-source-1211.json)
follow all three channels of all 14 selected themes through their loop commands,
exercise 56 gameplay cue requests and 56 Audio Test selections, and check
200 interruptions of the new selector. The selector runs only when a track starts.
It takes 67 new bytes in the existing FF bank and redirects two address bytes.

[Private Mesen runs](ff-class-music-native-1211.json) and
[replays from Downloads](ff-class-music-delivery-1211.json) matched across
four cold starts and all 41 Music Test rows. Each FF row ran for 313 audio ticks
and passed 30 static screen checks. Each class still measured 64 lag frames
over 64 gameplay updates at the start of 1-1.

The [full FF menu check on `4dfcce81`](ff-playlists-native-1211.json)
used controller input to play all 28 selections in Mesen. Each ran for
313 audio ticks with 30 static screen checks. All 8,764 calls matched the
source music driver. The first 260 ticks produced 14 distinct pitch
sequences, one per song. The test compares driver state, note data and timing.

The [first gameplay check](ff-area-rooms-1212.json) and [replay on
`adb520b5`](ff-room-replay-1212.json) confirmed all 20 area choices in Mesen.
Each class produced five different openings. In each area, all four classes
produced different pitch sequences over the first 64 audio frames. The
driver matched all 2,333 source calls and 10,775 ordered sound register
requests on both builds.

The four ground visits started normally from Downloads. For the other 16
visits, a private copy entered each room directly. The sky room normally
inherits time and a vine entrance. A direct cold start left Fighter cycling
through entry and death, so the test used 1-1's timer and entrance bits for
all four sky visits. It did not test the climb into the room.

The [Scrooge build replay](scrooge-delivery-1212.json) checked all 28
selections from the installed file. All 8,764 calls matched the original
driver, with 14 distinct melodies across the four playlists. The [room
comparison](scrooge-native-1212.json) matched all 20 openings against
[`87fc96a9`](scrooge-ff-base-1212.json) using the direct room setup above.
All four classes still measured 64 lag frames in 64 game updates.

The [December 12 installed replay](wwf-delivery-1212.json) verified all
28 class selections and matched the Scrooge build across all 20 room
openings. The four ground visits ran from Downloads and the remaining
16 used the direct starts described above. The 20 openings still measured
64 lag frames per 64 game updates.

### Where Final Fantasy spends its time

The [December 12 profile](ff-music-cycles-1212.json) measured eight idle
updates and eight walking updates per class in an empty part of 1-1.
The table shows mean instruction cycles per idle update. The music column
includes the driver and its bank switching. It is part of the audio interrupt.

| Class | Main game loop | Entire interrupt | FF music |
| --- | ---: | ---: | ---: |
| Fighter | 37,505 | 5,091 | 1,614 |
| White Mage | 38,057 | 5,039 | 1,564 |
| Black Mage | 38,027 | 5,075 | 1,598 |
| Thief | 38,062 | 5,128 | 1,652 |

The main loop alone exceeds the roughly 29,781 cycles available per NTSC
frame. A private music reader trial saved 38 to 77 cycles per update across
the eight class and movement combinations. It stayed out of the nightly.

## Rogue Dawn sky music

The `8929446a` build uses the next world's ground song in the sky bonus.
The original ground, water, cave and castle choices stay the same. Ground
music repeats in a three-world rotation. [Gameplay driver tests](rogue-combined-scenes-1212.json)
found five distinct openings per world across all three sets.

The [first Mesen comparison](rogue-long-music-1212.json) and
[follow-up measurement](rogue-next-native-1212.json) show how
many video frames it took to complete the same 192 game updates. A smaller
number means the room ran faster. Both versions used level select and one
room index change per test to enter that world's sky room directly.

| Sky room | Time of day | Before | `8929446a` | `adb520b5` | Total change |
| --- | --- | ---: | ---: | ---: | ---: |
| 2-1 | Day | 288 | 224 | 222 | 66 frames faster |
| 3-1 | Night | 226 | 235 | 233 | 7 frames slower |
| 5-2 | Day | 288 | 225 | 222 | 66 frames faster |
| 6-2 | Night | 228 | 233 | 233 | 5 frames slower |

The daytime gains outweigh the nighttime cost in these four openings.
Night performance still needs work. The tests did not cover the vine
climb or the rest of the room. A [short comparison](rogue-reader-native-1212.json)
also includes two diagnostic world 1 redirects. Neither is a normal sky visit.

The changes reuse space inside three existing audio routines. The [scheduler
entry audit](rogue-audio-entries-1212.json) covers seven fixed bank copies.
The [temporary register optimization](rogue-fast-music-1212.json) and
[music reader](rogue-reader-music-1212.json) cut repeated work in each audio
update. The reader tests cover 4,224 paired calls and 478 interrupt cases.
The combined code saved 208–443 cycles per update on average across the
15 sampled scenes. The 1,440 paired audio updates and 212 control cases
matched the unoptimized five-theme build in state and ordered sound writes.

The [first Downloads replay](rogue-reader-delivery-1212.json) matched the
[eight private openings](rogue-reader-openings-1212.json) and all 28
Final Fantasy selections. Rogue Dawn kept the same opening song and
11 lag frames per 64 updates in 1-1. The ROM remains on MMC5.

The [six-byte change](rogue-next-music-1212.json) in `adb520b5` copies a
four-byte sound descriptor in reverse order. Counting down saves the
comparison inside the loop. The result matched across 68,096 inputs and
[330 interrupt tests](rogue-next-qualified-1212.json). The [final Downloads
replay](rogue-next-delivery-1212.json) verified the same eight openings and
all 28 Final Fantasy selections again.

## Scrooge McDuck

In **Options → Audio Test**, move down 15 rows from Mario to SCROOGE.
Use Left or Right for the cue, A to play and Start to stop.

| Where you hear it | DuckTales song |
| --- | --- |
| Ground and intro | The Amazon |
| Water | The Himalayas |
| Underground | African Mines |
| Castle | Transylvania |
| Bonus room and Star | The Moon |

Scrooge used to play the same recording in all five areas. The MMC5
version now plays the original score. Shared event music and Darkwing
Duck's separate soundtrack stay in place.

The [room checks](scrooge-native-1212.json) matched all 255 driver calls
and 1,812 ordered sound writes. Ground included a real pause and resume.
Other scenes used direct room starts, with the normal 1-1 entrance and
timer for the sky room. These checks cover openings, not full levels.

The [faster player](scrooge-core-fast-1212.json) saved about 1,045 CPU cycles
per update by moving frequently saved variables out of zero page and
writing three fixed register values directly. All 56,120 source updates
matched, including the checks with sound effects using the noise channel.
The [interrupt test](scrooge-irq-1212.json) also checked that play resumed
with the same state after 2,662 interrupts.

| Mesen test | First music build | Optimized music build |
| --- | ---: | ---: |
| Empty 1-1 start, 64 game updates | 11 | 4 |
| Ground with pause, 32 updates | 8 | 3 |
| Water, 32 updates | 2 | 1 |
| Underground, 32 updates | 19 | 17 |
| Castle, 32 updates | 0 | 0 |
| Sky, 32 updates | 16 | 4 |

These counts are lag frames. The [previous nightly](scrooge-opening-base-1212.json)
measured zero for Scrooge's empty 1-1 start using the old recording.
The new player still has a cost, especially underground. The matching
Darkwing opening dropped from 19 to 16. The other 12 measured starts held steady.

## Pit and GB Pit

From Mario in **Options → Audio Test**, press Up once for GB Pit or Down
13 times for Pit. Use Left and Right to pick an area. Press A to play,
Start to stop and B to go back.

Each variant plays five different songs. Switching between the two changes
the music in every matching area. Both use the NES *Kid Icarus* score.
The numbers are the game's music requests in hexadecimal. The area choices
are specific to this crossover. Intro, Star and event cues keep the existing
arrangements.

| Area | Pit | GB Pit |
| --- | --- | --- |
| Ground | 01 | 02 |
| Water | 02 | 04 |
| Underground | 04 | 08 |
| Castle | 08 | 40 |
| Sky bonus | 20 | 10 |

The [music player check](pit-music-core-1212.json) compared 30,900 updates
against the supplied NES game, including two complete loops of each song.
All seven matched the original order of sound writes and the channel state.
The new player and data use 2,754 bytes in bank 46. The ROM size is unchanged.

The [Mesen room checks](pit-native-1212.json) measured zero lag frames
over the first 32 gameplay updates in each of ten room starts. Both variants
also passed a 20-frame pause and resume in 1-1. The other rooms used direct
entry, with 1-1's timer and entrance for the sky area. This only measures
openings. The [Audio Test sweep](pit-browser-1212.json) visited all 42 rows,
checked 30 static frames per row and wrapped back to Mario.

The [shared player comparison](pit-shared-1212.json) checked 440 paired
audio interrupts and 96 additional interrupt cases across 11 characters.
The [menu and effect checks](pit-host-menu-1212.json) cover both Pit rows,
including the older cues, restoring the previous variant and avoiding Pit
music when another character previews a shared sound effect.

## Parodius area music

Octopus, TwinBee and Pentarou each have a personal ground theme and four
shared Parodius tracks for water, underground, castle and sky bonus rooms.
Vic Viper keeps his Gradius soundtrack. In `4fa5043c`, intro, Star and
all event slots also use Parodius music. The [current delivery](parodius-events-delivery-1212.json)
checks 13,146 original driver calls across all 42 menu choices, with stable
menu pixels. Nine cold gameplay openings matched the private candidate.

In **Options → Audio Test**, choose the ship, use Left and Right for the
cue, A to play and Start to stop.

The earlier [area delivery](pa-area-delivery-1212.json) matched the [private
build](pa-area-native-1212.json) on all 15 Audio Test selections and 11
gameplay openings. The private test also covered all 15 room starts and
pause and resume on the ground. Non-ground rooms used direct entry. The
sky test used the ordinary 1-1 entrance and timer. Each of the seven tracks
played through its first loop in Audio Test. Across 24,525 updates the
longest audio interrupt took 28,071 cycles. The [41-character menu
check](pa-all-heroes-1212.json) found no missed audio ticks or flicker in
the measured frames.

| Character | 1-1 lag frames before | 1-1 lag frames after | Underground after |
| --- | ---: | ---: | ---: |
| Octopus | 0 | 3 | 14 |
| TwinBee | 0 | 1 | 12 |
| Pentarou | 1 | 3 | 13 |

These are 32-update samples. The underground visits start directly in
the room. A [shared ownership check](pa-fast-1212.json) and [faster
instrument reads](parodius-player-savings-1212.json) saved CPU time.
Kirby and Darkwing Duck each improved by one lag frame over 64 opening
updates. SMB3 Mario, the four Final Fantasy classes and Vic Viper stayed
at their previous counts.

The [sample and interrupt checks](pa-irq-verified-1212.json) covered
45,284 interrupts in 14 situations. [Source tests](parodius-retire-lifecycle-1212.json)
covered fallback, returning to the area music and switching to Vic Viper.
The [mixer comparison](pa-area-mix-1212.json) tested shot, coin and block
effects in all five areas with the three ships and the four FF classes.

## Teenage Mutant Ninja Turtles

Leonardo, Raphael, Michelangelo and Donatello share twelve themes from
the NES game. In Options → Audio Test, press Up six times from Mario for
Donatello, seven for Michelangelo, eight for Raphael or nine for Leonardo.
Left and Right cycle through the fourteen menu choices.

| Area or cue | Music |
| --- | --- |
| Overworld | Streets |
| Underwater | Dam |
| Underground | Sewers |
| Castle | Boss |
| Sky bonus | Night time / Secret base |
| Pipe intro | Title |
| Star power | Underwater panic |
| Death | Turtle caught |
| Game over and Alt game over | Game over |
| Victory and Level clear | Area clear |
| Castle clear | Boss defeated |
| Time low | Underwater hurry |

The [menu run](tmnt-playlist-1212.json) covered all 56 choices across
the four turtles. Its 17,528 driver calls produced twelve distinct pitch
sequences. The [room checks](tmnt-rooms-1212.json) covered five starts per
turtle and pause and resume on the ground. The private tests entered
the other four rooms directly. The sky room used the 1-1 entrance and timer.
These are opening checks. They do not cover a full playthrough.

In the [longer 1-1 opening](tmnt-opening-1212.json), each turtle recorded
one lag frame in 64 updates, up from zero with the borrowed music.
All sixteen other characters tested kept their previous lag counts and
audio register sequences.

## WWF WrestleMania

Each wrestler starts with their own entrance theme. The six songs rotate
as you enter other areas. Each cell names the wrestler whose theme plays.
For example, Hulk Hogan hears Bam Bam Bigelow in the underground bonus
room and his own music again when he returns to the surface.

| Wrestler | Ground | Water | Underground | Castle | Sky bonus |
| --- | --- | --- | --- | --- | --- |
| Ted DiBiase | DiBiase | Bigelow | Honky Tonk | Savage | Andre |
| Bam Bam Bigelow | Bigelow | Honky Tonk | Savage | Andre | Hogan |
| Honky Tonk Man | Honky Tonk | Savage | Andre | Hogan | DiBiase |
| Randy Savage | Savage | Andre | Hogan | DiBiase | Bigelow |
| Andre the Giant | Andre | Hogan | DiBiase | Bigelow | Honky Tonk |
| Hulk Hogan | Hogan | DiBiase | Bigelow | Honky Tonk | Savage |

The intro starts the ground theme. Star and event cues leave the current
selection alone. The change applies during gameplay. Audio Test still
has 42 entries.

In the [first test](wwf-rooms-1212.json), all six ground songs restarted
when the lives screen ended. The [second test](wwf-continuous-1212.json)
recorded a single start for each song. The first 96 game updates matched
the [previous nightly's sound register writes](wrestler-music-base-1212.json).
Mesen still counted 96 lag frames during 48 idle and 48 walking updates
for each wrestler. That measurement covers the entire game.

The 30 openings use normal 1-1 starts and private direct starts for the
other four rooms. The sky room uses the 1-1 entrance and timer. These
tests check music at entry and do not cover full stage traversal.

The [selector test](wwf-select-1212.json) covered 26,112 combinations
of wrestler, request, current song and player state. The [data check](wwf-table-slot-1212.json)
verified that moving the six theme numbers left every byte read by the
original music and sound effect streams intact.

The [playback check](wwf-track-1212.json) compared 14,400 updates across
the six songs against the supplied game's driver. Bigelow's and Hogan's
themes ended during that window and each restarted on the next update.
The other four played through the observation window. A separate end-of-song
test verified that all 30 wrestler and area combinations restart the
selected song.

The [pause and interrupt check](wwf-music-irq-1212.json) resumed all six
characters and compared 3,674 interrupts during playback. The brief
controller test did not trigger an original wrestler sound effect. A
[separate audio test](wwf-music-fx-1212.json) put 1,170 requests in the
three effect channels during area changes. All 18,628 sound register
commands matched the original driver. This checks how the music handles
the effects. It leaves action-specific sound triggers unverified.

## Music still in testing

### Earlier player experiments

The [initial Parodius and Ninja Gaiden tests](music-checkpoints-1212.json)
covered two separate experiments.

* The compact Parodius player matched all 22 music requests over 87,130
  calls. The MMC5 version uses 4,658 bytes of code, 11,716 bytes
  of score data and 141 bytes for the connection to the mixer. It depends
  on [retiring the three captured ground streams](parodius-retire-1212.json).
  Seven songs are active. Some of the remaining requests took more than a
  frame in isolation and need further work before use.
* The faster Ninja Gaiden player reduced peak music call time in
  [two Mesen openings](ryu-cycles-native-1212.json). Ryu still had 32
  lag frames and Thomas had 64 over 64 updates. Both results are 32 worse
  than their existing route, so the current music stays in place.

## Mega Man, Proto Man and Samus

All three now change songs across the five types of area. Pick a character in
Options → Audio Test and use Left or Right to step through the first five
selections. Let Proto Man finish his whistle before comparing the songs.

| Area | Mega Man | Proto Man | Samus |
| --- | --- | --- | --- |
| Ground | Mega Man 3 title | Mega Man 3 ending | Brinstar |
| Water | Bubble Man | Bubble Man | Norfair |
| Underground | Flash Man | Flash Man | Kraid |
| Castle | Boss battle | Boss battle | Tourian |
| Sky bonus | Get Weapon | Staff roll | Item Room |

The three shared stage songs come from Mega Man 2. Mega Man's sky theme
also plays for his hurry cue. The [Mega Man checks](mega-sky-music-1212.json)
cover the two looping channels, sound effect requests, pause and restart.
The [Proto Man checks](proto-area-music-1212.json) compare 72 sound effect
cases with Mega Man, verify the whistle and check the return to cave music
after the hurry cue. [Samus's Item Room](samus-sky-music-1212.json)
repeats after 601 frames following a 65-frame introduction.

The [combined build](sky-music-native-1212.json) passed 15 Audio Test
selections over 26,668 audio updates. Each sky theme played for more than
a minute. The test checked the menu for flicker, compared the pitches
after the whistle and verified one music update per hardware frame.
[326 interrupt tests](sky-music-irq-1212.json) checked that playback
resumed at the expected instruction with the same game and audio state.
These changes use existing music banks and keep the ROM the same size.

The [opening comparison](sky-openings-native-1212.json) measured 64 game
updates in 1-1. Mega Man, Proto Man and Samus each had zero lag frames.
The four Final Fantasy classes still had 64 each. All seven matched the
previous build's audio writes and lag counts in this test.

The [Downloads replay](sky-music-delivery-1212.json) matched the private
build on all 15 selections and seven 1-1 openings. All 28 Final Fantasy
class selections also matched the earlier playlist check.

## Link and Castlevania area music

Both Links now get the regular dungeon song underground and keep the
Level 9 song for castles. The sky bonus uses the ending sequence, which
also plays for the death cue. The original [Zelda music request
values](https://datacrystal.tcrf.net/wiki/The_Legend_of_Zelda/RAM_map)
identify the selections. Zelda II Link still shares the first game's score.

Simon, Grant, Sypha and Alucard now get a separate Castlevania track for
sky bonuses. All four still share the first game's music. This leaves
Castlevania III music on the [remaining work list](character-music-gaps-1211.md).

The [source test](legacy-area-music-source-1211.json) checked all five
requests on each of the six characters. It also checked sound effects,
pause and resume, silence and restart on the affected cues. The
[Mesen test](legacy-area-music-native-1211.json) covered 30 Audio Test
selections. Each of the three reassigned songs ran for 3,914 ticks and
was still playing at the end.

The [December 12 Downloads verification](legacy-area-music-delivery-1212.json)
matched all 30 Link and Castlevania selections to the candidate. After an
interruption, the 28 Final Fantasy selections ran again from the same
installed bytes. All 28 matched the previous nightly.

## Water and underground music

SMB2 Mario, Luigi, Toad and Peach plus Imajin, Lina, Papa and Mama use the
SMB2 character select theme underwater. The cave theme stays underground.
Darkwing keeps Liquidator's Sewer for water and gets Megavolt's Warehouse
underground. The [Darkwing track list](https://www.zophar.net/music/nintendo-nes-nsf/darkwing-duck)
identifies the two songs. All nine have five distinct ground, water,
underground, castle and bonus selections. Three changed table bytes cover
the nine characters. The Final Fantasy music and the size of the ROM are
unchanged.

The [source checks](area-music-source-1211.json) verify five areas per
character and the SMB2 return to water music after Star. In Mesen,
Darkwing's underground song advanced once per frame for 1,273 ticks and
matched the original driver. [SMB2 Luigi entered water through the 5-2
pipe](area-music-water-pipe-1211.json) with invincibility enabled. The
music switched correctly for all 180 observed underwater frames.
[Eleven replays from Downloads](area-music-delivery-1211.json) matched
the tested ROM, including all eight SMB2 and Doki Doki Panic openings.

**Known issue in 2-2.** SMB2 Mario stalls during the automatic pipe entrance
when starting there from level select. Builds `470ba0d6` and `4dfcce81`
reached the same stalled position. A [separate private test](area-music-native-1211.json)
started directly in the water room to check the music for all eight heroes.
Only that test skips the entrance.

## Darkwing Duck and earlier integrations

In `c3baa9a4`, Darkwing Duck gained his original
NES music driver and complete score, with all twelve area/event roles mapped.
His actual Downloads start and the 41-entry Music Test exactly match the
private candidate. Eight other-character gameplay controls retain their
hardware audio and lag counts. [Qualification](darkwing-music-qualified-1211.json)
and [actual delivery](darkwing-music-delivery-1211.json) record the scope.

Darkwing still measures **20 lag NMIs per 64 opening updates**, compared with
zero using his previous DuckTales music. The first uninstalled prototype
measured 37, then 27 after faster ROM reads. The delivered version also uses
proven direct readers and a smaller temporary register loan. More performance
work remains; this is a usable original-music update, not a lag-free claim.
Source checks cover all roles/SFX/lifecycle, 512 all-flag bridge pairs, 280
Main interruption cases and 1,934 changed-domain IRQ vectors. They explicitly
exclude recursive music NMIs. The final menu test stayed static and advanced
one audio tick per physical frame for every entry.

Fighter, White Mage, Black Mage and Thief share the original NES
**Final Fantasy** music driver and score, delivered in parent `46a31512`.
All twelve area/event roles are mapped, including water, underground,
castle, Star, death and stage clear. Shared world sound effects still work.

The actual Downloads file passed all four character starts and the expanded
**41-entry Music Test**. Its controller and observation hashes exactly match
the private candidate. Each character start matched the original driver's
notes and all 100 source-state bytes. Music Test ran sustained playback with
30 static-screen checks per entry, without flickering or a stale gameplay
split. The ROM was replaced directly: no backup ROMs, captures or releases.
Automatic-patch checks are clear. Reopen the ROM and start fresh.

Source checks cover cue changes, all shared SFX queue bits, pause/resume,
silence, title/character changes and the four new Music Test rows. Independent
review passed 2,460 interrupt cases, 118 mapper publication states, and the
new name renderer's register, stack and interrupted-update checks.

The first private FF version added one Kirby lag frame. It was rejected.
The delivered version gives FF a separate transport entry and restores the
existing characters' hot paths. Six actual parent/candidate gameplay controls
have identical hardware audio and lag counts:

| Character | Lag NMIs per 64 gameplay updates, before → after |
| --- | ---: |
| Kirby | 14 → 14 |
| Mini Mario | 0 → 0 |
| Chip | 2 → 2 |
| SMB3 Mario | 4 → 4 |
| Rogue Dawn | 11 → 11 |
| Bass | 0 → 0 |

The four FF classes still have substantial gameplay lag: each measured 64
lag NMIs in this opening. Fighter's earlier baseline also measured 64.
This music delivery does not claim a full-stage clear, every powerup, or
lag-free gameplay. Existing character passes remain valid unless affected.

Earlier delivered music is retained: original SMB3 music/samples for all five
SMB3 identities, the original Kirby/Meta Knight driver and percussion,
Rescue Rangers music for Chip/Dale, and native SMB music for Mini Mario and
SMB1 Bowser. Kirby and Meta still carry the previously measured music cost
of 14/9 lag NMIs per 64 opening updates; SMB3 Mario/Luigi measure four and
Toad/Peach five. Further performance work remains.

The [101-identity inventory](character-music-gaps-1211.md) now lists **34 full
donor identities**, three partial Parodius soundtracks and version-specific
gaps. Ninja Gaiden's replacement driver is being integrated to reclaim space
for the remaining music while preserving Ryu and every shared consumer.
TMNT's original driver is now active. No mapper, header, CHR or
RAM-size expansion was needed for these deliveries.

### Why the Ninja Gaiden replacement is still private

The [first driver test](ryu-joint-host-1211.json) gave Ryu six distinct
area and intro themes. Two relocated music streams played through their full
cycles, and the remaining 43 streams stayed intact. The [41-entry menu
test](ryu-music-menu-native-1211.json) also passed. A separate world sound
effect test exposed a return to the wrong ROM bank. That can crash gameplay.

The [specialized reader](ryu-class-fast-source-1211.json) cut the cost of
score reads, but the [opening tests](ryu-class-fast-native-1211.json) still
measured 32 lag frames for Ryu and 64 for Thomas over 64 updates. The
[starting values](ryu-music-baselines-native-1211.json) were zero and 32.
Both keep their existing music while the bank return and timing are under
review.

In a [separate private fix](ryu-return-bank-patch-1211.json), all seven
affected sound effects returned to the right bank and kept their active
channels when the music advanced. This is a source-level result. Full
gameplay timing and interrupt checks are still required for that version.

The December 12 trial combined that fix with the faster reader and current
playlists. [Seven world effects and 15 menu effects](ryu-status-music-1212.json)
finished normally. The [41 menu selections](ryu-music-menu-1212.json)
passed, but [Ryu and Thomas](ryu-music-native-1212.json) still lost 32 and
64 frames per 64 updates. Both keep their existing playback in Downloads.

The [interrupt review](ryu-irq-music-1212.json) passed 6,920 interrupt
tests and 276 checks of the game loop during bank changes. It covered
1,033 of the 1,309 catalogued instruction addresses in the replacement
driver bank. It did not measure DMA timing or nested audio interrupts.
The lag increase still prevents this version from shipping.

### Rogue Dawn sky trial

Rogue Dawn checks the world and room type when choosing music. The
[nightly scene test](rogue-scene-music-1212.json) found separate ground,
water, underground and castle selections. The sky bonus uses the ground
theme. A private trial rotates to the next world's theme for sky rooms
without adding any new score data or banks.

The [selector test](rogue-sky-music-1212.json) covered 3,200 cases across
eight worlds. The [shared audio checks](rogue-sky-gate-1212.json) included
12,288 comparisons of the other routes and 1,070 interrupt tests. The
[ordinary 1-1 opening](rogue-sky-native-1212.json) kept the same audio
and 11 lag frames in both versions.

For the [four cloud room tests](rogue-world-clouds-1212.json), Mesen used
level select and a private change to one area pointer per run. This loaded
the original cloud room in its own world and skipped the vine approach.
Each comparison covers the first 64 gameplay updates.

| Stage | Room | Nightly lag frames | Trial lag frames |
| --- | --- | ---: | ---: |
| 2-1 | Day | 64 | 57 |
| 3-1 | Night | 56 | 61 |
| 5-2 | Day | 64 | 57 |
| 6-2 | Night | 58 | 61 |

The music changed in all four tests. The two nighttime slowdowns need
more work. The faster reader and sky selection shipped in `adb520b5`.

### Parodius score tests

The [four area score tests](music-trials-summary-1212.json) verified repeat
points and reuse of the existing samples. Water now fits in 7,603 bytes.
The isolated player reproduced 24,387 ordered sound register writes over
6,904 frames, including two full loops. That experiment needed 27,177
bytes for four tracks and had 10,766 available. The [compact player](#parodius-area-music)
fits by using the original score data and reusing space from the three
captured streams.

Evidence: [FF qualification](ff-music-qualified-1211.json),
[actual Downloads delivery](ff-music-delivery-1211.json),
[source host](ff-music-host-source-1211.json),
[independent review](ff-music-independent-review-1211.json),
[native openings](ff-music-openings-native-1211.json),
[Music Test](ff-music-menu-native-1211.json), and
[foreign gameplay controls](ff-music-controls-native-1211.json).
Earlier [Kirby/SMB3 qualification](kirby-smb3-qualified-1211.json) and
[delivery](kirby-smb3-delivery-1211.json) retain their exact recorded scopes,
including the water-theme sample and timing checks.
