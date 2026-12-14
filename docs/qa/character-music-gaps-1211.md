# Character music gaps — December 12 snapshot

**December 14 update.** The missing and partial entries below describe the
December 12 build. The [current import report](music-eight-1214.md) covers
the final eight additions, Jay's event fixes and verification limits.

This is a music inventory of all **101 menu identities**. It distinguishes an
original soundtrack, intentional sharing within a game, and an unrelated donor.
“All 12” below means ground, water, underground, castle, bonus, intro, Star,
death, game over, stage clear, castle clear, and hurry. Silence and shared world
sound effects are separate from those music roles.

## December 12 area check

On `49c43b0f`, every character and alternate produced **five distinct area
openings** for ground, water, underground, castle and sky bonus. Since then,
the four turtles have switched to their own NES soundtrack. The [34 characters using borrowed
soundtracks](#original-music-still-missing) are listed separately below.

The [505-request check](area-music-1212.json) found distinct pitch writes in
the first 12 audio updates for 86 of the 101 entries. We checked the other
15 over [180 updates](area-starts-1212.json). The eight SMB2 and Doki Doki
Panic heroes first wrote ground pitches on update 13. Simon, Grant, Sypha
and Alucard first wrote underwater pitches on update 51. Bill and Lance
first wrote underwater pitches on update 55.

Rogue Dawn chooses music using the room type as well as the request.
The request-only check kept the ground room active and returned the same
opening for four areas. [Five actual room starts in Mesen](rogue-area-1212.json)
selected five different songs in world one. Only 1-1 used the normal start.
The four direct starts include the regular entrance and timer adjustment for
the sky room. These checks cover the openings only.

## Build history

The installed MMC5 ROM advanced from
`6fd1e925f289827394ec3e6032a36690bd3f0ac2d5e1f6ef39a56b770bc30909` to
`6fd6e514e5c80e798c3cb1ecb634a57d95b84b2b5ed3f8d68d00391d04fb18bd`
during the initial route audit. The latter is the actual Downloads input for
the fresh typed route checks. It recodes the same 66 legacy streams.
The nightly subsequently advanced to Chip/Dale delivery
`fc3f7830a867d282544731180348d62869ad7f2e86d11384cb9442ee32c47e9d`;
their original soundtrack is now mounted. Mini Mario and SMB1 Bowser then gained
native SMB music in the delivered nightly
`75bf7fbc2786326bdb2a944aab3945360503dae6e470d57bdd6a7aa4eb583632`.
The Final Fantasy class update was `470ba0d6`. The Scrooge build is
`fea5fdd8ef33c03c50d0ddc17308f8005bd58ec3945c78688ed479b84b0d3feb`.
All four Final Fantasy classes have [individual area playlists](music-integration-1211.md).
The 14 looping themes cover seven different cues per class. The
[Scrooge build](scrooge-native-1212.json) kept the same 20 Final Fantasy
room openings and played the first cue on all 42 Audio Test rows.
All five SMB3 identities have their original soundtrack, and Kirby/Meta Knight
use the original executable driver with its DMC samples. The actual Downloads
seven-character and 37-hero Music Test replays match their private results.
Final Fantasy's original driver and score are also delivered for all four
classes and all twelve roles. Four actual Downloads starts and the expanded
41-row Music Test exactly matched their private checks. Darkwing's original
driver is also delivered, with its actual opening and all 41 Music Test rows
matching the private build. Ninja Gaiden's replacement remains in development.

## Which areas share their opening?

The [five-area playback check](area-music-variety-1211.json) on `470ba0d6`
started all 101 menu identities and compared the first 12 audio updates of
505 area requests. Seventy entries had five distinct sequences of hardware
pitch writes. These short samples can identify a repeated opening. They
cannot prove that two whole songs differ. Some drivers also wait for a
scene change or start with a rest.

| Characters | Matching openings to investigate |
| --- | --- |
| Six wrestlers | [Five area themes each](music-integration-1211.md#wwf-wrestlemania) in `49c43b0f`. Each wrestler keeps their own entrance theme on the ground. |
| Scrooge McDuck | [Five original DuckTales themes](music-integration-1211.md#scrooge-mcduck) in `fea5fdd8`. |
| Pit and GB Pit | [Five different songs each](music-integration-1211.md#pit-and-gb-pit) in `87fc96a9`. The two variants use different songs for every matching area. |
| Proto Man | [Five tracks after the whistle](music-integration-1211.md#mega-man-proto-man-and-samus) in `f1574e42`. |
| Link and Zelda II Link | Ground matched bonus and underground matched castle. [Fixed in `a5679b5b`](music-integration-1211.md#link-and-castlevania-area-music). |
| Mega Man and Samus | [Different sky bonus and ground tracks](music-integration-1211.md#mega-man-proto-man-and-samus) in `f1574e42`. |
| Rogue Dawn | [Five themes per world](music-integration-1211.md#rogue-dawn-sky-music) in `8929446a`. The sky bonus uses the next world's ground theme. |
| Simon, Grant, Sypha and Alucard | Water and bonus used the same track. [Fixed in `a5679b5b`](music-integration-1211.md#link-and-castlevania-area-music). |
| Darkwing Duck and the eight SMB2 and Doki Doki Panic heroes | Water and underground matched in the audit. [Fixed in `4dfcce81`](music-integration-1211.md#water-and-underground-music) for all nine. |
| Octopus, TwinBee and Pentarou | [Five Parodius area themes each](music-integration-1211.md#parodius-area-music) in `ae2ea6ef`. |

All 31 entries with matching openings in the first check now have five
verified area selections.

The [Pit and GB Pit inventory](pit-area-variety-assessment-1211.json)
originally found one area theme. Its intro and loop occupy 1,146 compressed
bytes and still have other users. The [source loop measurements](pit-music-profile-1212.json)
identified eight repeating cues and two pieces that end in silence.
The [new player](pit-music-core-1212.json) uses seven of the loops.
The [Scrooge study](scrooge-audio-scope-1212.md) describes how the five
DuckTales songs fit beside Pit's music.

## Original music still missing

Every alternate is named. All identities in a row share the stated current
route; a source-game name in the target column identifies the replacement work.

| Identity or same-game alternates | Actual current music | Remaining original music |
| --- | --- | --- |
| Sunny | SMB1 | Super Sunny World's original soundtrack is missing. The earlier claim of intentional SMB sharing was incorrect. |
| Celeste Mario | SMB1 | The actual original MMC5 engine and score banks are verified, and a standalone port passes source comparisons. Host, DPCM residency and storage integration remain. |
| Zelda II Link | Zelda 1 | All 12 Zelda II roles. Exact original NSF and role plan exist. |
| Grant, Sypha, Alucard | Castlevania 1 | All 12 Castlevania III roles. Exact original NSF and role plan exist. |
| Getsu Fuma | Rygar | All 12 Getsu Fuma Den roles. |
| Karnov | Rygar | All 12 Karnov roles. |
| Shinobi | Rygar | All 12 Shinobi roles. |
| Thomas | Ninja Gaiden | All 12 Kung-Fu roles. |
| Metal Storm | Rygar | All 12 Metal Storm roles. |
| Jay McCray | StarTropics | All 12 Journey to Silius roles. |
| Steve Hermann | StarTropics | All 12 Shatterhand roles. |
| Popo, Nana | Rygar | All 12 Ice Climber roles. |
| Alex, Ryan | Rygar | All 12 River City Ransom roles. |
| Rash, Zitz | Rygar | All 12 Battletoads roles. |
| Mr Gimmick | Rygar | All 12 Gimmick roles. |
| Bub, Bob | Rygar | All 12 Bubble Bobble roles. |
| Sonic, Super Sonic | Native SMB1 | All 12 original Sonic roles. This is the deliberate shared-SMB fallback, not an original Sonic driver. |
| Donkey Kong | Native SMB1 | All 12 Donkey Kong roles. The typed gameplay route does not supply original DK music. |
| Donkey Kong Jr | Rygar | All 12 Donkey Kong Jr roles. |
| Excitebike | Rygar | All 12 Excitebike roles. |
| Prince Persia | Rygar | All 12 Prince of Persia roles. |
| Burns, Smith, Iron, Beans | Rygar | All 12 Contra Force roles. |
| Arthur | Rygar | All 12 Ghosts 'n Goblins roles. |
| Goku | Rygar | All 12 Dragon Power roles. Source action effects do not replace the music route. |

The rows above account for **34 identities** with full donor soundtracks.
The three Parodius alternates now have original music in every role. Pit's
Game Boy alternate, Roll and Quick Man remain partial. Mini Mario and
Supermaaa Mario need original soundtrack comparison; implemented SMB1 music
alone does not establish that those source games share it.

## Original source families already mounted

These entries name the actual source family rather than claiming that every
original game's complete soundtrack is included. The current crossover role
mapping often deliberately reuses a source tune for more than one SMB context.

| Identity or same-game alternates | Current music authority | Coverage and remaining work |
| --- | --- | --- |
| Octopus, TwinBee, Pentarou | Original Parodius native player and score | All 14 Audio Test choices per ship and nine cold starts passed from Downloads in `4fa5043c`. Selection, death and game-over IDs came from the source game; Star and SMB-specific victory/hurry roles are documented adaptations. See [delivery](parodius-events-delivery-1212.json). |
| Leonardo, Raphael, Michelangelo, Donatello | NES TMNT driver and 12 themes | [20 room starts](tmnt-rooms-1212.json) and [56 Audio Test choices](tmnt-playlist-1212.json) passed. Each turtle incurred one extra lag frame in 64 opening updates. |
| Mario, Luigi, Toad, Peach, Supermaaa Mario, Kamikaze Mario, Mario the Tank, Mega Giant Mario | Native SMB1 area/event driver | Native SMB music for the current roles. The other custom Mario variants require individual source-music review. |
| Mini Mario, SMB1 Bowser | Native SMB1 area/event/SFX driver, mounted in `75bf7fbc` | All 12 current music roles and all 24 single SFX queue bits passed source oracle checks; four actual Downloads openings matched private results, including SMB3 Bowser and Rogue controls. Source qualification includes 624 IRQ vectors. No complete campaign/full-tune waveform claim. See [qualification](mario-music-qualified-1211.json); delivery receipt SHA `19badda35de9db965d1abbc23d36df5d58423c5acd14da929ad046ed19590719`. |
| Mega Man, Proto Man | Imported original Mega Man 2 / Mega Man 3 engines and music; Proto uses its private native audio path | Source-family music is mounted; per-alternate playlists are adaptations, not a claim to MM9 music. |
| Samus Aran | Original Metroid driver and private music data | Source-family area/events mounted. |
| Bill Rizer, Lance Bean | Original Contra driver | Shared original Contra area/event selections. |
| Link | Original Zelda 1 driver | Original Zelda area/event selections; deliberate tune reuse. |
| Simon Belmont | Original Castlevania 1 driver | Original Castlevania area/event selections. |
| Pit | NES Kid Icarus | Five verified area songs. Intro, Star and events keep their existing cues. |
| Rygar | Rygar source playlist | Original family mounted. |
| Scrooge McDuck | DuckTales source music | Original family mounted. |
| Bass | Mega Man 10 source playlist | Original family mounted. |
| Ryu Hayabusa | Ninja Gaiden source playlist | Original family mounted. |
| Sophia III | Blaster Master source playlist | Original family mounted. |
| Kirby, Meta Knight | Original Kirby NSF driver and full source payload/samples, mounted in `709e8aa3` | All 12 registered roles and complete source musical cycles pass; Meta keeps its distinct normal/hurry selection. Native source-state/sample, menu and IRQ checks pass. Added CPU cost remains: 14/9 lag NMIs per 64 opening updates versus zero before. |
| SMB3 Mario, SMB3 Luigi, SMB3 Toad, SMB3 Peach, SMB3 Bowser | Original SMB3 music and samples, mounted in `709e8aa3` | All 12 roles, all five actual character openings and the registered Music Test rows pass. [Qualification](kirby-smb3-qualified-1211.json) and [actual Downloads delivery](kirby-smb3-delivery-1211.json). World SFX continue through the shared mixer; no full campaign claim. |
| Little Mac, Doc Louis, Mike Tyson | Original Punch-Out driver, shared native music selections | Original-game sharing mounted. |
| Mike Jones | Original StarTropics driver | Original source selections mounted. |
| Vic Viper | Original Gradius driver | Original Gradius area/event selections mounted; Parodius alternates take the separate partial route above. |
| Chip, Dale | Original Rescue Rangers driver/code/data, mounted in `fc3f7830` | All seven area and seven event source routes passed source checks. Actual Downloads openings for both identities matched their private original-driver state/APU and controller results. This is opening and source-cue coverage, not every full tune. See [delivery](chip-music-delivery-1211.json). |
| FF Fighter, FF White Mage, FF Black Mage, FF Thief | Original NES Final Fantasy driver and complete score, mounted in `46a31512` | All 12 roles, shared world SFX and pause/owner lifecycle pass. Actual four-class starts and all 41 Music Test rows match private results; six foreign gameplay controls retain exact audio and lag counts. The classes still have substantial gameplay lag. [Qualification](ff-music-qualified-1211.json) · [Downloads delivery](ff-music-delivery-1211.json). |
| Darkwing Duck | Original NES Darkwing driver and full source score, mounted in `c3baa9a4` | All 12 mapped roles, shared SFX and owner/pause lifecycle pass. Actual Downloads opening and all 41 Music Test rows match private results. Eight foreign gameplay controls retain their audio and lag counts. Remaining Darkwing lag: 20 per 64 opening updates, improved from 37 in the first uninstalled prototype. [Qualification](darkwing-music-qualified-1211.json) · [Delivery](darkwing-music-delivery-1211.json). |
| SMB2 Mario, SMB2 Luigi, SMB2 Toad, SMB2 Peach, Imajin, Lina, Papa, Mama | Original SMB2 driver/data, `S2HostNmiTick` → `S2AudioTick` | Eight identities share the mounted SMB2 soundtrack. Water/cave reuse source4; ground1, castle8, bonus32, Star16. Hurry preserves the current theme and shared warning; it is not a separate original hurry tune. SMB2/FDS sharing is explicit. |
| Hulk Hogan, Ted DiBiase, Bam Bam Bigelow, Honky Tonk Man, Randy Savage, Andre the Giant | Relocated original WWF WrestleMania driver | Each wrestler keeps their entrance theme on the ground. Four other songs rotate through the remaining areas. Star and event cues retain the current song. [Playlist table](music-integration-1211.md#wwf-wrestlemania) |
| Rogue Dawn | Original Rogue Dawn driver/data and live source queues; source49:A770 through A62/C97 wrappers | Six original source area themes are selected from area/world context. Source gameplay effects/events use live original queues. A separate 12-role SMB cue playlist is not declared; bonus/intro/Star and shared event cue coverage need a role-by-role live-producer audit before claiming complete coverage. |

GB Pit has a separate five-area playlist from **NES Kid Icarus**. Roll and Quick Man use
**Mega Man 10**, shared with Bass. These three have franchise music, but their
own version/game soundtrack and all 12 intended mappings still need selection
and implementation. They are not counted as completed original alternates.

## Evidence and scope

The 1203 [101-identity audit](character-music-audit-components-1203.json) records
actual cold/menu/Start dispatch, source-family returns and reached native code.
Its input was `ddfd9faa`, not the current ROM. The three Parodius ground routes
were subsequently delivered and verified in
[the integration record](parodius-music-integration-1204.md).

Fresh December 11 source CPU checks used the actual installed `6fd6e514` bytes,
genuine cold/menu/Start, an explicit Overworld1 source-API cue, and two complete
normal NMI calls per representative:

| Representative | Reached current path | Two complete NMI cycles |
| --- | --- | --- |
| Sonic | `AudioUpdate` → relocated fallback → fixed `F0D8` native SMB | 2,538 / 1,348 |
| Donkey Kong | `AudioUpdate` → relocated fallback → fixed `F0D8` native SMB | 2,929 / 1,754 |
| SMB2 Mario | `S2HostNmiTick` and `S2AudioTick`, twice each | 5,981 / 4,659 |
| Rogue Dawn | `RdsNmiGate`; reached A62/C97 original-driver banks | 15,507 / 6,409 |
| Hulk Hogan | Loaded private A1 music code and C3 service code | 4,125 / 3,738 |

The fresh checker is
[audit_character_music_current_1211.py](../../tools/audit/audit_character_music_current_1211.py).
The executed private-code addresses, dispatch counts and cycle measurements
were emitted to stdout; it writes no receipt or ROM. WWF's relocatable source
authority is `tools/reference/wwf_roster_native_support_v1.s`, including the
literal six-theme table. Sonic's existing fallback is documented in
[sonic-shared-audio-1110.md](sonic-shared-audio-1110.md). SMB2's actual role maps
are in `src/smb2_roster_audio_host_v8.s`; Rogue's live context mapping is in
`src/rogue_dawn_audio_scheduler_hooks_v5.s`.

Two NMI calls prove dispatch, not full-tune playback, earned event coverage,
waveform quality, native timing or a complete soundtrack. The typed source
paths above are now classified; remaining per-role verification is stated
explicitly instead of hiding it behind “unclassified typed/native route.”

## TMNT original driver

The four turtles switched from Rygar in `49c43b0f` to their own soundtrack
in `0ccae9e2`. The five area choices are tracks 2, 5, 3, 10 and 8 for
ground, water, underground, castle and sky bonus. The [playlist](music-integration-1211.md#teenage-mutant-ninja-turtles)
lists all twelve themes.

The [final layout](tmnt-joint-1212.json) places 7,036 score bytes in unused
parts of banks 104 and 107. Another 193 bytes remain in the driver bank.
The [score analysis](tmnt-full-space-1212.json) includes all twelve requests.
The [Kirby transition test](tmnt-kirby-transitions-1212.json) checked every
pair of tracks. The [Darkwing test](tmnt-dw-retire-1212.json) trapped reads
in the five regions of bank 50. Neither player touched the proposed bytes.
The [new reader](tmnt-fast-reader-1212.json) matched 49,164 driver calls.
The [gameplay interrupt check](tmnt-game-irq-1212.json) covered both the
original interrupt entry and its copy at the start of bank 104.

### Earlier five-song proposal

The [Darkwing Duck study](dw-space-1212.json) found 6,981 bytes to
investigate in banks 49 and 50. The live underground selection is song
10. The previous study used song 7 and missed 644 bytes needed by the
current score. The new study protects those bytes and all 256 instrument
records. Reusing any space still requires proving that gameplay, Audio
Test and interrupts leave it alone.

The [relocated player](tmnt-player-1212.json) fits four of the possible
gaps in bank 50. The test used virtual score banks. It matched the original
driver on 3,084 calls covering 12 song requests and 11,359 audio register
writes. Its three entry points are `$DDC5` for initialization, `$DE80` for
playback and `$DF57` for sample status.

| Component | Proposed CPU range, inclusive | Bytes |
| --- | --- | ---: |
| Original data at the end of the score | `$C000–$C117` | 280 |
| Data displaced by the interrupt handler | `$CCB0–$CCF3` | 68 |
| Driver | `$CF20–$DA91` | 2,930 |
| Helpers | `$DA92–$DF79` | 1,256 |

The [five-song data study](tmnt-area-space-1212.json) followed the score,
instrument and drum commands. It identified 4,492 bytes to retain under
the five-area rules. A separate 20,480-update playback trace encountered
4,074 bytes including the sample. The smaller trace can miss later reads.
Neither measurement covers externally requested effects or event music.

The proposed player uses 4,534 of the 6,981 possible bytes. The 280-byte
range already contains 193 bytes counted in the five-song data study.
That leaves 4,299 bytes of identified music data to fit in 2,447 bytes
before adding address translation and integration code. This layout is
**1,852 bytes short**. It is one possible layout and does not measure the
whole cartridge's capacity.

That proposal counted only Darkwing space. The additional space in banks
104 and 107 resolved the shortfall. The five host sections in bank 102
were reassembled for the four existing turtle rows in Audio Test.

### Earlier source and sample checks

The original [TMNT1 driver component](../../tools/audit/relocate_tmnt_original_music_1211.py)
authenticates NSF `f220e8d069e321f392526d41e46f5d0f72966d5a22e56d2b269607c678bd58d9`
and the existing 12-role plan. Its 11 distinct requests pass 2,816 play calls
plus 11 init calls, with 10,625 exact ordered APU writes, all 188 source state
bytes and physical CPU output registers/flags/SP. Another 1,344 checks cover
the four dispatch tables' 21 valid slots and all 64 physical flag inputs.
The complete 16,664-byte source payload is retained alongside a 3,903-byte
core; source/helper state needs 192 bytes before shared mixer buffers.

The [drum command check](tmnt-dmc-closure-1211.json) identified a 129-byte
sample. The [current placement study](tmnt-e110-current-1212.json) traced
bank 110 back through nine reversible music changes. The sky music update
changed 82 bytes elsewhere in this bank. A trial placement at `$FCC0` through
`$FD40` preserves those changes, four SMB3 samples and the proposed 769 bytes
for Ninja Gaiden. The installed driver requests `$F3` at `$4012`. The
17-byte bank-switch routine follows the sample at `$FD41`.

The first driver measured peak costs of 12,332 cycles for playback and
3,498 for initialization. An older prototype skipped eight additional
draws during a 600-update Leonardo test. That version stayed out of the
nightly.

## Final Fantasy source history

The authentic retained FF1 USA ROM is the source (SHA-256
`2f5d5ff2e22fb31c64d92dc783af443f94340b365595cd6b8d77e8c9b3a54820`).
No retained FF NSF or inherited crossover role plan was found. The new explicit
adaptation uses original requests: ground `$44`, water `$45`, underground `$4B`,
castle `$48`, bonus `$4F`, intro `$41`, Star `$46`, death/game over `$52`,
stage clear `$53`, castle clear `$54`, hurry `$50`. This first playlist is now
Fighter's. The other three classes each have their own first seven selections.

The [frozen source receipt](final-fantasy-music-component-1211.json) verifies
45,056 original-versus-port ticks and 193,458 ordered APU writes. All 100
persistent source dependency bytes and physical CPU output registers/flags/SP
match; 2,550 lifecycle checks cover cold state, 121 ordered request pairs,
pause, source stop and released-owner inactivity. Original executable score
loops and all 7,584 score bytes remain intact. No repeated-prefix substitute
or shortened loop was created. The peak observed port tick was 5,620 cycles;
whole-NMI timing is still unqualified.

The separate [compact host export](../../tools/audit/prepare_final_fantasy_music_host_1211.py)
uses 1,890 bytes for code, original tables/primer and Init, plus 7,584 score
bytes. It needs 101 private source bytes and reuses the existing native
music/SFX mixer fields. Targeted packed-reader checks poison the old table
locations and test both readers across all 726 translated table bytes.
The separate [joint-host addon](../../tools/audit/compose_ff_joint_host_addon_1211.py)
now constructs against the exact `709e8aa3` Kirby/SMB3 candidate. Its proposed
C47 code/tables and A48 score lie wholly in the authenticated free pool after
all 54 retained encoded records. Source checks pass all four openings, the
12 explicit gameplay cue roles, 24 world-SFX-bit exercises, pause, Silence,
owner changes and 33 foreign NMI comparisons across 11 identities. Its local
status writer preserves the A48 score view; the fixed callback's actual A9D
return contract remains intact. The addon consumes the same 101 exclusive
history bytes and adds no DMC. Its candidate is `616ac017`; it is conditional
on acceptance of the joint parent and has no granted physical lease.

The [class playlists](music-integration-1211.md#final-fantasy-class-playlists)
are installed. [Twenty gameplay entries](ff-area-rooms-1212.json) verified
the five area choices per class. Controller traversal to the bonus room and
complete playthroughs with every late event remain separate checks.

## Darkwing original driver and next action

Original NSF SHA-256:
`6136afc2a537f3584a26a91d03bacd2b24124ff27bf6c2f4bd2d569d730c83da`.
It has a nonbanked 16,256-byte payload, load `$8000`, init `$8003`, play `$8000`,
and no expansion chip. The existing plan names 12 roles with eight unique
requests: `2,3,5,7,8,12,13,16`. Normal is request5; intro is request2.

The executable [original-driver relocation](../../tools/audit/relocate_darkwing_original_music_1211.py)
retains the complete NSF payload and adds a 2,965-byte core: 19,221 payload
bytes total, before physical bank padding and host routing. It classifies
1,113 original instruction heads and four inline dispatch tables. One table
reuses instruction bytes as its sixth pointer; that dual use is preserved.
All eight requests pass 256 play calls plus init each, with 14,278 exact
ordered APU writes, all 160 source state bytes and physical CPU output
registers/flags/SP. Another 2,816 checks cover every valid dispatch slot and
all 64 physical input flag combinations. The fixture needs 164 source/helper
bytes plus a 48-byte APU/dirty buffer that a host adapter can replace with the
existing mixer. Its peak measured core call is 13,458 cycles; whole-NMI timing
is unqualified.

This player executes original commands and loops; it does not use a finite
APU replay. The next step is a source-owned mapper/mixer adapter and the joint
dispatcher's Darkwing alternate route, after root grants physical space.
No Darkwing host route, full-tune waveform or Downloads delivery is claimed.

The earlier [repeat study](../../tools/audit/study_darkwing_original_music_1211.py)
remains a historical negative: intro request2 had no full-RAM/stack/APU repeat
within 18,001 calls (106,385 APU stores; mean2,203/peak8,043 source cycles).
Win3 closed at first250/period64; its two streams totaled836 bytes. Normal5
was stopped after12,000 calls. Those observations do not prove music cannot
loop, and no timer or scratch byte was excluded to manufacture a period.
