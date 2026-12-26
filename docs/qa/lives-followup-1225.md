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

The next check runs Jay's genuine Start sequence with periodic native interrupts.
It must preserve the compressed-input reads, live decoder state, mappings and
screen mask without repairing state in the observer. Emulator timing, display
and audio checks must follow before this can replace the nightly.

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
