# Goku gameplay music component — December 13

`tools/audit/component_goku_music_1213.py` supplies an in-memory relocatable
6502 component around the complete existing Dragon Power interpreter and
score. This is CPU qualification; no ROM installation or native qualification
is claimed. The implementation changes no lag path or gameplay component.

The current logical test origin is `$C800`. The component uses 5,817 bytes,
`$C800..<$DEB9`, leaving 327 bytes in the proposed C47 `$C800..<$E000` span.
The span still needs the root's source ownership/preimage allocation proof.
The binary SHA-256 is
`169d0b6d9c21a4742782191acfb1de261ec3574d115f4f4d4a3260ffd3657b1f`.
At the historical logical origin, all 5,152 native bytes match the retained
checkpoint prefix exactly. The historical bank-96 placement is not reused.

The sole generated root is `build/goku-music-component-1213/`, containing
`component.bin` and `receipt.json`. It was produced with the shared bounded
runner, a four-file cap, and Python's `-B` option. No Mesen, ROM, patch,
capture, Git mutation or delivery operation was performed.

## Integration API

Call `component(origin, bindings)` to obtain `images`, `symbols`, and `source`
without writing files. Bind the current linked RAM and writer callbacks;
the defaults are explicit fixture aliases, not a current-parent grant.
The single image key is `DRAGON_POWER_AUDIO`.

| Entry | C800 fixture address | Contract |
| --- | --- | --- |
| `GkMusicInit` | `$DCE5` | Raw24 admission; explicit cold initialization; starts ground. Commits `RgAudioCharacter=24` last. |
| `GkMusicCue` | `$DD11` | A is a normalized cue, 0–14, listed below. Applies the whole request group before any tick. |
| `GkMusicEffect` | `$DD42` | A is one original descriptor request, 0–108 excluding decimal holes 33–35 and 39–44. Valid hexadecimal `$33` is retained. |
| `GkMusicTick` | `$DD83` | Exactly one authentic source tick. No automatic owner acquisition. |
| `GkMusicFrame` | `$DDA6` | A=SMB area-mask snapshot; X=event-mask snapshot; Y=bit0 pause, bit1 current Star. Handles requests and executes one tick. |

All public entries preserve caller A/X/Y, physical flags, stack balance, and
foreground `$12..$16`. Except Init, entries require both SelectedCharacter24
and initialized `RgAudioCharacter24` before reading private state. The source
borrows `$12..$16` only within a callback; the existing first five
`RgAudioCpuZp` bytes hold interrupted foreground values.

The component uses `RgAudioRam[0..147]`: the existing 137-byte authentic
driver state, followed by 11 host bytes. The tail is current area, mode, pause,
three frame inputs, group, cursor, end, temporary request and last cue. It is
identity-exclusive with the other audio families. It never uses `RgAudioZp`,
which the common Silent/CV3 path clears.

Cue numbers are: 0 ground, 1 water, 2 underground, 3 castle, 4 sky bonus,
5 pipe intro, 6 Star, 7 death, 8 game over, 9 victory, 10 castle clear,
11 hurry, 12 pause, 13 silence, 14 return to the current area. Groups are the
ones documented in `goku-music-1213.md`; Star reuses the authenticated startup
group. Hurry overlays `$64,$65` on live area state. Pause uses `$61` and
returns to the current area on resume. Silence holds until an explicit area
request or return. Death/clear events hold until an explicit area/return,
preventing a Star-expiry edge from prematurely restarting area music.

Area mask bits 0–7 mean ground/water/underground/castle/sky/pipe intro/Star/
silence. Event bits 0–7 mean death/game over/victory/castle clear/alternate
game over/end world/hurry/silence. Lowest set bit wins, and an event takes
priority over simultaneous area playback; the current area is still updated.
The current Star flag must accompany area-Star requests. The caller retains
queued requests while paused and reissues them after resume as appropriate.
The Cloud/Pipe mapping was independently checked against
`inc/constants.inc`: Cloud is `$10` and Pipe Intro is `$20`; the first draft
reversed those two masks. The corrected table and both relocation campaigns
were rerun with unchanged entry addresses and component length.

Root must retire the previous music/DMC owner, initialize the shared images,
call Init, and commit the external `GuestAudioCharacter` owner last. Preserve
the actual A/C hardware mappings, bank shadows, and any interrupted FarCall
state around the C-bank call. Use real Begin/Finish mixing and exactly one
Frame per outer NMI, including lag and pause; do not count recursive Music
Test calls as extra NMIs. A Music Test owner may instead call Cue once and
Tick once per genuine test clock. Do not call Frame and Tick for the same
clock.

Frame consumes register snapshots only. Root must capture world effects
before clearing shared queues and independently publish completed movement
requests for Effect. The Main `DpCueCount`/`DpCues` vector is unsafe for an
NMI consumer while movement is producing it. This module does not add that
publication or change the movement producer.

## CPU evidence and remaining scope

The supplied USA ROM is checked against SHA-256
`e52cc421c726181a35f0cc9e8969a8aad50abd17bdc7eea59dc065990a576147`.
The test executes its actual bank-3 request `$98A8` and tick `$8F68` and pairs
them with the relocated component. All 137 source-state bytes, with only
stream/descriptor pointer relocation normalized, and every ordered original
APU request match for 32,132 ticks. Another 7,392 ticks pass with code at
`$A000`, different private RAM aliases and different writer callback addresses.
All 100 valid original descriptor requests receive 64 paired ticks, and all
156 invalid/placeholder requests are refused without source-state mutation.
Public register/ZP preservation, queue priority, pause/resume, silence,
Star return and foreign admission also pass.

| Role | Playback observation |
| --- | --- |
| Ground | Complete exact-state cycle: 1,152 ticks. |
| Water | Complete exact-state cycle: 1,728 ticks after a 192-tick prefix. |
| Underground | Complete exact-state cycle: 1,024 ticks. |
| Castle | Complete exact-state cycle: 1,152 ticks; scene assignment remains an adaptation. |
| Sky bonus | 16,384 exact ticks with pitched writes; complete cycle remains unqualified. |
| Pipe intro / Star | All voices finish at tick 1,422. |
| Death / game over | All voices finish at tick 229. |
| Victory / castle clear | All voices finish at tick 253. |
| Pause | All voices finish at tick 31. |
| Hurry | Exact original overlay on live ground state, 256 ticks spanning the request. |

Callbacks are observed at writer entry, with a minimal preservation model;
this does not execute the current shared mixer or previous-owner DMC release.
Current-parent callback composition, source-owned C47 placement, actual bank
restoration, IRQ interleaving, committed movement publication, world effects,
native cadence, Music Test, gameplay transitions and Downloads delivery remain
root integration work. No audible waveform or full-campaign claim is made.
