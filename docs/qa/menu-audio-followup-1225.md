# Menu and Celeste audio follow-up

Installed nightly: **EB8C67E8**, at `Downloads/SMB-Crossover-Latest-WIP-MMC5.nes`. The fixes below are private candidates until a later delivery receipt says otherwise.

| Report | Finding and verification |
| --- | --- |
| Donkey Kong's roster portrait disappears after visiting | The next character's arrow overwrites DK's right-middle tile, then clears it to a blank. A revised bottom-row layout gives every arrow a blank cell. The full portrait survives native visit, leave and revisit checks. It fits the original 440-byte stream; no CHR artwork changed. |
| Down flickers in Options | All eight original moves re-enabled rendering after vblank. Cursor-only movement reduces the queued packet from 70 to 20 bytes. All eight candidate moves finish within vblank. Option toggles retain their existing full redraw. |
| BGM blackouts or corrupt avatars | A transition observer now includes the portrait and cold-song interval omitted by the old settled-navigation check. Seven cold loads briefly damage the first two hardware sprites despite correct foreground OAM, CHR and palette. Cold restore needs a genuine OAM refresh before rendering resumes. |
| BGM portrait has the wrong color | Returning from Contra Force to Celeste leaves one sprite color from the previous character. Celeste's preview context omits its active flag. A source repair is being qualified. |
| Celeste music distorts on NES / EverDrive N8 Pro | The port runs vanilla audio setup around Celeste's own driver, including a DAC reset after playback. A candidate isolates Celeste's entry, retains native SFX, and avoids that reset. Full-wrapper CPU cases and a 512-frame native music run pass; the NES/N8 Pro listening test is still required. Original supplied Zap & Dash sounds correct on the user's hardware. |

The original lives-screen goal remains unfinished: portraits, names and startup splash are delivered, but several character constructors still stall. The EB8C update removes Jay/Steve's music-loading missed-input frames; each still has 121 pre-card missed-input frames from its character constructor.

Native evidence is retained in `build/dk-spacing-native-1225/receipt.json`, `build/options-cursor-native-1225/receipt.json`, `build/bgm-avatar-native-1225/receipt.json`, and `build/celeste-dmc-candidate-native-1225/receipt.json`. Source qualification is retained in the three agents' existing aggregate receipts. Superseded DK debugging PNGs were pruned; their hashes and full nametable/OAM/CHR observations remain in the baseline receipt.

No release, patch, ROM backup or Drive upload was created. The user is updating the stable tester file manually. Stop new work at 22% usage remaining, leaving a buffer above the user's 20% floor.
