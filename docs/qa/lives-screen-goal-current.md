# Lives-screen goal

The installed Downloads build is `4FE12D5A`, with the qualified shared CHR publisher improvement. The shared tester file still contains `A1464B5B`: its upload returned an edit-permission error, and browser access is unavailable. The user will update that file later. Private loading research has not replaced either file.

| Work | Status |
| --- | --- |
| Lives sprites, palettes and consistent names | Completed and checked for all 101 current roster entries. |
| Visible startup splash | Delivered. Appears on frame 5; title appears on frame 427 in the measured NTSC cold start. |
| Remove all loading and exit lag | In progress. Installed roster totals are 1,704 missed-input frames before cards and 40 across the measured first four gameplay updates. These are sums across the roster. |

The private buffered Jay loader now shows stable lives-screen text while it works, then displays the correct portrait. A settled image matches the finished card at every pixel outside the hidden portrait. Across 749 observed loading frames, the text has one unchanged pixel hash. Loading and card display miss no input frames in this test. This is a real Mesen controller test; it is not delivered.

That stable version still spends 835 frames loading, with 27 missed input frames before the card begins. A larger buffer refill reduces the wait, but crosses the graphics deadline and distorts the text. It is rejected. The current work is to improve refill scheduling and restoration so the faster version remains visually stable.

The newer CHR restore fixes that distortion in the private 64-byte refill test: 589 loading frames, 503 unchanged text samples, no missed input frames during loading/display, and the exact final portrait. This saves 246 frames against the stable smaller-refill control. The revised Mode1-only NMI hook also passes all 16 Mini Mario menu timing cases with no flicker indicators. Neither change is installed yet; source-domain and lifecycle checks continue.

Resetting the output budget at every real yield reduces the private loading control further to 393 frames for both characters, retaining stable text and correct portraits. The later marker4 repair prevents a failed partial mount from starting unverified code: four genuine constructors, six mount failures with clean retries, sixteen output-fault retries, and reached interrupt/public failure controls pass. These source results have their own exact hashes; they do not relabel earlier emulator runs as tests of the repaired ROM.

The menu timing repair passes all 505 actual inputs on both the combined private build and the separate publisher-only update, with zero header changes, blank frames, visible CHR writes or late rendering transitions. The earlier six-change trial remains rejected. The publisher-only update is delivered locally: 576 held BGM inputs and seven lives controls also pass. Actual Downloads boot, Mini Mario, Prince and Burns launches match the tested candidate. The shared publisher preserves all mapper writes and saves 20–80 CPU cycles per call.

Fresh tests of the repaired combined build confirm the exact Jay and Steve portraits, stable text, hidden unfinished portraits, and zero missed input frames throughout cooperative loading and card display. The throughput tradeoff is still unacceptable for delivery: Jay reaches gameplay about 283 frames (4.7 seconds) later than the installed control. Responsiveness during that longer wait does not establish faster loading. The cooperative version stays private while scheduling and decoder costs are improved.

The proposed music wait safely runs the real normal NMI at bounded decoder boundaries and follows the existing silent menu audio path. Its admission and 128 source cut checks pass, but the verified mount still needs space reclaimed inside its existing code allocation. There is no installed music-wait implementation yet.

A longer stage check exposed ongoing idle lag: both installed A146 and the private loader miss 10 input frames in the same 23 classified stage frames. Earlier four-update checks did not reveal this. The installed roster totals above retain their original measurement scope; they do not establish lag-free gameplay.

The pre-card timing profile identifies two pauses: music setup costs 704,879 CPU cycles including interrupts, and the initial actor-loader mount costs 136,522. These are being handled separately from buffer scheduling. The combined source-machine constructor now also runs through the actual NMI refill path without a synthetic producer callback, preserving both complete decoded output passes.

Next: shorten the stable loading path, address the music/mount pauses and remaining constructors, then repeat the affected roster and exit checks. Per-bank compressed music staging with bounded prefetch reproduces all 22 original banks in a data simulation; its actual controller and visible NMI behavior remain unqualified. The goal remains open. Update the same tester file once Drive edit access is restored.

Latest detailed handoff: [lives-progress-1221.json](lives-progress-1221.json). User requested stopping at 20% account usage remaining; the account meter is being monitored.
