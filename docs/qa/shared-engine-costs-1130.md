# Shared engine optimization, November 29

The header/resolver update is `f099c547ff4701dd7a3b77664f8a342457ba2944f3d48b1cff09033c1f4ac611`.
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

## Shared HUD and weapon routing

The intermediate Downloads nightly, `cfa01f5a79e937d1337891c685104707724933876a20a6bfbeb676cdd0739332`,
adds two bounded native dispatcher edits over f099. Both use their existing
space and the existing public call protocol. Original owning routines still
perform their gameplay and cold-loading work. The source qualification covers
6,198 mapped pairs, all 256 alternate values in four families, 128 status
patterns, 223 NMI and 223 IRQ cut points, and 176 cold gameplay updates over
11 identities. The active Castlevania UI can return a different carry bit;
the actual caller kills that bit before reading it. All other returned flags
and application state retain their required values.

| Menu-selected character | Missed reads, f099 to cfa | Instruction-level saving per update |
| --- | ---: | ---: |
| Bass | 30 to 16 | 1,077 cycles |
| Mario | 0 to 0 | 305 cycles |
| Samus | 0 to 0 | 297 cycles |
| Rogue Dawn | 47 to 47 | 17 additional cycles |
| Roll | 0 to 0 | unchanged |
| Quick Man | 63 to 63 | unchanged |
| Leonardo | 0 to 0 | 3 cycles |
| Little Mac | 0 to 0 | 108 cycles |
| Zelda II Link | 6 to 6 | 79 cycles |
| Vic Viper | 0 to 0 | 118 cycles |

The ordinary samples contain 48 idle and 16 Right gameplay updates. Vic Viper
uses 24 idle and eight Right updates so that the ship's automatic scrolling
does not bring an enemy into an empty-scene measurement. All samples use normal
menu selection and physical controller input. Rogue Dawn needs 79 video frames
for 64 updates; Quick Man needs 95. This update does not resolve their lag.

Bass's per-frame update histogram improves from 29 zero / 6 single / 29 double
updates to 18 / 28 / 18 in the 64-frame interval. Its worst sampled idle update
falls from 30,652 to 29,472 cycles and its worst walking update from 31,942 to
30,863. These full update costs include interrupts and drawing. Completing
more draws can obscure a leaf routine's CPU saving in total work.

Four superseded November 1 Arthur emulator startup logs were pruned while their
compact results, profiles, bindings and source remain. The removed logs were
the terrain and terrain-baseline logs under `arthur-auth-fast-1101-v2`, plus the
pit-death and terrain logs under `arthur-camera-1101-v3`. No current replay
depends on them. Build storage after that cleanup was 2,907,891,053 bytes and
19,989 files.

The installed bytes match the tested candidate. Actual Downloads receipts match
the paired private tests for Bass, Mario, Samus and Rogue Dawn. Prince's
standing floating-brick replay also passes at X1274/Y112 with four health and
both lives, receipt `86af6a512f631e154bef3cac7358ece56fe1fd4eda0406e66ca745b2b4f47b29`.
The compact combined evidence is `build/shared-legacy-local-1130/receipt.json`.
Patch checks were clear before and after replacement. No backups, captures or
release assets were created.

The first natural Goomba scene was also compared for Bass, Donkey Kong and
Mini Mario, for 48 gameplay updates each. Missed-read counts remain 24, nine
and zero respectively. Bass uses 48,897 fewer total cycles in this scene,
but has the same 24 completed draws and update histogram. DK and Mini retain
their full measured cost and cadence. These occupied-scene limits are distinct
from the improvement in Bass's empty opening. All six compact receipts are
retained in the same combined evidence file.

## Delivered combined update

The combined update is `6e67e18ee1821078b5a2fed9e13d56725d7d6341e7651e5fd5f022ff840af088`.
It combines shared native parent `e019c3f1` with Prince packet `0a6efa46`.
Both compositions have exact inverses. Their native byte edits are disjoint;
mounting Prince changes only his cookie in PRG and his allocated CHR packet.

