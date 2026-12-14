# Special-weapon CHR repack candidate

`tools/audit/special_music_repack_1214.py` provides
`build(raw, parent_sha=None) -> (image, metadata)`. It constructs the image
in memory; it writes no ROM and performs no emulator run. An explicit
`parent_sha` may bind a preceding in-memory integration.

Sixteen existing special-weapon families fit eight retained physical pages:

| Retained page | Source families | Unique 8x16 patterns |
| --- | --- | --- |
| 169 | 0, 1 | 24 |
| 173 | 2, 3 | 24 |
| 177 | 4, 11 | 23 |
| 179 | 5, 12 | 24 |
| 181 | 6, 7 | 22 |
| 185 | 8, 9 | 24 |
| 189 | 10, 13 | 24 |
| 197 | 14, 15 | 15 |

Physical pages **171, 175, 183, 187, 191, 193, 195 and 199** are cleared,
recovering **8,192 bytes**. Page 201 and family 16 remain literal because
the remaining-weapons selector also publishes page 201.

The component binds 230 original left/right records through installed pointer
and bank tables, verifies 648 complete sprite patterns and preserves every
attribute and coordinate byte. It updates 606 tile cells plus the seventeen
physical selector entries. The three compiled selector reads retain their
existing `ORA #1` contract. All referenced transparent pixels count as owned.

Both Water Shield fast paths are included: the eight-entry tile table and
the direct single-part tile immediate use the same remapping as the linked
records. Other compiled bytes remain literal. The helper checks actual
Samus/remaining-weapon selector readers and all seven legacy map mirrors;
their output domains exclude the cleared pool. The native Giant pool is
even-numbered; this component retires only odd pages.

`special-music-repack-1214.json` is the compact static receipt. Native actor
selection, full weapon behavior, mapper publication and installed gameplay
still require root's single Mesen queue. Prevent full-art regeneration from
overwriting the remapped pages or subsequent music allocation.
