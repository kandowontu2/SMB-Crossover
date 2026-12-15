# Initialized menu palette budget

`tools/audit/compose_menu_palette_budget_1214.py` reuses physical PRG66
`$BC33..<$BCCC` (153 bytes) and `$BCCC..<$BDB0` (228 bytes). The new functions
use 126 and228 bytes. The complete original381-byte preimage is bound in the
composer. No CHR, music storage, mapper code or NMI code changes.

Parent: `a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8`.
Standalone candidate: `94cd3888b9e6d2b8b97c58dc494bb37ccdfbb3e5f7b057b33c34f5bf1a44d980`.
Composer source: `14e90c8f32955f9f87ac8dcfa3e4ee1009e0a86126e6541204bb3125548d7fe6`.

The existing validator still admits the complete queue before normalization.
The change removes repeated black universal-color and constant guest-weapon
palette writes, removes fully shadowed body-color packets, and joins a final
body palette with an earlier three-color second palette through its existing
black universal-color slot. Unknown colors are retained. Native0 keeps its
four-byte first body palette: Mini Mario's existing palette guard depends on
that exact packet shape. The first prototype missed this dependency and was
rejected by the complete public AXYP comparison; it is not this candidate.

The predicate at `$BB5F..<$BB70` admits initialized title menu states2 and8,
with OperMode0 and VRAM_Buffer_AddrCtrl0. The `$BB70` validator call remains
literal. If the shared34-byte preview worker is present, only its DrawOnly
target immediates change, from `66:AAD5` to `66:BB50`. Compose names, shared
worker and browser before this component. Invert this component before the
frozen shared-worker inverse. A later alignment child must be composed after
this component and inverted first; no commutation with such a child is claimed.

The palette invariant is the normal title producer, rather than RAM power-on
contents. Actual GetAreaPalette loads the native full32-color palette before
the blank character-select page. All four area palette tables contain the
same `$3F19..$3F1B` triple `$16,$30,$27`. The initialized page owns black `$0F`
universal colors. The complete101 current palette/preview producers retain
that P2 triple. Root separately observed the same triple after genuine
unmodified boot → Options → BGM entry. The abbreviated UI.seed fixture alone
does not establish this invariant.

`qualify_menu_palette_budget_1214.py --matrix` executed actual blankBuildScreen
and Select cycles for all101 current identities, with Main's busy flag set
before foreground menu calls. Public AXYP, complete final PPU VRAM/palettes,
OAM, CHR, all8 physical WRAM banks, maps and persistent native state match.
The retired stack and normalized queue storage are private scratch.

`--isr` executed real current IRQ and busy-NMI at368 reached new instruction
heads over actual BuildScreen and the three reproduced Up targets:736 vector
cuts passed, minimum SP193. Raw AXYP, live stack, all33 SMC bytes, native and
eight-bank state, maps and PPU effects match the unchanged standard ISR.

The aggregate is `build/metal-warm-header-1214/receipt.json`, namespaces
`menu_palette_budget_all101_1214` and `menu_palette_budget_actual_ISR_1214`.
The latter also repeats the final candidate's actual target/NMI comparisons:

| Up target | Old mask completion | New mask completion | Saved |
|---|---:|---:|---:|
| slot0 →24 |2434|2250|184|
| slot1 →25 |2523|2251|272|
| slot4 →28 |2421|2317|104|

These are source instruction cycles plus a worst-case514-cycle DMA and the
four-cycle mask store. Physical PPU phase and header-pixel checks belong to
root's native qualification; source timing alone does not establish visibility.
Root's first prototype integration passed all three previously failing native
header checks, but those ROM hashes must not be relabeled as this corrected
candidate. Full BGM source and final integrated native checks remain separate.

The new DROP ends before `$BCB1`. All101 current publishers and normal NMI
made zero instruction/data reads through any PRG alias of `$BCB1..<$BCCC`
(27 bytes). There are no code constants or tables there. A proposed nested
24-byte alignment table at `$BCB2..<$BCCA` still requires root's explicit grant;
the source-funded tail is not an automatic allocation to another component.

This covers normal initialized title/roster producers and the actual browser
contract. It does not accept arbitrary corrupted palette contents, tuples or
old savestates, nor change gameplay palette behavior.
