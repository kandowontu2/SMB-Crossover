# Lag reductions delivered December 4

The installed MMC5 nightly is `c6dd7b4d`, based on `b060ef3c`. Downloads was
replaced directly. All eight actual-path opening checks have exactly the same
controller and result hashes as their private checks.

| Character | Source CPU reduction per empty update | Skipped-NMI counter, before → after | Physical frames for 64 updates |
| --- | ---: | ---: | ---: |
| Rogue Dawn | 1,039 cycles | 14 → 11 | 65 → 65 |
| FF Fighter | 1,455 cycles | 64 → 64 | 96 → 96 |
| FF White Mage / Black Mage / Thief | 1,455 cycles each | candidate: 64 | candidate: 96 |
| Samus / Mini Mario / Mario controls | unchanged | candidate: 0 | candidate: 64 |

These counters were observed in Mesen through actual controller-read and Main
callbacks. The skipped-NMI value is the game's `$013A` counter, not an asserted
reading of Mesen's UI counter. Rogue's inclusive opening also has fewer video
frames without a literal controller read: 15 → 11. Boundary frames can be
partial. No universal 60 FPS or full-stage result follows from this sample.

The FF classes still need larger reductions: their CPU saving did not improve
the sampled lag count. Hogan and Sonic also remain expensive in the parent
profile. The overall lag goal remains unfinished.

The FF change runs the original weapon update, then skips 24 contact probes
only when all six enemy flags are zero. It retains spawning, weapon movement,
occupied collision order, damage and the public target entry. Natural occupied
source frames save 59 cycles through shorter equivalent rejection branches.

Rogue's change traverses the same coin cells with less repeated row/column
arithmetic and avoids querying identical cells twice. Original coin handling
and the following pipe routine remain at their published addresses. The
borrowed scratch field and retired stack cells have explicit source and
interrupt checks.

The individual proofs cover 976 FF Main pairs, 8,448 FF target cases, 1,114 FF
callbacks and 267 interrupt vectors; Rogue has 29 Main pairs, 809 callbacks and
236 changed-head vectors plus eight smoke checks. The joint checker compares
104 Main updates with scheduled normal NMI after eight independent cold
constructions. It does not separately compare cold endpoints or joint NMI
register endpoints; the individual ABI/interrupt proofs remain required.

Evidence:

- `ff-empty-contact-source-1204.json` — `63f0b57a`
- `rogue-coin-walk-source-1204.json` — `f4eb4cda`
- `shared-lag-pair-models-1204.json` — `9338991f`
- `shared-lag-pair-source-1204.json` — `df69d81e`, 1,757 verified bindings
- `shared-lag-pair-private-native-1204.json` — `efab82d2`
- `shared-lag-pair-delivery-1204.json` — `5df63faa`

The existing character graphics and Parodius music remain. This update changes
four disjoint code/cookie spans and allocates no RAM. No releases, patch uploads,
backup ROMs or captures were created. Build storage returned to 2.93 GB and
19,997 files, with only the ROM and controller in the shared emulator queue.

Music capacity work also found a conditional MMC5 layout for the intact
14,714-byte Chip/Dale component and all 66 recoded legacy streams. It uses a
five-byte decoder proposal and 1,244 bytes of source-excluded Chip headroom,
leaving 521 fragmented bytes. This is a capacity proof; the decoder, host
adapter and native music tests are still pending. See
`chip-music-shared-space-1204.json` (`82cfd3ab`).
