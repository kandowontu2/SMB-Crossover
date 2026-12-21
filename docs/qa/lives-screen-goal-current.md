# Lives-screen goal

The Downloads nightly is **47AFA4E6**. Its actual Downloads launch passed cold boot and Mini Mario, Prince and Burns lives-to-stage checks. The public tester file still contains **A1464B5B**; the user will update that same file later. No release, patch or backup was created.

| Work | Status |
| --- | --- |
| Correct lives portraits, palettes and consistent names | Completed for all 101 current roster entries. Completed checks remain valid where the relevant code and assets have not changed. |
| Show a startup splash | Delivered. The splash appears on frame 5; the title appears on frame 427 in the measured NTSC cold start. |
| Remove loading and exit lag | In progress. Some constructors and the transition into gameplay still miss input frames. |

The latest delivered decoder improvements reduce Prince's confirmation-to-card time from **142 to 135 frames**. Three fresh starts retain identical portraits, names and the 139-frame card interval. The shared music reader also saves CPU time without changing scores or track selections. Final checks include 576 held BGM navigation inputs with no flicker indicators and nine lives controls. See [the delivery receipt](lives-incremental-match-delivery-1221.json).

The shared CHR publisher improvement from the preceding nightly is retained. It saves 20–80 cycles per call and passed 505 actual character-selection inputs, 576 BGM inputs and seven lives controls.

Jay and Steve's cooperative loading experiment remains private. The newer version passes two actual current-nightly comparisons: 377 loading frames, stable text, correct ready portraits and no missed input during loading/card display. It still makes both characters reach gameplay 262 frames later than the installed control. That added wait is unacceptable for delivery. The generic early-photo observer initially captured the intentionally hidden unfinished portrait; the ready-state observer confirms the correct final pictures.

A further private bundle passes twelve fresh character-entry controls, three Prince starts at 134 frames, 505 character-selection inputs and 576 BGM navigation inputs with no flicker indicators. All four Contra Force characters reach their cards in 160 rather than 161 frames. The shared clear saves 453 CPU cycles and passes all 173 real indexed-store dummy reads in three native controls. Prince's remaining source gates and the final Downloads verification must finish before this bundle replaces the nightly.

The remaining work is concrete:

- Reduce the private Jay/Steve loader's refill and context-switch overhead without crossing the graphics deadline.
- Reduce the current Contra Force decoder's literal-copy cost inside its existing 480-byte code allocation. The cold-path profile identifies 23,296 stores and 23,296 verification reads; those checks stay intact.
- Finish safe scheduling of the initial music and actor mounts, then check the remaining roster constructors and gameplay-entry spikes.

Longer stage controls exposed idle lag that the original four-update sample missed. Jay misses 10 of 23 classified stage frames on both the installed reference and private loader; Steve misses 11. These are open issues, not successful zero-lag tests.

Per-bank compressed music staging reproduces all 22 banks in a data simulation, but its controller is not mounted or qualified. Larger FIFO refills that distort text remain rejected. Neither experiment is included in the nightly.

Detailed evidence and handoff: [lives-progress-1221.json](lives-progress-1221.json). Stop work at **20% account usage remaining**, as requested. The goal remains open.
