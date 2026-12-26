# Lives loading follow-up

The installed nightly remains **AEC2B866**, with the delivered portraits, names,
splash and decoder improvements. This follow-up has not replaced Downloads.

The new banked-output prototype fits the existing allocations and passes all
32 cold/warm comparisons. It keeps low RAM available for native interrupts,
preserves eight borrowed zero-page bytes and restores the caller's mappings.
Final public state, music outputs and the declared PPU source reads match.
Cold calls cost up to 692 additional CPU cycles; this prepares interruptible
loading rather than providing a speed gain on its own.

The interrupt-enabled candidate now fits the existing 206-byte Jay/Steve ROM
allocation, using 124 bytes. Its current reader audit and all 32 blocking-loader
comparisons pass. These checks establish that the other loader paths retain
their public behavior; they do not establish that interrupts are safe yet.

Corrected serial Start comparisons now pass for both actors. Jay completed 19
modeled normal interrupts with 9,515 exact source reads; Steve completed 18 with
8,720. Public Load-return state, outputs, mappings and input/clocks match the
blocking controls. The actual input ports were read, partly loaded score banks
were untouched by NMI, and source reads occurred with rendering off. The earlier
diagnostic and its snapshot limitation remain separately recorded.

Complete following-Main continuations and emulator timing, display and audio
checks must follow before this can replace the nightly. Instruction-boundary
timing and fixed DMA cost do not establish hardware timing. A separate faster
paired-copy layout fits the same allocations and awaits execution checks.

Four private Mesen runs confirm that music loading's input-free full frames fall
from 17 to zero for Jay and from 17 to one for Steve. Both menu and lives images
match AEC2 exactly, and no source reads occur while rendering is enabled. This
prototype adds two elapsed frames to loading, so it remains private while the
faster version and remaining frame gap are investigated.

The faster paired-copy candidate now passes its source checks and four Mesen
comparisons. Both actors have zero input-free full frames in the observed music
window, with exact images and no rendered source reads. Jay still adds two
elapsed frames; Steve adds one. These are loading-window results, not a claim
that all character loading or gameplay is lag-free. Timing variants and the
final wait remain under investigation.

Four more Start timings (1, 2, 7 and 15 extra idle frames) passed sixteen Mesen
runs with exact paired images and zero music-window input-free full frames.
This services real native interrupts and input while the music loader runs;
it does not yet make the main loader cooperative or remove the other character
constructor delays.

The final-wait trace attributes 29,665 source CPU cycles to polling after a
discarded vblank. A separate design fits all 206 existing helper bytes and
enables NMI before graphics publication. It awaits new publisher/interruption
and public-state qualification; it is not installed.

Fresh source profiles also identify shared audio initialization and first-tick
costs at the lives-to-stage boundary. FF Fighter and Hulk Hogan have separate
sustained drawing costs. These are measured source instruction costs, not new
native lag measurements or optimization savings.

The earlier Task11 music-lead experiment has a faulty return-flag assumption.
Its branch falls through into Task12 on the actual returns, removing the Main
that was supposed to provide another NMI slot. A corrected schedule is being
designed; no changed audio timing is qualified yet.

The corrected Task11 trial first stopped on a changed Y register. The original
Mario path proves that value is only transported, then overwritten before use.
That is a narrow proof; other paths and the changed schedule remain under
review. The fixture's four-bank coverage is recorded accurately.

Other experiments remain separate:

- The staged compressed-bank controller produces exact outputs but is too slow.
- The raw page-wait component passes its focused tests but needs at least 82
  additional code bytes and does not establish a shorter wait.
- The typed graphics-loader carry return fits, but forced nested interrupts
  change bank mappings. It remains held and changes no DMA or controller code.
- The proposed Rogue audio-page reuse passes logical reader tests. Native and
  alternate mapping ownership is still unproven, so no space has been granted.

The goal remains incomplete. Evidence and source hashes are in
[lives-followup-1225.json](lives-followup-1225.json). The usage rule remains:
stop new work at 22% remaining and stop before the user's 20% floor.
