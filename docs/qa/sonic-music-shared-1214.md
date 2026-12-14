# Shared full Sonic and Super Sonic music

`tools/audit/sonic_music_shared_1214.py` exports
`compile_shared(owner=43) -> (images, entry, metadata, normalized_scores)`.
All image construction is in memory. `images` has `sonic`, `super` and
`common` entries, each exactly 8 KiB.

Each family loads its own **A000 score image into WRAM5 first**, followed by
the **identical C000 common image into WRAM6**. The common image begins with
a JMP to the shared host. The host selects `$5115=5` during its call and
restores PRG14 (`$8E`) before the existing `$9A0C` return. The caller must map
WRAM6 in C and E110 in E. Register helpers are local to the common bank;
only the already installed E110 `$EC14` volume helper remains external.

The global dictionary contains 88 event tuples and 173 patterns. Thirty-five
patterns are shared naturally between the complete source playlists. Several
additional Super-only patterns move into the common bank so both independent
A banks fit. The common pointer table includes all patterns; the active A
bank's orders reference only its own available patterns. The A images retain
their distinct fixed-address order and tempo tables. Both sets retain all
four selected voices and their complete source forms.

| Compressed image | Bytes |
| --- | ---: |
| Sonic A / WRAM5 | 3,351 |
| Super Sonic A / WRAM5 | 3,280 |
| Shared C / WRAM6 | 3,899 |
| **Total stored once** | **10,530** |

This saves **2,643 bytes** against the separate full arrangements, which
totaled 13,173 bytes. The shared stream must be the **archive tail**:
`Sonic A`, `Super Sonic A`, `common C`. Sonic's descriptor path skips the
Super data before reaching the common tail; Super's path proceeds to that
same tail. Do not duplicate the common compressed bytes in both paths.
Metadata gives both exact byte offsets and 32-byte-aligned starts. With
alignment padding, the occupied extent is 10,555 bytes.

The code uses 7,190 bytes of C; A uses 7,889 and 8,099 bytes. Private state
and the three-tick note-grid/timbre adaptations remain as documented in
`sonic-music-full-1214.md`.

`sonic-music-shared-1214.json` records complete compiled row traversals for
all 28 selections, original overflow-tempo phase and frame skipping, caller
zero-page and stack preservation. Every call must publish exactly
`$5115=5`, then `$5115=$8E`. Testing uses fixed CPU memory buffers and checks
those mapping requests; native MMC5 loading, audible output and gameplay
still require root's single Mesen queue.
