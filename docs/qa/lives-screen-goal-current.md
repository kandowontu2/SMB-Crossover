# Lives-screen goal

The installed Downloads and shared tester build remains `A1464B5B`. Private research has not replaced it.

| Work | Status |
| --- | --- |
| Lives sprites, palettes and consistent names | Completed and checked for all 101 current roster entries. |
| Visible startup splash | Delivered. Appears on frame 5; title appears on frame 427 in the measured NTSC cold start. |
| Remove all loading and exit lag | In progress. Installed roster totals are 1,704 missed-input frames before cards and 40 across the measured first four gameplay updates. These are sums across the roster. |

The private Jay and Steve test displays the correct cards and misses no input frames during loading, display or measured exit. It still has 27/26 missed frames before loading and 304 blank loading frames. It is not ready for delivery.

A later compacted-loader control retains the exact Jay card but adds five missed-input frames during loading. That regression must be addressed before delivery. The initial 35-byte NMI bridge prototype was rejected after an A/C bank-shadow mix-up; its replacement uses the actual A shadow and protects title-data mapping.

The buffer passes six complete source-stream comparisons and rejects invalid source pages. Existing code can be compacted to fund its NMI bridge. The combined loader still needs executable-space, lifecycle, PPU, timing and Mesen checks before it can keep a valid image visible while loading.

Next: finish and verify the combined loader, address the remaining long constructors and stage-entry spikes, then repeat the roster checks. The goal remains open.
