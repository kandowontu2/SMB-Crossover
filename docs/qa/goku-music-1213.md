# Goku original music source review — December 13

Read-only cartridge/source review; no build, CPU playback test or Mesen run.
The inspected Downloads parent is `efe9fce7ccf829d76af42cab42ed9e58e0b2a34596bfbb4b466581e9fe97dee7`.
Goku still uses Rygar music. A complete reusable Dragon Power audio component
exists, but its historical placement is occupied in the current ROM.

## Authority and reusable component

The supplied `C:/NES/Dragon Power (USA).nes`, SHA-256
`e52cc421c726181a35f0cc9e8969a8aad50abd17bdc7eea59dc065990a576147`,
is the authority. No Dragon Power/Goku game or soundtrack class exists in the
extracted Crossover 2 project; do not invent a project playlist for this guest.

`src/dragon_power_audio.s` and `src/dragon_power_audio_native.inc` retain the
original six-voice interpreter, complete descriptors/streams and request API.
The compact checkpoint at
`checkpoints/2026-10-28/dragon-power-authentic-audio/` is live. Its
`component.bin` is 5,445 bytes, SHA-256
`db62010cff2f70ab534ec1fbdb484192bd7b80f90f001eb6dbe6db791258543b`:
5,152 source bytes plus 293 adapter bytes. Historical controls cover all 100
valid requests, 6,464 ticks and 540 IRQ injections. They are not current-parent
or native qualification. The old `build/dragon-power-audio-v1/` and
`build/dragon-power-component-v1/` paths are absent.

## Song groups and proposed crossover roles

Request IDs below are hexadecimal **voice descriptors**, not whole-song IDs.
Submit each listed group in order before the next tick. Original APIs are
bank 0 `$98E0` and bank 3 `$98A8`; the table starts at bank 3 `$8040`, four bytes
per descriptor. Nine holes, decimal 33–35 and 39–44, contain `$FFFF` pointers
and must remain refused. This does not prohibit valid effect `$33`.

| Crossover role | Request group | Original evidence / qualification |
| --- | --- | --- |
| Ground | `$04,$05,$06` | Bank 0 `$820C..$8239`, ordinary map-mode selection. |
| Water | `$0D,$0E,$0F` | Same selector, `F9=1`, nonnegative `D1`, `D0 >= $14`; assigning it to water is an adaptation. |
| Underground | `$18,$19,$1A` | Original side-view NMI `$8102` calls `$8243`, which selects this table column. |
| Castle | `$24,$25,$26` | Complete three-voice score at `$8948/$89C4/$8A30`; scene name and loop behavior remain unqualified. Proposed adaptation only. |
| Sky bonus | `$07,$08` | Original menu selection `$8282..$828B`; bonus assignment is an adaptation. |
| Pipe intro | `$00,$01,$02,$03` | Exact original startup group at `$8CE5..$8CF8`, called from `$8368`. |
| Star | Startup group, or the unused candidate group `$10..$13` | Adaptation requiring playback/length review; no original invincibility assignment established. |
| Death | `$1D,$1E,$1F,$20` | Dying state 3:`$EC17` sets `$42=$80`; 0:`$8491` then selects scene `$98=$20,D8=$82`. `$85E6` derives `$99=2`; `$8247..$8272` selects this four-voice group. |
| Game over / alternate game over | Same death group | Reuse of the established death scene; separate game-over song semantics are not established. |
| Victory / level clear | `$09,$0A,$0B,$0C` | Source scene-music group selected by `$8247` when `D8 & $30 == $20`; SMB victory assignment is an adaptation, not an authenticated original clear cue. |
| Castle clear | Same victory group | Explicit adaptation; do not label another unidentified jingle as an original ending. |
| Hurry | Retain current area, overlay `$64,$65` | Original low-health warning at 0:`$9A69..$9A7C`, on health reaching decimal 30. Time-warning use is an adaptation; it is not a tempo-change API. |

`$61` is **pause**, not death: bank 0 `$99FB..$9A09` checks fresh Start,
clears audio, requests `$61`, and changes the paused mode. Keep pause separate.
The candidates `$10..$13`, `$14..$17` and `$24..$26` contain intact musical
streams; their names must not be inferred merely from their table order.

## Current integration and placement

The canonical `src/entrypoint.s` does not include `dragon_power_audio.s`, and
the full frozen component does not occur anywhere in the installed ROM.
Gameplay `DpAudioRequest` currently writes `DpCues` and then `DpCueCount`.
`DpMovement` clears the vector at its next start. There is no consumer in
the canonical source. The vector is safe only after completed movement;
an NMI consumer needs a separate committed publication, not a read of a
partially produced count/vector.

Rebuild the component against current writer callbacks and RAM aliases rather
than copying its historical absolute binary. State uses exclusive
`RgAudioRam[0..136]` and five `RgAudioCpuZp` bytes, not `RgAudioZp`, whose CV3
aliases are cleared by the shared Silent path. Preserve previous music/DMC
owner release, real A/C hardware and bank shadows, Begin/Finish mixing,
explicit cold/character initialization, pause, silence and return-to-area.

The old bank-96 `$A980..<$BEC5` extent is **not available**: the current parent
has 5,433 non-`$FF` bytes in that 5,445-byte interval and differs from the
checkpoint at its first byte. The historical grant cannot authorize an
overwrite. A fresh source-owned allocation/relocation is required. Sunny's
CHR 743–755 and WRAM 4–7 remain reserved; their unused tails are not funding.
No new space grant is established by this review.

See `dragon-power-audio-2026-10-28.txt` and the checkpoint's `root-review.json`
for historical callback, ownership and timing scope. Current role playback,
complete musical cycles, world effects, ownership/interrupt checks, native
cadence and Downloads delivery remain to be qualified.
