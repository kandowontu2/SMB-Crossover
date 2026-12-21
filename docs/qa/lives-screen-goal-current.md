# Lives-screen goal

The Downloads nightly is **8474DE84**. Cold boot and all four Contra Force launches pass from the actual Downloads path. Parent **3616AA3F** passed nine Downloads launches; its unchanged-domain checks retain that original build ID. The public tester file still contains **A1464B5B**; the user will update that same file later. No release, patch or backup was created.

| Work | Status |
| --- | --- |
| Correct lives portraits, palettes and consistent names | Completed for all 101 current roster entries. Completed checks remain valid where the relevant code and assets have not changed. |
| Show a startup splash | Delivered. The splash appears on frame 5; the title appears on frame 427 in the measured NTSC cold start. |
| Remove loading and exit lag | In progress. Some constructors and the transition into gameplay still miss input frames. |

Delivered improvements reduce Prince's confirmation-to-card time to **134 frames**, down from 142 before this session's deliveries. Three fresh starts retain identical portraits, names and the 139-frame card interval. All four Contra Force cards now take **159 frames**, down from 161. The shared clear saves 453 CPU cycles. Parent3616 checks include twelve lives controls, 505 character-selection inputs and 576 BGM inputs with no flicker indicators; the newest change touches only the temporary CF decoder prefix. See [the latest delivery receipt](cf-elias-nightly-delivery-1221.json).

The shared CHR publisher improvement from the preceding nightly is retained. It saves 20–80 cycles per call and passed 505 actual character-selection inputs, 576 BGM inputs and seven lives controls.

Jay and Steve's cooperative loading experiment remains private. The newer version passes two actual current-nightly comparisons: 377 loading frames, stable text, correct ready portraits and no missed input during loading/card display. It still makes both characters reach gameplay 262 frames later than the installed control. That added wait is unacceptable for delivery. The generic early-photo observer initially captured the intentionally hidden unfinished portrait; the ready-state observer confirms the correct final pictures.

The delivered shared clear also passes all 173 real indexed-store dummy reads in three native controls. Prince's final source seal covers 24 fault/retry cases and 17,083 interrupt cuts. The delivered CF Elias improvement passes 14,210 exact caller comparisons and 10,993 interrupt cuts, saving another 26,340 CPU cycles without changing artwork, decoded data or readbacks.

The remaining work is concrete:

- Reduce the private Jay/Steve loader's refill and context-switch overhead without crossing the graphics deadline.
- Reduce the shared cold-music loading pause inside its existing code allocations. Completed decoder optimizations retain all independent readbacks.
- Finish safe scheduling of the initial music and actor mounts, then check the remaining roster constructors and gameplay-entry spikes.

Longer stage controls exposed idle lag that the original four-update sample missed. Jay misses 10 of 23 classified stage frames on both the installed reference and private loader; Steve misses 11. These are open issues, not successful zero-lag tests.

Per-bank compressed music staging reproduces all 22 banks in a data simulation, but its controller is not mounted or qualified. Larger FIFO refills that distort text remain rejected. Neither experiment is included in the nightly.

Detailed evidence and handoff: [lives-progress-1221.json](lives-progress-1221.json). Stop new work at **22% account usage remaining**, reserving room to save and push before the user's **20% floor**. The goal remains open.
