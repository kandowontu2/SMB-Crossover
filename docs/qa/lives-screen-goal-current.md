# Lives-screen goal

**December 26 update** — [380ABE94 is installed and verified](bgm-visible-1226.md). All 16 tested BGM groups started with a stable picture. The next priority is reducing the longer waits. The notes below describe earlier builds.


The Downloads nightly is **0B1A9F9F**. DK's roster overlap, Options movement/toggle flicker, cold-load missing sprites, Celeste palette and legacy portrait CHR inheritance are fixed. Celeste audio-driver ownership is repaired, pending hardware listening. The latest exact Downloads file passes cold boot and all 13 selectable reported legacy portraits after an expanded portrait, before/after A. See the [current menu/audio follow-up](menu-audio-followup-1225.md). **Song-start blackouts and character-constructor stalls remain.** The last remotely verified tester build is A146; the user is updating it manually. No release, patch or backup was created.

The preceding EB8C delivery passed seven actual lives-to-stage launches. Jay and Steve's music-loading missed-input frames fell from 17 to zero; their character constructors still each missed 121 pre-card input frames. Those constructors are unchanged by the menu/audio repair.

The 576-input BGM check on AEC2 covered the header/footer and settled navigation. It did **not** cover the portrait center or cold-song loading interval. New transition checks reproduce the user's avatar corruption and blackouts; the old result must not be described as an all-screen guarantee.

| Work | Status |
| --- | --- |
| Correct lives portraits, palettes and names | Completed for all 101 current roster entries. Completed checks remain valid where the relevant code and assets have not changed. |
| Keep gameplay names consistent | All 101 census entries reached gameplay; 100 passed their name checks. Karnov's one failure is separately fixed and verified on E55A, with the original failed case retained. |
| Show a startup splash | Delivered. The splash appears on frame 5; the title appears on frame 427 in the measured NTSC cold start. |
| Remove loading and exit lag | In progress. Some constructors and the transition into gameplay still miss input frames. |

Four shared cold-music improvements change only the existing 512-byte source packet. The following retained benchmarks compare **8474DE84** with **AEC2B866**; they are not fresh EB8C measurements:

| Character | Before | Current |
| --- | ---: | ---: |
| Burns | 159 frames | 147 frames |
| Mini Mario | 38 frames | 35 frames |
| Grant | 48 frames | 36 frames |
| Sypha | 45 frames | 34 frames |
| Alucard | 47 frames | 36 frames |
| Celeste Mario | 40 frames | 35 frames |
| Arthur | 38 frames | 37 frames |
| Getsu Fuma | 41 frames | 37 frames |
| Shinobi | 46 frames | 44 frames |
| Jay McCray | 160 frames | 156 frames |
| Steve Hermann | 159 frames | 156 frames |
| Mr. Gimmick | 40 frames | 35 frames |
| Sonic | 56 frames | 53 frames |
| Super Sonic | 56 frames | 53 frames |
| GB Pit | 30 frames | 27 frames |

Mario and Sunny remain at 18 frames. All seventeen retain exact portraits, names and card intervals. The latest step saves Grant, Sypha, Getsu Fuma and Super Sonic one more frame each; the other thirteen timings stay unchanged. See [the latest delivery](music-pair-copy-nightly-delivery-1221.json) and [the retained Karnov fix](karnov-header-hint-nightly-delivery-1221.json).

Karnov's SELECT hint now occupies the equipment row, leaving his canonical name intact. The before/after check compares every pixel outside the two hint rectangles directly: all match. Menu/lives pictures and timing stay identical, and both physical cache headers match the new data. No executable instruction changed in this follow-up.

Earlier deliveries reduce Prince's time to **134 frames**, down from 142 before this session's deliveries, and save 453 CPU cycles in the shared clear. The preceding CF decoder improvements remain included; all four forms passed 159-frame starts on 8474. Parent 3616 checks include twelve lives controls and 505 character-selection inputs with no flicker indicators. These inherited checks retain their original build IDs.