The shared argument/result copy reuses the existing returned-A operand at
`$0179`. It saves twelve cycles per routed callback without new RAM. Its
8,192 instruction cases cover complete status patterns and stack positions.
Actual interrupt cut points preserve the complete saved foreground state,
including all SMC fields and the physical clock's legitimate ISR effect.

Shinobi reuses his existing accepted-update stamp after a mandatory full
movement validation. Six subsequent callbacks use the existing live-prefix
and epoch checks. A frame-counter wrap retains full checks. Qualification
covers seven cold/warm owners, 49 ordered transitions, 224 malformed full
headers, independent header retirement, 262,144 selector cases and 220 actual
interrupt cut points. The raw42 scalar legacy exception remains exact.

Inventory support now uses its existing Roll and Mac envelopes plus their
proved orphaned legacy wrappers. The original native classifier and owning
Castlevania/Zelda checks remain. It saves another 268 cycles in a normal Bass
update and 264 for Mario/Samus. All 11,008 API pairs retain exact AXYP/SP and
application state. Residual SFC transport operands may differ after a shorter
call chain; the caller and interrupt proofs cover their required lifetime.
There are 242 interrupt cases and 176 cold updates across eleven identities.

Thirteen menu-selected native opening profiles pass on the shared parent.
Seven earlier paired profiles isolate the callback/epoch component. The final
Downloads ROM passes four further opening profiles with exactly the same
cadence and costs as that shared parent:

| Final Downloads opening | Missed reads | Updates / video frames |
| --- | ---: | --- |
| Bass | 12, down from 30 before shared routing | 64 / 64 |
| Mario | 0 | 64 / 64 |
| Mini Mario | 0 | 64 / 64 |
| Shinobi | 64 | 64 / 96 |

The normal source-CPU Shinobi update saves 1,138 cycles. The longer native
sample averages 1,002 cycles saved because it also exercises periodic full
fallbacks. Its missed-read count is unchanged. Samus retains zero missed
reads in the shared-parent sample. These improvements do not establish a
lag-free roster or replace full-stage and powerup verification.

Prince's new admission uses original standing initialization, reach, grab and
hoist routines after real floor, exposure and room checks. The action49
recovery predicate retains its original bytes; only its two return operands
move. The hold latch moves inside proved owned padding to `$ABA9`, allowing
the packet to fit exactly in 48,128 bytes. The decoder is unchanged.

Eight actual Downloads terrain replays pass. The formerly failing moving-left
Up climb rests at X1260/Y112; the stopped-left approach rests at X1274/Y112.
Both retain four health and both lives. All four pipes, the reverse fourth
climb, the two first-pipe walk stops, short-pipe Up, used block from both sides
and the second-pit far-bank grab also pass. The pit receipt includes its actual
hardware-OAM check. No screenshots or videos were written.

One separately tracked landing issue remains. The moving-right brick approach
rests one pixel too low at X1244/Y113, source Y65, foot145 and native ground2.
It reproduces at the same gameplay update on CFA, e019 and 6e67. The new
admission and shared changes did not introduce it. The support assertion stays
failed while the completed-climb vertical settle is investigated.

Final evidence is `build/prince-brick-current-1130/receipt.json`. It binds eight
Downloads terrain receipts, four Downloads opening receipts, the source
component and the shared parent's thirteen-profile evidence. The automatic
patch guard is clear and installed bytes match. No backup or release asset
was made. Build storage is 2,916,393,342 bytes and 19,995 files after pruning
two more superseded Arthur startup logs while retaining their compact results.

## Delivered fixed-bank math

The fixed-bank math update is `92590755ef93bc8b2edc0fe20d099b401b9a87ba56e5bf0d7577e9757eb1140f`.
It retains the full 6e67 update and changes two existing PRG126 functions.
GetYOffscreenBits uses a shorter equivalent edge test and return path.
BlockBufferCollision omits a carry clear after an addition whose result cannot
overflow. Entry points and lookup tables stay fixed; no state or space is added.

Qualification passes 311,328 paired leaves, 91 actual gameplay pairs, 46 input
and inverse guard rejections, and 258 interrupt cuts with full live page1,
SMC, scratch, WRAM and native bookkeeping parity. Deepest ISR stack is 195.
Source checks save six to twenty-four cycles per normal update, depending on
which shared queries that character uses.

