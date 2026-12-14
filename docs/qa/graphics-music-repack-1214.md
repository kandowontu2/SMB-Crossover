# Additional graphics capacity for music

Two chainable, memory-only transforms qualify 7 KiB of additional CHR
capacity on the installed `6074f145` source. Neither writes or installs a
cartridge. Their receipts retain their separate parent/candidate hashes.

`parodius_music_repack_1214.build(raw)` frees pages **850, 855 and 859**.
Pickup pages 835/850/859 share 30 exact patterns on page 835. Weapon pages
853/855 share 22 exact patterns on page 853. All 1,413 linked pool-pointer
entries and 3,789 complete sprite parts preserve source pixels, attributes,
coordinates, order and record length. The actual six selector-column
readers are bound. Body, death and all listed Silius pages remain literal.

`darkwing_graphics_music_repack_1214.build(raw)` frees pages
**296–299**. It packs 70 pose pairs into 19 pages and independently decodes
all 142 body records / 1,317 displayed 8x16 parts, including the retained
page-300 pose. Exact reflected patterns share storage, with matching H/V
attribute compensation. Coordinates, palettes, priority, part order and
record sizes remain identical. All weapon pages and page 300 remain
literal. The actual A67 pointer/page readers and body publisher are bound.

Both transforms reject an input if their affected graphics page contains
an unrecognized later payload. They accept unrelated PRG/CHR changes,
including the special-weapon repack, provided their exact local preimages
and linked records remain valid. The three transforms commute in both
orders on the installed parent, yielding candidate SHA-256
`2d6dc893b05026f81e97f249cdc89aca00971eb97e36701120326fb5a5e0d77d`
and 15 KiB total free pages including the eight special-weapon pages.

These are static linked-source and complete per-part pixel proofs.
No emulator run, arbitrary corrupted selector/savestate claim, universal
CHR-producer claim or nightly delivery is attached. A final mounted build
still needs the root's native checks. No helper platforms change.

Final Fantasy offered no whole-page merges after excluding the current
music reservations. Zelda II and CV3 were already repacked for installed
music and were left untouched. No exploratory output trees are retained
for those exclusions.
