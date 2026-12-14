# Lag reduction, December 14

Goal active. Profile shared work first, then every playable identity and
alternate during idle, walking and ability use. Keep music active. Preserve
gameplay and sound. Deliver only tested improvements.

Installed baseline is 39cd6be4. Raw observations are in
build/global-lag-1214/baseline.json. The controller chooses different sample
lengths by character. Mario and Mini Mario each ran 48 idle and 16 walking
updates. Prince ran 48 idle and 48 walking updates. Compare per-update costs,
not the raw totals across these different windows.

| Character | Idle mean cycles | Walking mean cycles | Reported lag NMIs |
|---|---:|---:|---:|
| Mario | 15,682 | 15,444 | 0 |
| Mini Mario | 13,663 | 14,336 | 0 |
| Prince Persia | 31,951 | 32,185 | 96 |

Prince peak was 42,259 cycles. Inclusive costs contain interrupts. Separate
music, rendering, bank dispatch and actor work before choosing an optimization.
No ROM changes have shipped under this goal yet. Existing character-specific
controller lengths must remain explicit when broadening the roster sample.

The shared far-call profile is build/global-lag-1214/dispatch.json. It matches
return address, physical mapping and stack depth. Costs are inclusive and
nested, so they must not be summed. Shared target BF:AD21 averages about
6,366 cycles for Mario, 5,796 for Mini Mario and 16,582 for Prince. Prince
also calls 03:DF1E 724 times over 96 updates. Inspect these routines and
their caller AB3B before selecting the first shared optimization.

Three Sol 6.1 xhigh agents are auditing dispatch, render/collision, and audio.
The callback no-op investigation is provisional. A logical far-call bank is
not necessarily the physical bank at the target PC. Bind actual native
mapping before treating static DF1E disassembly as the executed routine.
Prior source references are bub_native_noops_1113.py and
compose_shared_c1_frame_unroll_1130.py. Root retains the emulator queue.

The native target probe confirmed 724 DF1E executions for Prince, owner $26.
Address conversion reports bank index 2, but the authenticated loaded packet
establishes this is WRAM metadata. Literal cartridge bank 2 is unrelated.
The render agent decoded the current metadata and confirmed DF1E starts
PHA / LDA $0179 / SEC / SBC #$18. Evaluate the loaded role dispatch path
and exact caller flag dependencies for any early return optimization.

Current roles-and-audio observations are appended to dispatch.json. Prince
WRAM2 roles over96updates: $00=96, $03=96, $06=48, $1B=96, $1E=96,
$24=96, $27=96, $2A=4, $66=96. Emulated memory type49 confirms WRAM.
Audio entry F05D observed96calls,246628inclusive cycles,5305maximum.
This is about2569cycles/update for Prince. The live-span filter observed
zero audio calls for Mario/Mini, so those zero counts are not audio-cost
measurements. Qualify shared carry-only scalar leaves before larger changes.

Reproducible current profiling script is tools/audit/profile_global_lag_1214.py.
Run through the bounded runner with --resume and output build/global-lag-1214.
Added Samus Aran and Bass48idle/16walking samples. Inclusive mean cycles:
Samus18517idle/18995walk, Bass21780idle/22123walk. No installed changes yet.
Current role3 publishes real graphics descriptor state and is excluded from
the early-return candidate. The dispatch agent owns roles27/69 qualification.

The scalar shortcut needs more local code space and is a small Prince-only
benefit, so it is secondary. Rendering audit found an existing uninstalled
global prototype in compose_shared_empty_world_draw_v2_1204.py. Current
PRG4 A038 retains the old shuffle loop. Rebase and qualify the prototype's
empty-descriptor admission, including firebars and live-object transitions.
It remains explicitly unqualified and must not be installed from historic
receipts alone. The render agent owns this investigation.

Prince audio read-adapter finite comparisons passed58048cases at13cycles
saved/read. This is a small secondary optimization, not a solution to current
Prince lag. Its original-score oracle was still running when noted here.
