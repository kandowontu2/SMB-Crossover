# Complete Sonic 3 arrangements in two WRAM banks

`tools/audit/sonic_music_full_1214.py` supplies
`compile_set('sonic' | 'super', owner=43)`. It returns
`[bank5, bank6], entry, metadata, normalized_score`, entirely in memory.
Unlike the earlier single-bank candidate, these arrangements do not truncate
long cues. Both retain FM2 melody, FM4 harmony, FM1 bass and original DAC
rhythms adapted to NES noise, through the complete selected source forms.

The source ROM, playlists and synthesis/three-tick note-grid adaptations are
the same ones documented in `sonic-music-1214.md`. `sonic_music_1214.scores`
now also accepts `source_timing=True`; its default behavior is unchanged.

The full sets use original SMPS overflow-tempo frame skipping, including the
source's initial accumulator value. Constant source tempo is handled by a
small host gate rather than a tempo effect on every score row. Cues that
change source tempo retain the earlier explicit row-duration arrangement.
This permits pattern deduplication and empty-row runs without shortening the
score. It does not restore the original FM instruments, modulation or PCM.

Load the first image into WRAM5 at `$C000` and the second into WRAM6 at `$A000`.
The first image begins with a JMP to its host. The host selects bank 6 through
`$5115` while executing and restores PRG14 (`$8E`) before returning through
the existing `$9A0C` interface. The old `$A590` register helpers are embedded
and relocated into the player bank; no new PRG helper installation is needed.
The installed E110 `$EC14` volume helper remains required. Private state is
`$DF00..$DF2D`; `$DF2C` holds tempo phase and `$DF2D` marks a player advance.

The final bank stream sizes are **2,880 + 3,389 = 6,269 bytes** for Sonic and
**3,296 + 3,608 = 6,904 bytes** for Super Sonic. The C bank uses 5,428 and
6,894 bytes respectively; A bank uses 8,191 and 8,190. No stream crosses a
physical bank boundary. The same installed loader can decode the two complete
8 KiB images.

`sonic-music-full-1214.json` records all 14 selections for each set through a
complete compiled order traversal and return to a repeated position, including
terminal silent patterns for finite cues. The longest case exceeds 9,300 video
frames. Each row is compared against the source-derived normalized score;
every frame also checks the fractional skip accumulator, caller zero-page
restoration, stack return and PRG14 restoration request. Peak tested host cost
is about 2,200 CPU cycles.

This is compiled CPU/score qualification. Memory mapping is represented by
fixed CPU buffers, so the `$5115` writes and restoration are checked without
emulating MMC5 switching. Native cold loading, audible output, gameplay and
installation still require root's Mesen queue.
