# Steve Hermann original Shatterhand music component

The supplied `C:/NES/Shatterhand (USA).nes`, SHA-256
`fbdfaab40aedda270d7473be37566b59e68811d932740c105d84fa6b1a7f19e1`,
contains a self-contained 16 KiB music bank in physical PRG banks 0 and 1.
This component retains its executable driver and original scores at their
original CPU addresses. It emits no ROM files and installs nothing.

`tools/audit/steve_music_1214.py::prepared()` reconstructs the qualified pair
of 8 KiB WRAM images from the source ROM and the recipe-bound
`steve-music-1214.json` receipt. The compressed pair occupies 8,529 bytes
(2,372 and 6,157). Both must be mapped together at `$8000..$BFFF`.

Call `$9700` once per music frame. A zero accumulator advances the current
cue; A=1 through 14 selects a source cue and advances once. A=15 stops BGM;
A=16 stops all original audio. The gate preserves gameplay zero page
`$E0..$FE`. Its foreground save is `$9780..$979E`; persistent private
driver zero page is `$97A0..$97BE`. The original 360-byte music state is
relocated to `$94D0..<$9638` inside the first WRAM image. These are private
to the loaded component and add no resident native RAM allocation.

Source cues 1–7, 12–14 loop. Cues 8, 9 and 10 end after 450, 961 and
1,316 calls. Cue 11 is a two-call silence cue and should not serve as an
area theme. Cue numbers are source IDs; SMB area/event assignment is a
separate host decision. No source cue requests DMC or reads a fixed ROM
bank, so no sample replacement is needed.

The bounded source test compares all 51,604 catalog calls and 196 warm
cue pairs (11,368 further calls), including stop controls. Ordered APU
requests, complete private state and persistent zero page match the
original. Every comparison frame changes and checks all 31 gameplay zero
page bytes. The largest observed gated call costs 9,388 CPU cycles.
The warm test originally exposed a post-end cue-11 coverage gap; its
additional native reads/code are included in the final image.

This is CPU component qualification only. Host routing, mapper publishing,
IRQ/NMI ownership, SFX integration, playback/listening and actual nightly
delivery remain unqualified. No helper platforms or gameplay actors change.

Reproduce with:

```powershell
python -B tools/audit/run_bounded_build_v1.py --output build/steve-music-1214 --resume --max-files 1 --timeout 600 -- python -B tools/audit/steve_music_1214.py --package --publish-receipt
```

Omit `--resume` only if the owned temporary output directory is absent.
The single generated build file is `build/steve-music-1214/proof.json`.
