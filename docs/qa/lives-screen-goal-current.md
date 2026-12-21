# Lives-screen goal

The Downloads nightly is **4E79253B**. Cold boot and seven launches pass from the actual Downloads path. Seventeen fresh candidate starts match the preceding nightly's portraits, names and lives-screen duration. All 576 stopped/playing BGM navigation inputs pass with zero flicker indicators. The public tester file still contains **A1464B5B**; the user will update that same file later. No release, patch or backup was created.

| Work | Status |
| --- | --- |
| Correct lives portraits, palettes and names | Completed for all 101 current roster entries. Completed checks remain valid where the relevant code and assets have not changed. |
| Keep gameplay names consistent | Census found Karnov's control hint overwriting part of his name. A separate data fix is prepared; native verification and delivery remain pending. |
| Show a startup splash | Delivered. The splash appears on frame 5; the title appears on frame 427 in the measured NTSC cold start. |
| Remove loading and exit lag | In progress. Some constructors and the transition into gameplay still miss input frames. |

The two latest shared cold-music improvements change only the existing 512-byte source packet. These are measured confirmation-to-card times on **8474DE84** and current **4E79253B**:

| Character | Before | Current |
| --- | ---: | ---: |
| Burns | 159 frames | 149 frames |
| Mini Mario | 38 frames | 35 frames |
| Grant | 48 frames | 38 frames |
| Sypha | 45 frames | 37 frames |
| Alucard | 47 frames | 37 frames |
| Celeste Mario | 40 frames | 37 frames |
| Arthur | 38 frames | 37 frames |
| Getsu Fuma | 41 frames | 39 frames |
| Shinobi | 46 frames | 44 frames |
| Jay McCray | 160 frames | 157 frames |
| Steve Hermann | 159 frames | 157 frames |
| Mr. Gimmick | 40 frames | 36 frames |
| Sonic / Super Sonic | 56 frames | 54 frames |
| GB Pit | 30 frames | 28 frames |

Mario and Sunny remain at 18 frames. All seventeen retain exact portraits, names and card intervals. See [the latest delivery receipt](music-literal-inline-nightly-delivery-1221.json).

Earlier deliveries reduce Prince's time to **134 frames**, down from 142 before this session's deliveries, and save 453 CPU cycles in the shared clear. The preceding CF decoder improvements remain included; all four forms passed 159-frame starts on8474. Parent3616 checks include twelve lives controls and 505 character-selection inputs with no flicker indicators. These inherited checks retain their original build IDs.

The shared CHR publisher improvement from the preceding nightly is retained. It saves 20–80 cycles per call and passed 505 actual character-selection inputs, 576 BGM inputs and seven lives controls.

Jay and Steve's cooperative loading experiment remains private. The newer version passes two actual current-nightly comparisons: 377 loading frames, stable text, correct ready portraits and no missed input during loading/card display. It still makes both characters reach gameplay 262 frames later than the installed control. That added wait is unacceptable for delivery. The generic early-photo observer initially captured the intentionally hidden unfinished portrait; the ready-state observer confirms the correct final pictures.

The delivered shared clear also passes all 173 real indexed-store dummy reads in three native controls. Prince's final source seal covers 24 fault/retry cases and 17,083 interrupt cuts. The delivered CF Elias improvement passes 14,210 exact caller comparisons and 10,993 interrupt cuts, saving another 26,340 CPU cycles without changing artwork, decoded data or readbacks.

The shared-fetch source seal covers 589,824 reader cases and 18,432 token joins. The latest literal-inline seal adds 102,848 finite cases, 32 cold/warm comparisons, 12 existing header-refusal/retry cases and four new actual Start contexts. Warm behavior, score data and every full bootstrap/readback remain unchanged. Private C16 scheduling and DMA ideas are excluded. C16 saves 193,024 CPU cycles per actor in source tests, but the quota95/96 controls show no wall-time gain. The DMA return route does not fit its proved code reservation. See [the private research handoff](jay-c16-dma-status-1221.json).

The [four-character attribution](stage-exclusive-native-1221.json) separates Main, NMI and IRQ costs on8474. The previously suspected renderer iterator already takes its empty exit. The shared task2 clear costs 2,559 cycles but its proposed rewrite needs 3–4 ungranted bytes. Octopus also has large music-NMI spikes; this remains open. These profiles are retained at their actual build ID.

The remaining work is concrete:

- Reduce the private Jay/Steve loader's refill and context-switch overhead without crossing the graphics deadline.
- Reduce the shared cold-music loading pause inside its existing code allocations. Completed decoder optimizations retain all independent readbacks.
- Finish safe scheduling of the initial music and actor mounts, then check the remaining roster constructors and gameplay-entry spikes.

Longer stage controls exposed idle lag that the original four-update sample missed. Jay misses 10 of 23 classified stage frames on both the installed reference and private loader; Steve misses 11. These are open issues, not successful zero-lag tests.

Per-bank compressed music staging reproduces all 22 banks in a data simulation, but its controller is not mounted or qualified. Larger FIFO refills that distort text remain rejected. Neither experiment is included in the nightly.

Detailed evidence and handoff: [lives-progress-1221.json](lives-progress-1221.json). Stop new work at **22% account usage remaining**, reserving room to save and push before the user's **20% floor**. The goal remains open.
