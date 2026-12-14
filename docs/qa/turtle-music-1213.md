# Four Turtle playlists

The December 13 Downloads nightly adds Sewer 2, Boss and Way to go! to the
12 existing songs. Numbers below use the one-based source playlist.

| Turtle | Underground | Castle | Stage clear | Castle clear |
| --- | ---: | ---: | ---: | ---: |
| Leonardo | 3 | 10 | 13 | 11 |
| Raphael | 9 | 12 | 13 | 11 |
| Michelangelo | 3 | 12 | 15 | 15 |
| Donatello | 9 | 10 | 15 | 15 |

The other cues stay shared. Song 4 still overlaps retained data. The menu
contains four different playlists, so the music completion count is unchanged.

## Storage and verification

In addition to the three previously allocated ranges, the composer verifies
and grants the 36 bytes of track headers at 104:98D8–98E3, 98FC–9907 and
9920–992B, plus eight pointer bytes at 107:BEB2–BEB5, BEC8–BEC9 and BEDC–BEDD.
These inclusive ranges have original Kirby preimages and no overlap with the
registered Kirby recurrence domains, retained turtle scores or descriptor roots.
The selector uses the retired helper space in bank 50 at C46B–C4B3 with a
six-byte hook at C41E. Sunny's archive, cache version and CHR stay unchanged.

The bounded source checks covered 24,579 paired calls, 12,288 selector cases
and 1,824 split IRQ injections through the lookup. Mesen ran 14 choices per
Turtle on the candidate and repeated them from Downloads. Eight temporary
room entries checked the underground and castle themes over 32 Main updates
each, with zero to two lag frames. This covers room starts only.

See the turtle-*-1213.json receipts. The verified local ROM has SHA-256
`00b68b6c6e0cf9e0796f8af43e3e61fee86077a298c702a6b32dd97f44e092dd`.
The Drive upload is pending. GitHub releases remain empty.
