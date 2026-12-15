# Private menu NMI header candidate

Source component: `tools/audit/compose_menu_nmi_header_1215.py`.
Apply `compose(raw, grant=True)` after the corrected palette budget; reverse
with `inverse(raw, grant=True)` before its parent layers. It accepts disjoint
UI descendants through exact local preimages. No ROM file is emitted.

The aligned parent is `004351e7f3fa1c60d972c4e081383d8dceb64ac818ac80569dc6ac172d5ceba1`.
The private candidate is `0c7bd2f79165cbc546ab2aca6ab2e42ce3a3ab59cc9b77017048134e9c93b0c4`.
It is not installed or delivered by this component.

## Machine scope

- Physical66 BB30..<BB50: 28-byte post-validator admission wrapper and four
  padding bytes, replacing the retired old HandlePalette11 function.
  BB75's call goes through the wrapper, which retains MenuRemoveHint first.
- The wrapper requires MenuState2, mirror PPUCTRL bits0/2 clear, and an
  already nonzero ReloadCHRBank request. It marks that request81. It does
  not force a CHR reload or change the queue/name publisher order.
- Physical126 804E replaces `LDA($00),Y; ASL` with `JMP CE5B`.
- Physical116 CD28..<CE70: full328-byte PnHudPreUpdateScreen source bound
  exactly, with seven forward inverse-branch/JMP pairs changed to equivalent
  native branches. The307-byte function keeps entryCD28 and followingCE70.
  The19-byte helper uses CE5B..<CE6E; the last two bytes remain padding.
- Helper bytes are `AD4601 C981 D006 B100 AA 4C9BC9 B100 0A 4C5180`.
  Its predicate is **exact CMP81**, not BIT/BMI. All other reload values
  take the unchanged generic header at8051.
- Physical116 C999..<C9FC: remove the redundant SEC after TXA in the
  eight-byte literal chunk, reassemble internal branches and add one padding
  byte. EntriesC999/C99B/C9FC stay fixed. CPX8 already established carry;
  the unrolled INY/LDA/STA and TXA preserve it.
- Palette capture, native8051..<8092 header/pointer/scroll code, all CHR,
  music archives, E-window code and audio drivers remain literal.

The C116 placement is necessary: imported music can retain E109/E110.
The current C93 NMI gateway pushesCD27 and tail-mapsC116 through80C5, so
the new helper shares the original FastCopy mapping.

## Source checks

All results accumulate in the single existing
`build/metal-warm-header-1214/receipt.json`.

- `menu_NMI_header_closure_1215`: exact original function reassembly and
  instruction CFG equivalence; seven relaxed forward conditions; no
  external body-operand leads in C116, no oldBB30 operand leads after the
  corrected palette parent, and no relevant common144/RDA224 ingress.
- `menu_NMI_header_all101_1215`: all101 identities ×4Dpad+Select,505 cases.
  Exact public menuAXYP, queues, final entire PPU/palette/OAM/CHR, eight WRAM
  banks, maps and persistent native state. Worst mask completion with
  worst514-cycle DMA is2367, versus2506 before.
- `menu_NMI_header_return404_1215`: all101 identities ×4 actual away/NMI/
  reverse/NMI schedules,404 more cases; all909 total pass with the same2367
  worst. DKJr's genuine resolver behavior is retained.
- `menu_NMI_header_transport_1215`: 1,024 generic controls/pointer-wrap
  cases plus378 admitted literal cases;144 structured HUD guard/cancel/
  prefix controls; actual12IRQ and12busy-NMI admission cuts, minimumSP196;
  six normal-NMI controls under E109/E110/E127. All nine reached normal
  helper heads have I=1. These are source CPU checks, not hardware phase
  measurements.
- `menu_NMI_header_foreign_deadlines_1215`: seven genuine stage starts,
  actual ColorRotation queue producer, and three explicit initialized Bell
  capture triggers. Queued capture2065→2080; sampled worst remains295cycles
  before reload-end reference2375. The generic15cycle tax is retained.

WWF→Alex saves139cycles; Rash/Zitz→SMB3 saves139. One of505 inputs is
slower: Tank→Mini overwrites the request marker in MiniFinish, giving
2139→2180cycles. Generic dispatch costs **15cycles per command**, including
the new JMP hook; SEC removal saves2 per eight-byte chunk. Foreign queues
therefore need deadline controls, including Parodius palette capture.

Root owns native scanline/DMA-parity/phase checks and delivery. The2367
source worst case has only about8cycles before the pre-render reload-end
reference2375; source cost alone is not a no-flicker acceptance claim.

The omitted2000 writes also affect the PPU's temporary t nametable bits,
even when the stored register value is identical. This is an intentional
private-NMI projection, not standalone fast-UpdateScreen t equivalence.
The retained post-UpdateScreen bytes `AD7907 8D3801 29FC 8D0020`
(`LDA Mirror_PPUCTRL; STA IrqScrollBit; AND#FC; STA2000`) restore those bits
at E109/E110/E127:E3C9, before DMA/mask enable and pre-render transfer. The
normal helper runs with I=1; Menu2/OperMode0 excludes the intervening
Parodius palette-read path. The actual trace verifies no intervening2007
read and restoration at sourcecycle1164 for Alex,1125 for SMB3Mario, before
DMA. Generic fallback retains the original writes.

Frozen composer source SHA256:
`45086c97ce77d43a2462505aa45f71c62a4089a7c86e7eeaa951c22f9ad5ccb5`.
The final3,119,266-byte aggregate SHA256 is
`176813079a56228cd11acdfae2eb3ca996c4cca8090c94734e82c9d00eb24d5b`.

The first broad matrix accidentally refreshed dynamic C116 but retained the
cached fixed126 low window. Its compact invalid-fixture ledger is retained;
it ran only SEC removal and is not a candidate failure or qualification.
The corrected matrix refreshes both views and binds all505 old costs to the
previous completed baseline ledger.

## Contract limits

Admission follows the real validator; final normalized commands are literal
stride1. The native boolean CHR publisher consumes81 and clears the request
before new controller polling. Busy AtomicMenu NMI retains it. Mode8 and
private Mini calls do not receive new markers. Normal initialized producer
lifetime and current typed mapper/reader contracts apply; arbitrary corrupt
reload81 values, synthesized private body pointers and old savestates are
not qualified.
