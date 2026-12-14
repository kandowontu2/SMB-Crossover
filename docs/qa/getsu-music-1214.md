# Getsu Fuma original music component

`tools/audit/getsu_music_1214.py` constructs two 8 KiB banks in memory from the
user-supplied `C:/NES/Getsu Fuuma Den (Japan).nes`, SHA-256
`a413567542aab4cf27ff835fd390773455bb61f2af9711ad85043e0a9196033e`.
The exact source CPU player and source scores are retained, with original
zero-page state lifted into the component's private page. No re-sequencing
or waveform substitution is used.

Call `component()` to obtain `[bank5, bank6], metadata`. Map the images at
`$8000/$A000`. Call `$BF00` with A=0 to tick, or a supported source request to
clear state, stop the previous cue, select the new cue and tick once. The host
must enable channels with `$4015=$0F` when starting music. A/X/Y/P are clobbered.
`$BE00..$BEFF` holds persistent component state; `$BF80/$BF81` preserve caller
zero-page `$00/$01`. Other CPU RAM remains untouched. The images encode to
5,118 and 2,977 bytes with the current fast music codec.

The supported source music requests are 81, 83, 86, 88, 91, 95, 98, 101, 104,
107, 110, 113, 116, 119, 122, 125, 128, 131 and 134. Internal original drum
requests 1–3, request 23 and stop request 139 are retained. Other gameplay
SFX requests are outside this component's contract. The five provisional area
choices in metadata are 98, 107, 110, 113 and 122; these are cue IDs, without
an asserted soundtrack title or original-area identification.

`getsu-music-1214.json` records exact ordered APU write equivalence for all
19 supported cues through full endings or repeated original driver state.
The source comparison includes manual `$4011` DAC writes. The component does
not need DMC DMA or an IRQ callback. Longest checked cue: 11,208 ticks. Maximum
ported playback call: 8,713 CPU cycles; first-call initialization costs are in
the receipt. Tests change caller `$00/$01` every tick and assert restoration
and the complete permitted write set. No emulator, mapper host, final score
selection, deployment or installed gameplay qualification is claimed.

Reproduce through the bounded runner with output `build/getsu-music-1214`
and `--max-files 1`. The only build artifact is `proof.json`.
