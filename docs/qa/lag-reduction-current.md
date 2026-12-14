# Gameplay lag reduction status

The goal is active. Shared optimizations come first, followed by each character and alternate. Music remains enabled.

The boot fix is delivered. The active user detour is now to audit and repair every character and alternate on the lives-left screen, including consistent names throughout the game. Lag reduction resumes afterward.

The verified nightly is **a9d81864** in `C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes`. The same bytes are available from the [stable tester link](https://drive.google.com/file/d/1B0E83IyBxbL-jfQm5_-cTYsmdlNlfs19/view), anonymously byte-verified after its December 14, 6:39 PM update. GitHub releases remain empty.

The shared archive decoder now uses a sentinel bit buffer and an inline reader. Actual Downloads cold boot reaches the visible title in 336 frames instead of 393: 57 frames, about0.95seconds, saved. The complete archive is still loaded at boot; all11 decoded records and shared streamed Sunny restoration retain their exact outputs and public state. No loading screen or lazy loading was introduced.

Six representative owners passed the short opening/ability comparisons and exact installed replays. The longer Celeste approach still ends in the same death at Main194/worldX301 in both builds; it is retained as an incomplete observation. All28 Sunny/ZeldaII Music Test choices and nine Sunny SFX choices passed, with matching static pixels, audio-tick counts and APU-write counts. Raw maximum NMI times differ by at most one cycle; three added native checks confirm OAM DMA phase alignment accounts for that tolerance. Waveform equivalence is not claimed by the menu test.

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
| Contra Force private callback return | 979 source cycles per update across all four members; combined native idle savings about 1,250–1,307 cycles per update |
| Sonic contact returns | 480 source cycles per update for Sonic and Super Sonic; combined native idle savings about 743 cycles |
| Bowser warm header and shared empty actors | SMB1 Bowser opening lag count 64 to 33; enemy approach 240 to 200. SMB3 Bowser approach 252 to 241 |
| Shared empty-actor shortcut | 527–578 source cycles saved on empty draws; occupied draws can cost 41–206 extra cycles. Ten owners tested individually, nine in the combined build |

Most heavy characters still have lag. Lower CPU cost alone is not evidence of a lower lag count. Relative to the repaired CF build, the latest combined enemy-approach samples reduced Beans from 243 to 242 and Iron from 243 to 241 lag NMIs. Burns and Smith kept their counts. Sonic's counts also remain unchanged. These are bounded opening scenes, not full level clears.

## Verification and remaining work

All 101 playable identities have recorded empty-opening idle/walking and short initial-ability observations. All 101 identities also have a longer approach observation, including incomplete runs; complete results are in [the aggregate receipt](global-lag-progress-1214.json). A completed baseline is not a claim of a lag-free character.

Mini Mario has zero skipped-NMI counts and zero missed controller-read frames in the tested opening, attack/jump and first-enemy approach, with music active. Kirby also has zero in the corrected walk-before-inhale approach. These statements do not cover every level, upgrade or weapon.

The uniform approach script does not suit every moveset. Some runs end when the character leaves ordinary gameplay; Kirby's original run inhaled in place. Such observations remain marked incomplete. A separate walk-before-attack protocol covers Kirby and Bass. The first attempt to enable that protocol failed to forward its flag; those duplicate observations are explicitly retained as invalid fixture results and excluded from the corrected protocol.

Iron's measured 240th-update endpoint is exactly equal before and after the CF change. A later terminal snapshot differed by one pixel because it may include an additional unmeasured partial update. Both observations are preserved.

Next work is larger savings from repeated dispatch and music-active interrupt work, then remaining character-specific bottlenecks. Mr. Gimmick's full and busy music interrupts are costly; their separate source costs must not be added to an interrupt-inclusive native Main measurement. Heavy upgraded weapons, populated rooms beyond the opening and long gameplay runs still need verification.

The latest bundle passed 27 baseline/candidate native comparisons: opening, attack/jump and enemy approach for both Bowsers, all four Contra Force members, Sonic, Super Sonic and Mini Mario. Logical measured endpoints match. All nine actual Downloads attack/jump receipts match the private candidate. The four Contra Force airborne images and Burns' projectile image also match exactly.

The additional empty-actor music review passed 7,878 source NMI executions across all 101 initialized identities: 39 legal cue states, each with normal and genuinely captured busy contexts. None read or wrote the changed scratch counter, establishing independence from its incoming value in those traces. Separate current native SFX graph checks cover the ordinary and Bass-specific branches. The imported-driver cue prefixes do not independently cover every unseen score command; that limit remains explicit in the receipt.

The subsequent Sonic floor-query return passed six more native comparisons and both actual Downloads attack/jump checks. It saves another 78 source cycles per update, measured as 80 cycles in the native samples; lag counts stay unchanged. Its change is confined to Sonic's existing code envelope and coherent cache identity.

Three GPT-6.1 Sol helpers handle source investigations; root owns the single Mesen queue. Tests use bounded aggregate receipts without videos or image sequences. Superseded generated baseline/Quick/Arthur receipts were removed only after preserving their exact contents in Git-tracked documentation. Their former build paths are not current inputs.

## Evidence

- [Shared paired-header source and native evidence](shared-pair-header-lag-1214.json)
- [Contra Force source evidence](cf-header-lag-1214.json)
- [Metal Storm source evidence](metal-warm-header-lag-1214.json)
- [Shared renderer source and delivery evidence](shared-attribute-render-lag-1214.json)
- [Full native observations and delivery checks](global-lag-progress-1214.json)
- [Latest combined source, native and Downloads evidence](shared-lag-bundle-1214.json)
- [Sonic floor-query source and native evidence](sonic-two-query-lag-1214.json)
- [Shared empty-actor music-interrupt review](shared-empty-music-m0-1214.json)
- [Faster cold boot and audio regression evidence](fast-music-boot-1214.json)
- [Anonymous tester-download byte verification](shared-nightly-current.json)

Current optimizations assume normally initialized, matching-build producers. They do not promise compatibility with corrupted immutable headers or old savestates. Source comparisons and actual native controls retain their individual scopes in the receipts.


The CF graphics overlap is repaired in6e72d37e. All four actual Downloads cold launches and airborne image hashes match the verified candidate; a native projectile also renders correctly. First CF load costs roughly three extra seconds; warm lag counts are unchanged. See [CF repair evidence](cf-chr-repair-1214.json). The lag goal remains active.
