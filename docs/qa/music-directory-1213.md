# Music Test expansion

The [Goku nightly](goku-native-1213.md) is the reference for these checks.
It has 45 selectable music rows. The compact menu is a separate test build.
It shares effect labels and song browser data so more characters can have
their own entries without removing existing songs.

## What the emulator checks

1. Run `run_music_directory_1213.py` through the bounded runner with output
   `build/music-directory-1213` on the reference nightly. This records one
   aggregate baseline. No screenshots or per-frame files are saved.
2. Run the same script with `--compare` in the same bounded directory.
   For every row, compare the first and last effect screens, wrap back to
   the first effect, return to Music and play the default track. Compare
   the playback screen, tick count, NMI count and sound register write count.
   Peak NMI time may vary within the frame budget.
3. Run `check_music_directory_native_1213.py` in the same directory. It
   adds Goku's 14 song and nine effect results to the second receipt. This
   checks pitch hashes, cue selection and alternate restoration against
   the installed Goku results.

All three stages passed for candidate
`dea783975c3970adca1f9508e813dc7925ede630bec7433c7ee30de0fd452ce1`.
The candidate remains private. The 45 default previews do not establish
that every song on every row has been tested, or that all 101 characters
have dedicated music.

The [CPU comparison](music-directory-cpu-1213.json) verified 2,278 display
packets, 509 effect pointers and 11,520 variant transactions. The overflow
flag differed in 476 input comparisons. The live caller tests covered both
directions of the difference through an interrupt and the next idle update.
The game took no branch on the differing flag and the saved status matched
again on that update. The 101-row sizing and navigation test uses synthetic
entries. Only 45 real entries are present in this test build.