Three private paired Mesen samples and matching actual Downloads reruns pass:

| Character | Missed reads, 6e67 to 9259 | Updates / video frames | Downloads receipt |
| --- | ---: | --- | --- |
| Bass | 12 to 11 | 64 / 64 | `d6e9d80e338b0b6db5c4bf0c3644917b5a23f5250fb6229de6b95b0de00e96bd` |
| Donkey Kong | 0 to 0 | 64 / 64 | `d06a6d64034adce9c6b83bb8b001d372f122090466d95c9a4904c48e9046a031` |
| Mini Mario | 0 to 0 | 64 / 64 | `64f4a8681422e7cb3452f04c5ddb97899afd19ae2e07bd7807a1acce0a02005b` |

Bass completes more draws in this sample, so its total idle work increases
despite the instruction savings and fewer missed reads. DK saves six cycles
per update and Mini saves sixteen, with their cadence unchanged.

The final Downloads moving-left Prince replay also passes at X1260/Y112,
four health and both lives, receipt
`9871ac89737d7fe0a426760fafd650c68fe184f9e09f3a3a41f58b278acffd01`.
The earlier one-pixel moving-right landing remains open. The automatic patch
guard is clear, installed bytes match, and no backup, capture or release was
created. The frozen source receipt remains at
`build/shared-small-math-1130/receipt.json`; native receipt bindings are above
and in the current continuation note. Build is 2,918,574,213 bytes / 19,995 files.

## Delivered FF validation

The current Downloads ROM is `f7e26f1e35ff981c8450109d8c065d6fb08cd3480073c83d994c46c7e7017d9e`.
It retains the math and Prince components. The FF checker still compares all
sixteen header bytes; a two-byte comparison loop reduces a valid check from
325 to 288 cycles. Its return tail occupies the explicitly owned eleven-byte
tail. A direct foreign-owner rejection costs three extra cycles, while sampled
other-character Main costs remain exact.

A successful stage guard already has the saved A/P frame needed by the checker.
Removing its immediate pop/push pair saves fourteen cycles without changing
that frame. Two validated foot/body forwarding paths now enter their existing
trusted bodies. Their preceding full check is followed only by PLP/JMP, with
no intervening header writer. Standalone wrappers and all failure paths remain.
The UI and draw checks stay because their intervening work did not prove the
same guarantee. There is no new frame stamp, cache or RAM allocation.

Source qualification covers 23,447 mapped checker/stage/service pairs, all 132
legal C-window mappings, 136 cold Main updates over all four FF forms, and
1,270 interrupt cuts. Both composition orders with math and the exact inverse
are checked. Ten paired native opening samples also pass. For all four forms,
Mesen measures 1,806 cycles saved per update on average, and 1,843 at the sampled
maximum. Their 64 missed reads over 64 updates/96 video frames remain unchanged.

Bass, Mario, Samus, Hulk Hogan, Rash and Prince retain exact sampled Main cost
and cadence. Bass stays at eleven missed reads; Rash stays at five. Actual
Downloads reruns of all four FF forms and Bass match private receipt hashes.
The source and native evidence is `build/shared-ff-validation-1130/receipt.json`.
The automatic patch guard is clear and installed bytes match. No backup,
capture or release asset was created. Four additional old Doki/Excitebike
startup logs were pruned while retaining their compact results; build was
2,920,660,508 bytes / 19,993 files before the final small receipt update.

## Delivered Prince roof synchronization

Downloads now contains `20539f80011df9e475fcd7b48432a87cef7f696779da858a59d5ad0138a0c628`.
This retains all f7 shared optimizations. Prince now settles an exposed roof
through his original origin/foot synchronization routine. The hoist script and
X position remain unchanged. Moving platforms have precedence, both head rows
must be clear, and the existing running-support admission remains intact.
A logical foot anchor avoids treating walking-animation bobs as new landings.

