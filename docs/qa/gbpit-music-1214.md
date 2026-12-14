# GB Pit original score component

The supplied `Kid Icarus - Of Myths and Monsters (USA, Europe).gb` has
SHA-256 `92c1fbf422abb8f09ca7fdbb563d1284108cc042e60e1222422986d9a59f9d97`.
Its original sound driver is in ROM bank 5 at `$4000`; `$0C55` initializes
one channel from the directory at `$47B8`. The component extracts the
original notes, rests, note lengths, nested loop counters, independent
channel loops and tempo dividers.

Use `gbpit_music_1214.component()` to obtain `(image, entry, helpers, obj)`.
The first value is one 8 KiB WRAM image for `$C000..$DFFF`; the host entry
is `$DAE3`, also exposed by the leading JMP. Its packed size is 5,633 bytes.
The 104-byte helper payload matches the currently installed A14 writer
helpers. Keep A14 mapped at `$A000..$BFFF` and the existing E110 writer view
while this player runs. No DMC is used.

The default fourteen role indices map to these original directory IDs:

| Role index | Source ID | Voices |
|---:|---:|---:|
| 0 | 31 | 4 |
| 1 | 35 | 4 |
| 2 | 39 | 4 |
| 3 | 43 | 4 |
| 4 | 47 | 4 |
| 5 | 51 | 4 |
| 6 | 55 | 4 |
| 7 | 59 | 4 |
| 8 | 63 | 4 |
| 9 | 67 | 4 |
| 10 | 23 | 4 |
| 11 | 71 | 3 |
| 12 | 74 | 3 |
| 13 | 29 | 2 |

These are source IDs rather than asserted scene names. `component(cues)`
accepts a fourteen-element role-to-index map if the host needs a different
area/event assignment. Owner 6 is published by the hosted fixture; the
existing loader must restrict loading this bank to the GB Pit alternate.

The player preserves the host's `$00..$02` loan. Private cache state uses
`$DF00..$DF2B` and `$DF40..$DF6D`; it introduces no resident native RAM.
The independent channel reader avoids truncating ambience whose separate
loop lengths have an impractically large combined period.

The receipt binds all three source modules. A memory-only PyBoy fixture
calls the supplied executable once per original GB VBlank and verifies
every note/rest/end clock over 74,802 frames, including another loop of
each repeating voice. The assembled 6502 reader matches the same timeline.
Fourteen 768-frame host fixtures exercise the actual installed register
helpers, foreground scratch preservation, pause and stop. The original GB
oracle exposed the source's per-channel tempo divider; the final reader
retains both the initial divisor and inline `$AF` changes.

The NES pulse envelopes, duties, sweep/vibrato, stereo and noise timbre are
adapted using the existing GB instrument adapter. This is original score
and note-timing qualification, not byte-exact GB audio emulation. Native
MMC5 routing/interrupts, Mesen playback, listening and nightly installation
remain unqualified. No ROM, battery RAM, state, image or audio files were
emitted. GB Pit receives no helper platforms or gameplay changes here.

Reproduce with:

```powershell
python -B tools/audit/run_bounded_build_v1.py --output build/gbpit-music-1214 --resume --max-files 1 --timeout 300 -- python -B tools/audit/gbpit_music_1214.py --compile --native --publish-receipt
```

Omit `--resume` only if this owned temporary directory is absent. The one
generated build file is `build/gbpit-music-1214/proof.json`.
