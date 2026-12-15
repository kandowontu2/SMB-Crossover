The source-qualified portrait candidate is `208e76cbe509df2f4da87ff29c64aed8111bb782fd11d86678fbe298fe450a43`, on installed parent `a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8`. It fixes the five blank initial-life portraits (GetSu Fuma, Shinobi, Metal Storm, Donkey Kong Jr., Prince of Persia) and the malformed Excitebike portrait by reusing their existing colored menu publishers.

Production composition is `compose_lives_chr_loan_1214.compose(raw, grant=True)`. Its inverse accepts the expected parent SHA256 and the same explicit grant. The composer SHA256 is `a17c6720e25e5a6c9cb8cfd419c9dc5049ddee40110282f5b9462367888acbe3`. `compose_lives_native_candidate_1214.py` is the root native adapter; the older `compose_lives_menu_portraits_1214.py` remains a source-template dependency, not the production adapter.

The change owns native PRG3 `$B325..<$B345` and physical PRG111 A-window `$BE1A..<$BEFA` (224 bytes) plus `$BFBA..<$BFF3` (57 bytes of its 64-byte grant). Names retain `$BEFA..<$BFBA` unchanged. The music pool through `$BE19` and vector suffix `$BFFA..<$C000` remain literal. See `ui-prg111-grant-1214.json`.

The original DPI, X5 and A1 caller frames remain intact. The publisher runs after the original A1 text writer and retains its source-bound 30-byte World/Lives command stream. It translates only visible OAM cells by −24 X and −71 Y, placing opaque feet at Y120. Hidden F8 rows never wrap into view. All12 CHR bytes and all15 expanded CHR metadata bytes (12 modes, special upper, HUD upper and wide flag) are borrowed in hidden OAM non-Y cells and restored when the real task7 timer expires. Task9 restores the complete stage palette before gameplay.

The final native relay preserves the original 13-cycle nonzero timer path. Its qualified predecessor `638df3f08566946bcddea8d2f7be3496fc2bd2bc0774023c3846b5ad9caa42ac` differs only in those32 native bytes; all private helper/data/CHR bytes are identical. The direct ResetScreenTimer path executes the same13-byte common sequence relocated five bytes, with the same JMP-only caller stack. The zero-timer path adds a pure RAM precheck; the public timer matrix and final interrupt/caller controls bind this explicit lift. Predecessor observations retain their own hash.

Source checks are accumulated in the single existing `build/metal-warm-header-1214/receipt.json`, finalized under `lives_chr_loan_final_source_1214`:

- 7,680 public timer cases: both entries, all15 ScreenRoutines task values, timer0/1/7/255 and all64 physical flag combinations. AXYP, live stack, maps, VRAM and actor/music memory match on the unaffected route.
- Genuine Mario, Sonic and Burns menu/Start/lives controls retain their original published state.
- All six predecessor menu/lives comparisons retain every nonpalette VRAM byte, use the actual menu shape/colors, preserve actor/music WRAM1..7, and match all32 stage palette entries, all12 hardware CHR slots and every visible OAM cell through the first enemy or160 walking updates.
- Final warm arenas run32 real B+A stage updates, then the original DisplayIntermediate using typed new-life controls. Whole UI publication preserves actor/music WRAM1..7. At every reached added head, 832 actual IRQ and832 current busy-NMI injections preserve raw AXYP/SP/PC, live stack, all33 SMC bytes, ZP03..0A, OAM, live text queue, all15 metadata bytes and actor WRAM1..3. Minimum observed SP is182.
- Actual final main-thread continuations never read retired FRC operands `$0162/$016C/$016D` before rewriting them. NMI transport-copy reads are separated and covered by exact33-byte ISR preservation.

Foreground DisplayIntermediate cycles are:

| Character | Parent | Candidate | Added |
|---|---:|---:|---:|
| GetSu Fuma | 3,886 | 7,428 | 3,542 |
| Shinobi | 6,241 | 9,728 | 3,487 |
| Metal Storm | 6,109 | 9,596 | 3,487 |
| Donkey Kong Jr. | 5,939 | 9,566 | 3,627 |
| Prince of Persia | 5,766 | 9,253 | 3,487 |
| Excitebike | 8,650 | 12,137 | 3,487 |

Task7 repayment is371→960 cycles (+589) for each. Held-life timer callbacks remain13→13 cycles. These are source foreground intervals, not physical frame budgets or inclusive native Main timings.

Replay the final receipt with `run_bounded_build_v1.py --output build/metal-warm-header-1214 --resume --max-files 1 -- python -B tools/audit/finalize_lives_chr_loan_1214.py --output build/metal-warm-header-1214`. The detailed source harnesses are `qualify_lives_chr_loan_1214.py` and `qualify_lives_portrait_isr_1214.py`. Root owns native qualification, installation and delivery. The warm source arena is not a physical-death simulation, and this source result makes no hardware-scroll, arbitrary corrupted-tuple or old-savestate claim.

The separate `audit_chr933_actor_readers_1214.py` rebinds54 current tables and91 typed actor domains for the proposed CHR933 suffix. The only inherited933 intersections are Bowser cold readers; current PRG36 `$B589..<$B5AE` redirects row6 to protected925, giving actual pages927,928,929,930,931,932,925,934. CHR933 offsets613..<1024 are411 FF bytes and have no remaining native actor intersection under that domain. Namespace `CHR933_actor_reader_exclusion_1214` records this exclusion. It is not an allocation: Zelda/music readers and the proposed RAM4 workspace require the separate audio audit.