The shared CHR publisher improvement from the preceding nightly is retained. It saves 20–80 cycles per call and passed 505 actual character-selection inputs, 576 BGM inputs and seven lives controls.

Jay and Steve's cooperative loading experiment remains private. Two native comparisons against the 47AF control passed: 377 loading frames, stable text, correct ready portraits and no missed input during loading/card display. Both characters reached gameplay 262 frames later than that control. That added wait is unacceptable for delivery. These are historical private results, not fresh AEC2 tests. The generic early-photo observer initially captured the intentionally hidden unfinished portrait; the ready-state observer confirms the correct final pictures.

The delivered shared clear also passes all 173 real indexed-store dummy reads in three native controls. Prince's final source seal covers 24 fault/retry cases and 17,083 interrupt cuts. The delivered CF Elias improvement passes 14,210 exact caller comparisons and 10,993 interrupt cuts, saving another 26,340 CPU cycles without changing artwork, decoded data or readbacks.

The latest batching seal adds 112,064 literal cases and 589,824 raw-reader/tail-callback cases, 32 exact cold/warm comparisons, 12 refusal/retry cases and four real Start contexts. Private C/V/counter changes have first-use proofs; full public flags remain exact. Warm behavior, score data and every full bootstrap/readback stay unchanged. Earlier source seals retain their actual build scope.

Private C16/DMA scheduling is excluded. C16 saves 193,024 CPU cycles per actor but the quota 95/96 controls show no wall-time gain. An 8-byte guard compaction is now source-qualified as space funding: 527,360 finite cases, five complete normal NMIs, 282 complete callbacks and 14,018 source interrupt cuts passed. It costs up to 7 cycles and is not itself a lag improvement. Both observed test-wrapper versions remain bound to their actual runs. No DMA/tail change or native timing qualification is included. See [the private research handoff](jay-c16-dma-status-1221.json) and [space-funding source proof](jay-c116-shared-pointer-source-1221.json).

The [four-character attribution](stage-exclusive-native-1221.json) separates Main, NMI and IRQ costs on 8474. The previously suspected renderer iterator already takes its empty exit. The shared task 2 clear costs 2,559 cycles but its proposed rewrite needs 3–4 ungranted bytes. Octopus also has large music-NMI spikes; this remains open. These profiles are retained at their actual build ID.

The [full-roster cost report](roster-lives-costs-1221.md) lists all 101 constructor and gameplay-entry observations. Its timings remain labeled with the measured 4e79 build. The separate E55A Karnov fix does not replace the original failed observation or relabel old performance results.

The [paired-copy decoder](music-pair-copy-qualification-1221.json) is now delivered. Its source seal binds 122,880 factored copy-boundary cases, 32 cold/warm cases, ten selector/stack traces, 12 refusal/retry cases and four real Starts. It saves 1,546–5,145 CPU cycles per affected cold load inside the existing allocation. The source model retains its actual EB/3DA9 identities; native and delivery checks separately bind E55/AEC2.

The remaining work is concrete:

- Reduce the private Jay/Steve loader's refill and context-switch overhead without crossing the graphics deadline.
- Reduce the shared cold-music loading pause inside its existing code allocations. Completed decoder optimizations retain all independent readbacks.
- Finish safe scheduling of the initial music and actor mounts, then check the remaining roster constructors and gameplay-entry spikes.

Longer stage controls exposed idle lag that the original four-update sample missed. Jay misses 10 of 23 classified stage frames on both the installed reference and private loader; Steve misses 11. These are open issues, not successful zero-lag tests.

Per-bank compressed music staging reproduces all 22 banks in a data simulation, but its controller is not mounted or qualified. Larger FIFO refills that distort text remain rejected. Neither experiment is included in the nightly.

Detailed evidence and handoff: [lives-progress-1221.json](lives-progress-1221.json). Stop new work at **22% account usage remaining**, reserving room to save and push before the user's **20% floor**. The goal remains open.
