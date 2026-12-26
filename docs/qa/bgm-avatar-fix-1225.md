# BGM portrait repair

Current Downloads nightly: **F14993A8**. The [delivery receipt](bgm-avatar-fix-delivery-1225.json) records the tested installation over 4D9.

The first fault occurs after a cold song load: foreground sprite data and CHR are correct, but hardware OAM loses the first two sprites before the next normal DMA. The repair resets OAMADDR and transfers all 256 sprite bytes before restoring rendering. This runs only in Mode 0; warm loads and Mode 1 retain their OAM behavior. Some initial Start loaders still run in Mode 0, so six real lives-to-stage starts are included in the controls.

The second fault is a stale Celeste active flag after browsing Contra Force. A Colors-only thunk forces Celeste's genuine initialization during menu rendering. Other Ensure callers retain their original behavior. The thunk uses an exact duplicate cold arm in the existing function; the live helper at BD16 is unchanged.

Validation so far:

- 131,072 Colors/Ensure ABI cases and 64 cold/warm loader cases pass.
- All 56 native avatar transitions pass with zero incomplete sprites, wrong-color revisits, or continuity failures. The old targeted run had seven incomplete states and two wrong-color revisits.
- Eight native controls pass: Options movement, DK visit/leave/revisit, and Mario, Celeste, Arthur, Jay, GB Pit and Burns lives-to-stage starts.
- Mario and Celeste menu/card images match 4D9 exactly; their measured confirmation times remain 18 and 35 frames.
- The ordinary caller first-use check passes. The final forced-NMI check also passes: all required BGM and initialized Start contexts preserve the checked state and do not read or write the five retired operands between rendering re-enable and loader return. Forty NMI and forty masked-IRQ probes were observed, including incidental roster initialization.
- The exact Downloads filename passes cold boot, all 56 BGM transitions, and Jay/Celeste lives-to-stage checks. Native observations match the private candidate exactly; same-name patch guards pass.

**Cold song loading still blanks the screen.** The repaired native run counts 203 black frames across eight cold song starts, including 106 for Sunny. This candidate repairs avatar publication; it does not make those loaders asynchronous.

Selected source components are `study_bgm_cold_oam_mode0_1225.py` and `study_bgm_celeste_colors_scoped_1225.py`, joined over 4D9 by `compose_bgm_avatar_fix_1225.py`. The older combined Colors trial failed its exact preimage check; the unconditional OAM proposal is not selected. Do not compose either trial.

The separate `plan_options_changed_row_1225.py` proposal is rejected for delivery: its 25-byte changed-row packet changes the final PPU address. A 29-byte variant adds the focused cursor command to preserve that address; qualification is in progress. Neither variant is in F149.
