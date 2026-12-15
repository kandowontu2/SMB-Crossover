# Lives acquisition and hold, December 15

Read-only study of installed `0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301`.
No ROM prototype, allocation, emulator run, or delivery change was made.

`tools/audit/study_lives_acquisition_pipeline_1215.py` source SHA256 is
`c281034a02a8dadbba71d9552d75256c064b780401a3b5c338801c2030b129d1`.
The existing `build/metal-warm-header-1214/receipt.json` holds
`Lives_acquisition_pipeline_study_1215` and `Lives_acquisition_layout_study_1215`.
All four genuine source menu/Select/Start traces reach the first lives NMI.
The source model supplies available-vblank status to the old forced-blank
reader; it does not synthesize asynchronous NMIs during a long cold call.
These are instruction costs and ordering evidence, not native frame timings.

## Why the portrait waits

`src/screen_render.s` dispatches task 0 to `InitScreen`, task 1 to
`SetupIntermediate`, task 6 to `DisplayIntermediate`, and task 7 to
`ResetSpritesAndScreenTimer`.

Actual task 0 at native3:B24A calls the current public
`MoveAllSpritesOffscreen` route, physical84:BE00. That routine is also an actor
lifecycle gate. For raw37..43, it reaches C1:B013/B062 and calls C1:AE00
`CoCold`. Jay/Steve's stack-typed path is C1:A696, with the genuine A6AA
return word and seven-byte staged descriptor. It also calls AE00. Contra
Force reaches its independent resident cold kernel, physical78:CE68.
The expensive call completes before task 0's actual name-table clear at
3:B279, before task 1 palettes, and before any lives text or portrait.

| Genuine owner | Cold span, source cycles | Task-0 PPUDATA reads |
| --- | ---: | ---: |
| Mario | 1,477 (foreign Jay/Steve gate only) | 0 |
| Prince Persia | 8,188,685 | 36,844 |
| Jay McCray | 8,166,490 (CoCold), 8,167,145 including typed outer gate | 31,918 |
| Burns / Contra Force | 4,173,691 | 29,473 |

Every heavy entry is actual `(OperMode, OperMode_Task, ScreenRoutineTask,
CrossoverMenuState) = (1,1,0,0)`, `DisableScreenFlag=1`, and mirrored mask 0.
`OperMode_Task` is $0773; $0772 is the second reserved OperMode byte.

CoCold's current admission at AE45..AE64 explicitly checks mode1,
FamilyMainCommit bit0, DisableScreenFlag nonzero, Mirror_PPUMASK&$18 zero,
and negative NmiDisable. Copy/readback, paired full16-byte publication, and
failure invalidation follow. Calling that same routine during a visible
hold would violate the established admission contract.

## Palette and A1 dependencies

Direct entry-to-return `GetPlayerColors` spans, separated from the rest of
task1, are:

| Owner | Source cycles | Private executable code reached inside the color call |
| --- | ---: | --- |
| Mario | 1,699 | none |
| Prince | 1,783 | RAM2:216 instructions; RAM3:3 |
| Jay | 1,848 | none |
| Contra Force | 996 | RAM2:44 instructions; RAM3:36 |

Therefore Prince/CF cannot obtain their current task1 colors by merely
moving the acquisition call after the portrait. They need a separately
bound ROM palette route. Jay is a narrower first case, but ROM execution
alone does not establish that its palette path reads no private data or
headers. That read closure remains required. The current task6 sequence
also invokes DrawPlayer_Intermediate, X5PortraitRender, and the original A1
text/palette chain before the late six-owner static overlay. The overlay
currently repairs a finished picture; it does not bypass these early
dependencies. Any early ROM picture must replace or admit that chain
without replaying full constructors, leaking temporary identity, or
changing canonical names and typed public frames.

## Intentional hold and exit

`src/game.s` decrements interval timers once every21 Main updates: its
IntervalTimerControl ($077C) counts down and reloads $14. ScreenTimer
($079D) belongs to those interval timers. The current Ready publication
sets timer0 while text/CHR/OAM are pending; the first task7 call after both
queue head and ReloadCHRBank clear releases DisableScreenFlag and sets
ScreenTimer7 without incrementing the task. The native fast wait then
costs13 cycles until expiry. Expiry restores the qualified CHR loan and
advances to task8 area parsing.

