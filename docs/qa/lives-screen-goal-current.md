# Lives-screen goal

The Downloads nightly is **47AFA4E6**. Its actual Downloads launch passed cold boot and Mini Mario, Prince and Burns lives-to-stage checks. The public tester file still contains **A1464B5B**; the user will update that same file later. No release, patch or backup was created.

| Work | Status |
| --- | --- |
| Correct lives portraits, palettes and consistent names | Completed for all 101 current roster entries. Completed checks remain valid where the relevant code and assets have not changed. |
| Show a startup splash | Delivered. The splash appears on frame 5; the title appears on frame 427 in the measured NTSC cold start. |
| Remove loading and exit lag | In progress. Some constructors and the transition into gameplay still miss input frames. |

The latest delivered decoder improvements reduce Prince's confirmation-to-card time from **142 to 135 frames**. Three fresh starts retain identical portraits, names and the 139-frame card interval. The shared music reader also saves CPU time without changing scores or track selections. Final checks include 576 held BGM navigation inputs with no flicker indicators and nine lives controls. See [the delivery receipt](lives-incremental-match-delivery-1221.json).

The shared CHR publisher improvement from the preceding nightly is retained. It saves 20–80 cycles per call and passed 505 actual character-selection inputs, 576 BGM inputs and seven lives controls.

Jay and Steve's cooperative loading experiment remains private. It produces stable text, hides unfinished portraits, shows the correct final portraits and reads input during loading. However, the qualified 393-step version makes Jay reach gameplay about 283 frames later than the installed control. It must become faster before delivery. A 377-step source revision passes constructor, failure/retry and interrupt checks; its exact current-nightly emulator comparison is next.

The remaining work is concrete:

- Reduce the private Jay/Steve loader's refill and context-switch overhead without crossing the graphics deadline.
- Reduce the current Contra Force decoder's literal-copy cost inside its existing 480-byte code allocation. The cold-path profile identifies 23,296 stores and 23,296 verification reads; those checks stay intact.
- Finish safe scheduling of the initial music and actor mounts, then check the remaining roster constructors and gameplay-entry spikes.

Longer stage controls exposed idle lag that the original four-update sample missed. Jay misses 10 of 23 classified stage frames on both the installed reference and private loader; Steve misses 11. These are open issues, not successful zero-lag tests.

Per-bank compressed music staging reproduces all 22 banks in a data simulation, but its controller is not mounted or qualified. Larger FIFO refills that distort text remain rejected. Neither experiment is included in the nightly.

Detailed evidence and handoff: [lives-progress-1221.json](lives-progress-1221.json). Stop work at **20% account usage remaining**, as requested. The goal remains open.
