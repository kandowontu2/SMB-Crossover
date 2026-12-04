# FF frame-cache work in progress, December 3

The installed Downloads nightly is still `ddfd9faa`. No frame-cache ROM has
been installed or emitted. The corrected in-memory candidate is `4163414f`.

The corrected candidate passed eight independent paired cold/menu/Start
sequences and 224 mixed updates. All four FF classes saved 1,956 CPU cycles per
update. Mario and Mini Mario added four cycles, Samus one, and Rogue Dawn two.
All ordered hardware writes,
controller reads, OAM DMA, PPU traffic, private WRAM, live stack, registers and
application RAM matched, except the explicitly proposed cache field at $07EE.
The unchanged game never read or wrote that byte in these tests. This is source
timing, not a Mesen lag-frame measurement, full-stage or all-roster result.

The current receipts are `shared-ff-frame-cache-corrected-main-source-1203.json`
(84 updates, SHA-256 `234542c96c9b861484688d1d2ed2b65aae164b0dceb8e4e3b0198b1ab7c03632`)
and `shared-ff-frame-cache-corrected-controls-source-1203.json` (140 updates,
SHA-256 `5b921c6d42efc382802e0e746248a9a69b8536bc573eab3c89c217b731da2183`).
Root retains the sole Mesen queue; helpers perform source work only.

The rejected `d619a05c` trial broke Rogue Dawn's cold start. Bisection isolated
the fixed E bridge: Rogue's actual `01:A162 JMP E033` enters its interior,
which the proposed factoring moved. The corrected candidate restores every E
bank byte and initializes at the existing FF heartbeat instead. Rogue now
passes the same cold start and 28 updates. The negative and all earlier source
receipts are preserved; they do not qualify the corrected build.

## Implementation and qualification

The candidate uses twelve existing cold FF gate envelopes to fund 216 bytes of
code. It keeps the raw `FwCheck` entry at $AA2D as a full 16-byte comparison.
The live gameplay predicates and original C-bank mapping/restoration remain.
The FF heartbeat arms reuse while the UI dispatcher runs; its original raw
query remains full and does not publish the positive state. The first scoped
consumer still requires a full successful check. Main end clears reuse before
publishing readiness, and each actual FF header zero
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

Remaining gates: finish the all-owner RAM exclusion, including the exact
Metroid mixed Water-area/event request that can expose a $0700 placeholder,
and the imported Contra/Castlevania pointer domains. Narrow gate funding/reader
and interrupt proofs to the actual twelve funders, qualify the complete active
frame/header lifetime and future stack readers, broaden strict Main tests, then
measure the candidate in Mesen. Only after those pass should Downloads be
replaced and tested in its actual launch context. Releases stay empty.
