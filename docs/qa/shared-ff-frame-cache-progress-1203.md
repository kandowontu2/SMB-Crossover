# FF frame-cache work in progress, December 3

The installed Downloads nightly is still `ddfd9faa`. No frame-cache ROM has
been installed or emitted. The in-memory candidate is `d619a05c`.

The first fresh strict source comparison passed two independent cold/menu/Start
sequences and 28 mixed updates each for FF Fighter and Mario. Fighter saved
1,952 CPU cycles per update; Mario added eight. All ordered hardware writes,
controller reads, OAM DMA, PPU traffic, private WRAM, live stack, registers and
application RAM matched, except the explicitly proposed cache field at $07EE.
The unchanged game never read or wrote that byte in these tests. This is source
timing, not a Mesen lag-frame measurement or an all-roster result.

`shared-ff-frame-cache-main-first-source-1203.json` records these 56 updates,
SHA-256 `3cf151f589ef513eb345ef298c7a8db69f256c026fac19198361f25f9556947d`.
The next source batch covers the other three FF classes, Mini Mario, Rogue Dawn
and Samus. Root retains the sole Mesen queue; helpers perform source work only.

## Implementation and qualification

The candidate uses twelve existing cold FF gate envelopes to fund 216 bytes of
code. It keeps the raw `FwCheck` entry at $AA2D as a full 16-byte comparison.
The live gameplay predicates and original C-bank mapping/restoration remain.
The pre-menu UI heartbeat clears reuse, both GameCore branches initialize it,
Main end clears it before publishing readiness, and each actual FF header zero
write and failed raw check revokes it. No extra character dispatch table is
needed, and no actors or simulation updates are skipped.

The initial research proposed distinct internal aliases while keeping every
exported typed entry full. That plan cannot use the existing arithmetic service
directory without additional routing space. The current candidate instead
allows exported **typed services** to reuse a successful check inside an
initialized eligible Main. Outside that scope they still perform full checks.
This is an explicit contract change: an unsignalled injected header mutation
after a positive same-Main check can distinguish the versions. The raw query
remains full and its failure revokes reuse. Actual source writers must therefore
be qualified before delivery; this is not arbitrary corruption equivalence.

Completed prerequisite fixtures include 20,000 revised checker pairs, 1,024
GameCore bridge pairs, 132,352 Main-end/NMI predicate pairs, and the physical
fragmented-layout comparison. They are separate from whole-game qualification.
The two original MM3 copies, Zelda audio reads and declared valid sprite-table
publications now exclude $07EE under their documented initialized-pointer and
valid-index contracts. The combined RAM audit is still explicitly **not passed**
while imported Metroid/Contra/Castlevania stream-pointer domains are checked.

Remaining gates: finish the all-owner RAM exclusion, narrow gate funding/reader
and interrupt proofs to the actual twelve funders, qualify the complete active
frame/header lifetime and future stack readers, broaden strict Main tests, then
measure the candidate in Mesen. Only after those pass should Downloads be
replaced and tested in its actual launch context. Releases stay empty.
