# Lag reductions delivered December 4

The installed MMC5 nightly is `6fd1e925`, based on `c6dd7b4d`. It retains the
earlier FF/Rogue reductions and adds Sonic's stateless terrain-query change.
Downloads was replaced directly. Five actual-path opening checks have exactly
the same controller and result hashes as their private checks. The earlier
eight-character FF/Rogue delivery remains separately verified.

| Character | Source CPU reduction per empty update | Skipped-NMI counter, before → after | Physical frames for 64 updates |
| --- | ---: | ---: | ---: |
| Rogue Dawn | 1,039 cycles | 14 → 11 | 65 → 65 |
| FF Fighter | 1,455 cycles | 64 → 64 | 96 → 96 |
| FF White Mage / Black Mage / Thief | 1,455 cycles each | candidate: 64 | candidate: 96 |
| Sonic / Super Sonic | 346 cycles per steady update | 64 → 64 | 96 → 96 |
| Samus / Mini Mario / Mario controls | unchanged | candidate: 0 | candidate: 64 |

These counters were observed in Mesen through actual controller-read and Main
callbacks. The skipped-NMI value is the game's `$013A` counter, not an asserted
reading of Mesen's UI counter. Rogue's inclusive opening also has fewer video
frames without a literal controller read: 15 → 11. Boundary frames can be
partial. No universal 60 FPS or full-stage result follows from this sample.

The FF classes and Sonic still need larger reductions: these CPU savings did
not improve their sampled lag counts. Hogan also remains expensive in the
unchanged profile. The overall lag goal remains unfinished.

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
backup ROMs or captures were created. The prior C6 delivery returned build
storage to 2.93 GB and 19,997 files. New work uses one small aggregate per task
and the same shared emulator queue.

Music capacity work found an MMC5 layout for the intact 14,714-byte Chip/Dale
component and all 66 recoded legacy streams. A source-only decoder/repack
prototype now exists; Chip's host adapter and native music qualification are
still pending. The original capacity proof leaves 521 fragmented bytes. See
`chip-music-shared-space-1204.json` (`82cfd3ab`). No mapper change is planned.

The isolated codec/data component is now sealed in
`music-long-match-component-source-1204.json` (`92f41623`). All 66 streams
produce exactly 1,046,729 decoded bytes in the actual 6502 Byte interface;
67,620 primitive and 3,728 macro-byte ABI pairs also pass. A separate sealed
check now covers 20,133 full native audio updates across nine families,
including registered cue transitions and natural Rygar/Ryu intro-to-loop
handoffs. All 66 record roots were reached. This preserves the actual caller,
audio writes and explicitly validated compressed-cursor state; it does not
establish complete-song NMI peaks. See `music-long-match-tick-source-1204.json`
(`4f8e833f`, 95 verified source bindings).

The exact source-only bridge onto the current Sonic nightly is `6fd6e514`.
Four families pass 128 complete normal/lag-mode NMI comparisons, 128 scheduled
Main comparisons and 48 preliminary scanline IRQ vectors. These are explicit
normal/lag API entry modes; no recursive NMI claim follows. The partial receipt
`music-current-nmi-prefix-1204.json` (`a82addac`) remains unqualified pending
broader interrupt/lifetime and native checks. No new ROM has been installed.

The decoder saves 1,359,462 cycles across complete streams, but four short records
regress and the worst decoder-only semantic frame adds 216 cycles. This
source-only component is not in the nightly and does not mount Chip's driver.

Further current-candidate checks now include 258 complete normal/lag NMI pairs,
256 scheduled Main pairs and 836 IRQ comparisons. The fixed IRQ has a separate
source reader/writer exclusion proof; the exact nine observed retired stack
cells have fresh frame, mirror, array and initialized-pointer checks. These
remain scoped to valid, nonwrapped frames and do not prove recursive audio NMI.

Mesen also completed paired parent/candidate openings for 18 identities. Every
ordered APU write matches across 1,464 paired world-frame windows, including
Mini Mario and all four FF variants. Sampled lag counts are unchanged. Receipts
are `music-current-native-bass-1204.json`,
`music-current-native-families-1204.json` and
`music-current-native-controls-1204.json`. An earlier diagnostic with an
incorrect audio hook failed to collect audio and is retained separately;
it contributes no acceptance evidence. Downloads is still the verified `6fd1`.

The shared profiler found roughly 700 cycles in empty world-sprite traversal.
A helper has fitted a proposed guard and shared iterator into the existing
native code envelopes. It must retain player/firebar handling, occupied actors,
OAM cleanup and scratch outputs. This prototype is not qualified or installed.

## Subsequent checks

The FF unused-sprite cleanup shortcut is **not admitted or installed**. Its
classifier passes 507,904 finite comparisons, but its palette-history witness
does not cover a real header-failure fallback followed by a public reload.
That source route can draw new world markers without the FF cleanup while
retaining the old palette tuple. The receipt records a source admission gap;
it does not claim an executed registered counterexample. Longer controller
observations did not reach the world-marker writer and are explicitly not
proof of that producer. See `ff-tag-clean-negative-1204.json` (`1d3836de`).

Sonic's stateless terrain-query update is delivered. Its full
public query remains, and every fast rejection retries that query. The fast
path clears two outputs before a successful read overwrites the other sixteen.
All eighteen results remain exact on success and failure. There is no new RAM
or persistent cache. The worst detached fast failure costs 328 extra cycles;
this is retained in the finite proof, rather than described as an all-input
speedup.

Both Sonic variants pass 834 actual Sweep interrupt vectors and a fresh
retired-stack first-read check. Actual first-idle-Main cuts cover the Sweep
caller; Shape has finite leaf and source caller checks, not a separately
claimed genuine interrupt trace here. Native baseline and private candidate
checks pass for Sonic, Super Sonic, Mario, Samus and Mini Mario. Sonic and
Super Sonic each save exactly 346 native CPU cycles per sampled update, but
remain at 64 skipped NMIs over 96 physical frames for 64 updates. The three
controls' receipts differ only in the ROM hash. The final source receipt
verifies 1,707 bindings and includes 18,352 leaf pairs and 160 Main pairs.
All five actual Downloads replay results and controller hashes match the
private candidate. Evidence: `sonic-point-source-1204.json` (`b0a30f52`),
`sonic-point-delivery-1204.json` (`ad449409`),
`sonic-point-vectors-source-1204.json` (`55c866c6`),
`sonic-point-parent-native-1204.json` (`aa40a86f`), and
`sonic-point-private-native-1204.json` (`018c0139`).
