# Mega Man body CHR repack candidate

`tools/audit/mega_music_repack_1214.py` provides `build(raw, parent_sha=None)`.
Supplying `parent_sha` binds an explicit in-memory parent. It returns the
modified bytes and compact metadata; it never writes a ROM or runs Mesen.
The checked chain applies `special_music_repack_1214.build` first, then this
component, and verifies that all eight earlier retired pages remain blank.

The 24 active legacy body pages at 53–77, excluding historical hurt page 62,
fit seven retained pages: 53, 56, 60, 61, 64, 71 and 77. The following pages
are cleared for subsequent allocation: **54, 55, 57, 58, 59, 63, 65, 66, 67,
68, 69, 70, 72, 73, 74, 75 and 76**, totaling **17,408 bytes**.

The repack patches only tiles in the 136 original body records and the
corresponding entries of all seven installed logical-to-physical map mirrors.
It preserves 988 complete 8x16 sprite patterns, including transparent pixels,
and every palette, flip and coordinate byte. The seven groups contain 31,
32, 32, 32, 28, 28 and 22 unique patterns.

All actual record pointers bind through the installed compact pointer tables.
Mega Man starts at global metasprite ID 145. Left pointers use PRG4 `$B3DE`
and `$B4DA`; right pointers add the length byte at `$B5D6`. The literal
direction-selection prefix at `$A3F1` is checked and executed for 204 cases.
This explains why the installed right pointer arrays do not resemble the old
source arrays. The linked body records themselves remain literal source bytes
before the repack.

Historical hurt page 62, death page 91, special body pages 117–119 and current
injury/Bass pages 244–246 remain literal. Bullet, particle, private alternate,
special-weapon and native enemy art is outside this repack. The resource map
proves that each affected physical body page has only its single original
logical-map entry before compaction. Named special/Samus/remaining/HUD
physical tables do not overlap the retired pool; native Giant art starts at
168 and private character pools are above 255.

`mega-music-repack-1214.json` is the compact static receipt. This establishes
linked source-pixel and map preservation, with no native gameplay, full
producer census or installed-delivery qualification. Protect the repacked
pages and retired allocations from later full-art regeneration.
