# Gameplay lag reduction status

The goal is active. Shared optimizations come first, followed by each character and alternate. Music remains enabled.

The verified nightly is **6e72d37e** in `C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes`. The same bytes are available from the [stable tester link](https://drive.google.com/file/d/1B0E83IyBxbL-jfQm5_-cTYsmdlNlfs19/view). Source was pushed with the CF graphics repair. GitHub releases remain empty.

## Delivered improvements

Savings below describe the stated test, not every character or scene. Inclusive native cycle measurements include interrupts.

| Change | Measured benefit |
|---|---|
| Shared visibility call frames | 35 cycles per ordinary call; 37 for Little Mac |
| Final Fantasy music echo | 223 source cycles per music call |
| Final Fantasy accepted dispatch | 612 source cycles per update |
| Quick Man empty work | Lower CPU cost; opening lag count 64 to 62 in its recorded sample |
| Arthur warm header | 1,155 cycles per update |
| Karnov result transport | 27 cycles per private callback |
| Wrestler retained context | 1,752 source cycles per update across all six wrestlers |
| Shared paired-header checks | Excitebike opening lag count 64 to 32; lower costs for several other owners |
| Metal Storm warm header | 360 cycles per successful check; native opening, attack and enemy-approach costs reduced |
| Contra Force headers | 1,596 source cycles per update for all four members; native savings vary with interrupt phase |
| Shared attribute renderer | Up to 560 source cycles per tested dense draw; small savings in native opening scenes |

Most heavy characters still have lag. Lower CPU cost alone is not evidence of a lower lag count. Beans' longer enemy-approach sample dropped from 245 to 243 missed controller-read frames; the other CF samples kept their existing counts.

## Verification and remaining work

All 101 playable identities have recorded empty-opening idle/walking and short initial-ability observations. All 101 identities also have a longer approach observation, including incomplete runs; complete results are in [the aggregate receipt](global-lag-progress-1214.json). A completed baseline is not a claim of a lag-free character.

Mini Mario has zero skipped-NMI counts and zero missed controller-read frames in the tested opening, attack/jump and first-enemy approach, with music active. Kirby also has zero in the corrected walk-before-inhale approach. These statements do not cover every level, upgrade or weapon.

The uniform approach script does not suit every moveset. Some runs end when the character leaves ordinary gameplay; Kirby's original run inhaled in place. Such observations remain marked incomplete. A separate walk-before-attack protocol covers Kirby and Bass. The first attempt to enable that protocol failed to forward its flag; those duplicate observations are explicitly retained as invalid fixture results and excluded from the corrected protocol.

Iron's measured 240th-update endpoint is exactly equal before and after the CF change. A later terminal snapshot differed by one pixel because it may include an additional unmeasured partial update. Both observations are preserved.

Next work is larger savings from repeated dispatch, inactive actors and private callback transport, then remaining character-specific bottlenecks. Heavy upgraded weapons, populated rooms beyond the opening and long gameplay runs still need verification. Bowser and additional transport candidates are private until qualified.

Three GPT-6.1 Sol helpers handle source investigations; root owns the single Mesen queue. Tests use bounded aggregate receipts without videos or image sequences. Superseded generated baseline/Quick/Arthur receipts were removed only after preserving their exact contents in Git-tracked documentation. Their former build paths are not current inputs.

## Evidence

- [Shared paired-header source and native evidence](shared-pair-header-lag-1214.json)
- [Contra Force source evidence](cf-header-lag-1214.json)
- [Metal Storm source evidence](metal-warm-header-lag-1214.json)
- [Shared renderer source and delivery evidence](shared-attribute-render-lag-1214.json)
- [Full native observations and delivery checks](global-lag-progress-1214.json)
- [Anonymous tester-download byte verification](shared-nightly-current.json)

Current optimizations assume normally initialized, matching-build producers. They do not promise compatibility with corrupted immutable headers or old savestates. Source comparisons and actual native controls retain their individual scopes in the receipts.


The CF graphics overlap is repaired in6e72d37e. All four actual Downloads cold launches and airborne image hashes match the verified candidate; a native projectile also renders correctly. First CF load costs roughly three extra seconds; warm lag counts are unchanged. See [CF repair evidence](cf-chr-repair-1214.json). The lag goal remains active.
