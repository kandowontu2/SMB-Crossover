# FF frame-cache delivery, December 3

The installed Downloads nightly is now `4163414f`. All twelve private and
twelve actual Downloads test groups passed, with matching receipt and
controller hashes. Installed and shared-queue ROM bytes match. Patch guards
are clear. No backup, release, video, or capture files were created.

Mesen measured an average saving of **1,882 CPU cycles per update** for each
FF class while idle or walking. Their sampled lag count remains 64 out of 96
video frames; this improves the CPU budget but does not yet remove the visible
slowdown. Mario and Mini Mario retain zero sampled lag with four extra cycles
per update. Samus retains zero with one extra cycle; Rogue Dawn's count is
unchanged at 38. The checks cover eight Easy 1-1 opening identities and four
FF natural-Goomba controls in each launch context, not full-stage or all-roster
lag-free performance.

Final source proof: `shared-ff-frame-cache-source-1203.json`, SHA-256
`3daac40e30e0242a262cc79164fe3b49d961acbdea18933400058eabf2b4d0c7`.
Final native proof: `shared-ff-frame-cache-native-1203.json`, SHA-256
`f1c0e803d404ae243941e171d54094c1774ab04c4389c12c047901016207a84a`.
The source proof binds 1,836 dependencies, 224 paired Main updates, eight
independent paired cold starts, and 2,022 interrupt vectors. Independent
review found no concrete blocker. Larger common costs are being profiled next.

The development notes below describe how this candidate was qualified.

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
valid-index contracts. At that earlier stage, the RAM audit remained pending
for imported Metroid/Contra/Castlevania stream-pointer domains.

The initialized-domain RAM prerequisite is now merged and passed, including
the Metroid water case and imported Contra/Castlevania streams. A separate
one-byte BSS contribution was compiled and linked at $07EE; existing fields and
ROM bytes did not move. The proof applies to the installed native campaign
(34 records, three water areas, SMB2J features disabled). New campaign data or
music/descriptor changes require revalidation.

The owned helper and Main-end interrupt proof passed 98 cuts and 294 vectors,
including a normal NMI after readiness publication. Paired state and hardware
remain literal; the inherited C-shadow publication gap and normal $0139/$0146
updates have exact source protocols. Fresh future-reader analysis covers the
42-cell retired stack union. The twelve-funder reader ledger is also complete.
Its separate previous-owner/mode ancestry protocol and the shared public
decoder interrupt-prefix tests are now complete and bound by the final proof.

Fresh Mesen baseline checks passed eight openings and four FF enemy controls
on the unchanged parent Downloads ROM. The subsequent candidate and actual
Downloads comparisons also passed, as reported above. Releases stay empty.

The music helper has prepared Parodius and SMB3 components preserving ordered
APU writes and DMC data, plus a separate Chip/Dale original-driver component.
Their mappings, storage, scratch ownership, and host playback remain
unintegrated. Current music routes are unchanged. Two helpers now split the
playback adapter and safe soundtrack repacking; the third profiles shared lag.