Thus the roughly141..162-frame native lives-to-stage interval reported by
root is predominantly the original seven interval ticks, not that many
frames of blocked CPU. A blocking loader displayed behind a ROM portrait
would not advance these Main-owned timers. Leaving the old task7 hold
afterward would only mask the acquisition delay. Real overlap requires
cooperative cold work during task7, or an explicitly justified elapsed-hold
repayment that preserves the other Main/timer/caller contracts.

## Feasible source transport, and current boundaries

There is no safe one-call relocation. A concrete staged design would:

1. Retire/invalidate the old owner and mount only the existing small cold
   bootstrap while blank. Do not publish a ready header.
2. Publish a ROM-only lives picture and independent palette/text through
   the existing two-phase visibility boundary.
3. During task7, run bounded cooperative decoder quanta. A typed lives-only
   NMI source pump performs archive reads only inside vblank, with exact
   map, CHR-last-set, PPU cursor/latch/scroll restoration before rendering.
   The ordinary music path remains intact.
4. Preserve the original independent copy/readback passes and full header
   commits. Keep task8 blocked until both acquisition succeeds and the
   original visible hold expires. On failure retain invalid headers and
   the existing recoverable cold failure behavior.

Prince already stages packed streams in its actual loader source buffers;
the first source/destination/packed/decoded tuple is
`[$C500,$A000,6466,8159]`. Total packed input is16,353 bytes, read twice.
The four original staging tuples and decoded payloads are bound in the
layout namespace. These live source regions are an alternative to a new
arbitrary buffer, not free memory for coroutine context. Some later source
and destination extents overlap earlier cold workspace, so each lifetime
must be checked against the actual four-stream order `[0,3,1,2]`.

Jay/Steve's 2KiB copied prefix has a941-byte kernel/header at B800..<BBAD.
The remaining1,107 bytes are the original compressed-input head, not an
approved unused gap. Any reuse requires actual alias/data reader closure
and exact restoration. The later actual mount census distinguishes this
2KiB generic staging copy from the secondary **1KiB** executable mount at
B800..<BC00. The qualified byte-codec child uses only the83 bytes from
BBAD..<BC00, for an exactly1,024-byte header. It shifts the compressed-input
start and keeps both original mount protocols; it does not authorize
execution aboveBC00 or invent a stronger mount-fault guarantee.

Contra Force's already invalid FF BSS scratch
prefix spans A000..<A500; its executable mount occupies A000..<A200.
A200..<A500 is a concrete existing cold-workspace candidate, with the
current resident's full1,280-byte FF restore/readback before cookie
publication. None of these observations grants new writes or storage.

Even a128-byte-per-vblank pump needs at least256 deferred refills for
Prince,218 for Jay, and227 for CF after their small initial bootstrap,
including the currently measured stream dummy reads. A64-byte pump needs
at least512,435,453 respectively and would be too slow. These are input
throughput lower bounds, not completion estimates. Decoder CPU, context
swaps, source wrap, DMA parity and audio still need exact budgets. No
256-byte pump is assumed to fit vblank: an ordinary indexed loop exceeds
the available window.

Current actual E127:E34D..E36C adds another required dependency: busy NMI
with DisableScreenFlag0 unconditionally arms IRQ31, installs the gameplay
upper scroll, and executes CLI. It has no lives/task7 test. A long visible
loader would take that path repeatedly. The source pump therefore also
needs a typed lives-acquisition busy-NMI path that suppresses that
gameplay split while retaining completed lives OAM/CHR. It must not alter
the imported E-bank copies or normal gameplay implicitly.

## Recommended next decision

The pipeline is plausible but not yet qualified or funded: missing pieces
are ROM-only palette/A1 admission, private continuation/33-SMC/stack
storage, bounded decoder yields, lives-only NMI split behavior and PPU
restore, and complete cold failure/readback/header-last equivalence.
No prototype should be composed before those contracts and precise
owned spans are established.

In parallel, measure a faster shared cold codec inside the existing
per-packet kernel envelopes for Prince and Jay/Steve. CF already uses the
qualified ZX02 family. A compatible codec change can reduce total loading
time while retaining the existing forced-blank lifetime and caller
contracts; it is a smaller next experiment than a shared coroutine. Keep
all current payload bytes, independent readback and publication guarantees
as the oracle. No such codec candidate was made in this study.

The subsequent qualified deliveries are recorded in
`cold-speed-delivery-1215.json` (Prince/CF) and
`loading-followup-delivery-1215.json` (Jay/Steve, WWF and common copy).
Those reduce CPU work under the existing forced-blank protocol. They do
not implement the cooperative visible-lives pipeline described above.