A lossless cold-header compaction funds the repair: it saves 34 bytes while
preserving the bootstrap, decoder, artwork and all existing packed streams.
The completed packet uses 48,125 of its 48,128 bytes. Its positive sync gateway
uses the proved retired logical D2 / physical 0x52 lease at AF12. Other shared,
math and FF native bytes remain exact.

The initial frame-end observer sometimes interrupted native BG handling after
its falling reset at 9B7D and before its support result at 9C6E. The final brick
assertions now wait for the full native Main return, matched by physical PC and
stack depth. Support is stricter: 25 completed updates must hold exact foot144,
Y112 and ground0. The original route remains unchanged through brick-rest25.
The old f7 control still fails this check at foot145; the candidate passes.
This corrects the observation phase without weakening the gameplay assertion.

All ten actual Downloads regressions pass: running and stopped brick approaches
from each side; the second-pit far-bank grab with its hardware-OAM check; all
four pipes and the reverse fourth climb; first-pipe direction-only contact from
both sides; short-pipe run and Up; and the used block climbed from both sides.
The new moving-right landing holds X1244/Y112; the moving-left landing holds
X1260/Y112. Source qualification also covers 65,536 machine guard cases,
408 pose projections, 30 neutral updates, both 128-update walking departures
and 32 actual native moving-platform updates.

Exact source and native receipt bindings are in
`docs/qa/prince-floor-current-native-1130.json`. The patch guard is clear,
installed bytes match, and no backups, captures or release assets were made.
Build is 2,924,934,887 bytes / 19,989 files after pruning eight explicitly scoped
old generated controller logs; their compact results and all source remain.
Full-stage/powerup coverage and a lag-free roster are not newly claimed.

Further work now focuses on shared lag. Removing a redundant rare/public bank
frame and simplifying shared drawing are private candidates pending native
comparisons. Inclusive player/BG costs at DD:AFA7 and 94:BDF4 must not be
misattributed to audio; actual AudioUpdate starts at FF:F05D.

## Delivered shared bank-call reduction

The Downloads ROM is now `5f21c28f673d456d3488ec29a69b3be60596c74483720d4257ff4800561829e7`.
It retains the complete Prince repair. The common rare/public route removes
one completed bank-call frame before entering its existing public dispatcher.
All selectors, alternate checks and owning service bodies remain unchanged.
Reset and helper entry points move within their existing 90-byte reservation;
one explicit NOP supplies the final byte. All callback arguments/results,
live stack, 33 SMC bytes and mapper state remain equivalent. No state is added.

Source qualification passes 22,446 finite/transport/reset-liveness comparisons,
1,120 interrupt cases and 272 cold updates across 17 actual menu identities.
Each admitted callback saves 30 cycles. Direct compact-header extraction,
exact inverse and both composition orders preserve the Prince packet and sync.

Six paired Mesen opening profiles pass:

| Character | Missed reads before / after | Updates / video frames after |
| --- | ---: | ---: |
| Hulk Hogan | 115 / 112 | 96 / 160 (previously 163) |
| FF Fighter | 64 / 64 | 64 / 96 |
| Prince | 96 / 96 | 96 / 144 |
| Bass | 11 / 11 | 64 / 64 |
| Mario | 0 / 0 | 64 / 64 |
| Samus | 0 / 0 | 64 / 64 |

FF and Prince use fewer cycles with unchanged cadence. Bass, Mario and Samus
retain exact sampled Main costs. Actual Downloads reruns of Hogan, FF Fighter
and Bass match the private receipts. Prince's moving-right brick landing also
passes from Downloads with exact foot144/ground0 through 25 completed updates.
See `docs/qa/shared-nr-current-native-1130.json` for all bindings. Installed
bytes match, the patch guard is clear, and no backups, captures or releases
were created. Significant lag remains; shared drawing/audio work is private.

## Delivered shared drawing, audio and parser work

The Downloads ROM is `43f503d7ded9edaf65a25e4bb882a64e3e8000375d9022d7667f36bdc225ac66`.
It retains the Nr and Prince repairs and changes 149 native bytes across three
independently qualified components. No new persistent state or ROM capacity is
used. The six composition orders and inverse match exactly; all CHR, Prince
source parts, cookies and the sync lease remain exact.

