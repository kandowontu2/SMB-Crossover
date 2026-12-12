# Music checkpoint — December 12

The delivered nightly and public tester download are both `4fa5043c`.
Parodius alternates now have original source music in every registered role.
The live tracker is 62 Completed, 3 Partial, 34 Not done and 2 Needs source review.
Sunny and Celeste remain **Not done** because these ports are not installed.

Sunny's original player now runs from MMC5 RAM in a private emulator diagnostic.
All fourteen cues match the original player's state, registers and ordered sound
commands across 938 calls. A second diagnostic loads packed scores through real
PPUDATA, decompresses them on the NES CPU and passes the same comparisons. This
does not yet test Sunny gameplay, original SFX mixing, IRQs or transitions.

The full packed Sunny payload needs 18,136 bytes before loader and host costs.
Storage placement remains the blocker. The proposed blank graphics aliases were
rejected after Hulk Hogan's actual loader read those pages. Sunny's historical
unused graphics tail is already reused. Celeste's tail requires further global
ownership checks; observing no reads in Celeste alone is insufficient.

The faster private Ninja Gaiden reader retains exact source playback and saves
about 200 interrupt cycles per update, but its gameplay lag remains unchanged.
It is held outside the nightly. Celeste's standalone music port retains the
MMC5 channels; asynchronous DPCM sample placement remains unresolved.

All source and private diagnostic results are saved separately from delivery
receipts. No private ROM, patch release, video or frame sequence was published.