The shared draw prelude skips a Samus-only bank visit for other owners, saves
temporary actor indices on the stack and shortens the phase chooser. The final
shuffle store remains. A proposed store suppression was withdrawn because two
native producer paths did not prove its input invariant; the final reflow
matches all 256 phase bytes. Qualification passes 355,584 leaf comparisons,
31 menu cohorts, 454 occupied draws and 204 interrupt/continuation cases,
including firebars, lifts, full OAM and the alternate loop.

The audio change turns one existing JSR/RTS tail into JMP while keeping the RTS
entry and all clears. It saves nine cycles when taken. Its callee has no calls
or stack reads; 1,590 comparisons, 297 interrupts and eight complete updates
preserve live stack, mapper and ordered audio effects. Only the discarded free
return word may differ. No audible-waveform equivalence is claimed.

The parser still runs all six slots, including page, frenzy, vine and spawn
work. Factoring its first-five admission and proved Y/carry values saves
60 cycles in an empty update and 48 with one active slot. Qualification passes
983,040 finite comparisons, 130 interrupts and 116 actual updates; the first
natural enemy still spawns at update92 and its following active updates match.

Seven native opening profiles pass. Bass misses seven reads instead of eleven
in the same 64-update opening. Mario, Samus and Mini retain zero. Hogan retains
the preceding 163-to-160-frame improvement; FF and Prince use fewer cycles
while their sampled cadence remains unchanged. These heavier families still
have substantial lag.

With the first natural Goomba visible, all three paired cohorts pass:

| Character | Missed reads, parent / current | Completed draws, parent / current |
| --- | ---: | ---: |
| Bass | 24 / 23 | 25 / 25 |
| Donkey Kong | 7 / 5 | 45 / 46 |
| Mini Mario | 0 / 0 | 48 / 48 |

Five actual Downloads checks match the private receipts: Hogan, Bass and Mini
openings; Mini with the visible Goomba; and Prince's moving-right brick landing
with exact support for 25 completed updates. Installed bytes match and the
patch guard is clear. No backup, capture or release asset was created.
Full source/native bindings are in `shared-runtime-current-native-1130.json`.
Build was 2,931,278,104 bytes / 19,997 files before the optional one-file FF
proposal. Further lag work must respect the remaining file headroom.

## Delivered FF heartbeat reuse

Downloads now contains `b474bf805dd5660fcc48065fcd12cb8481171177e6ba02c974ba9cc3e2b6290a`.
It retains all 43f changes. One full check now precedes the existing validated
palette tick path; the public tick/force entries remain exact. Sharing an
identical CF draw setup funds the private nine-byte entry at zero drawing-cost
change. No new state or update stamp is added.

Qualification passes 8,626 guard cases, 48 public palette cases, 1,536 draw
gateway cases, 120 complete FF updates, 48 foreign updates and 360 interrupt
returns/continuations. No header writes occur. The omitted validation removes
exactly four redundant mapping stores; all retained writes and final maps
match. The complete old/new mapping-write logs are therefore not identical.

Six paired Mesen profiles and all six matching Downloads reruns pass. Each FF
class saves exactly 314 cycles per update. Their sampled cadence remains
64 missed reads over 64 updates/96 video frames. Bass and Hogan retain exact
sampled costs and cadence. This is a CPU reduction, not a 60 Hz claim.
See `ff-heartbeat-current-native-1130.json` for bindings. The installed image
matches; the patch guard is clear; no backups, captures or release assets exist.

## Additional source workers

The built-in pool permits three helpers plus root. Two additional read-only
agents now use the installed Ollama Qwen3.5-Codex9b model through a bounded
tool loop. Their only tools are source search/read and actual-ROM disassembly;
they cannot run commands, edit source, build, launch Mesen or download models.
Each writes one small report in its own bounded root. Root reviews all findings.
The three Sol6.1 helpers retain the higher-risk implementation investigations.
Only root operates Mesen. The local server uses two parallel requests sharing
existing weights and 8K contexts; no model weights were downloaded or copied.
