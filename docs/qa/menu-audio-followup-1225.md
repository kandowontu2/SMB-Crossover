# Menu and Celeste audio follow-up

Installed nightly: **F14993A8**, at `Downloads/SMB-Crossover-Latest-WIP-MMC5.nes`. The DK, Options, mixed-input BGM guard, Celeste audio and BGM avatar repairs are delivered.

| Report | Finding and verification |
| --- | --- |
| Donkey Kong's roster portrait disappears after visiting | **Fixed and delivered.** The next character's arrow overwrote DK's right-middle tile, then cleared it to a blank. A revised bottom-row layout gives every arrow a blank cell. The full portrait survives native visit, leave and revisit checks, including the actual Downloads ROM. It fits the original 440-byte stream; no CHR artwork changed. |
| Down flickers in Options | **Fixed and delivered for D-pad movement.** All eight original moves re-enabled rendering after vblank. Cursor-only movement reduces the queued packet from 70 to 20 bytes. All eight moves finish within vblank, including the actual Downloads ROM. Option toggles retain their existing full redraw. |
| BGM blackouts or corrupt avatars | **Avatar publication fixed; cold blackouts remain.** The transition observer now includes the portrait and cold-song interval omitted by the old settled-navigation check. Cold restore refreshes hardware sprites before rendering resumes. All 56 targeted transitions pass both privately and from the actual Downloads file. |
| BGM portrait has the wrong color | **Fixed and delivered.** Returning from Contra Force to Celeste left one sprite color from the previous character. A Colors-only thunk initializes her state. Wrong-color revisits fall from two to zero in the targeted native run. |
| Celeste music distorts on NES / EverDrive N8 Pro | **Driver repair delivered; hardware retest pending.** The port ran vanilla audio setup around Celeste's own driver, including a DAC reset after playback. The repair isolates Celeste's entry, retains native SFX, and avoids that reset. Full-wrapper CPU cases and a 512-frame native music run pass on the composed build; the NES/N8 Pro listening test is still required. Original supplied Zap & Dash sounds correct on the user's hardware. |

The [delivery receipt](menu-audio-repairs-delivery-1225.json) binds all installed bytes to the tested candidate. The same-name Downloads boot, Options movement, DK lifecycle and Celeste lives-to-stage controls match their private observations exactly. Seven composed private controls also include Mario and DK lives screens and Celeste's 512-frame playback.

The original lives-screen goal remains unfinished: portraits, names and startup splash are delivered, but several character constructors still stall. On the last measured EB8C build, Jay/Steve's music-loading missed-input frames fell to zero; each still had 121 pre-card missed-input frames from its character constructor. This menu repair does not change those constructors.

Native evidence is retained in `build/dk-spacing-native-1225/receipt.json`, `build/options-cursor-native-1225/receipt.json`, `build/bgm-avatar-native-1225/receipt.json`, and `build/celeste-dmc-candidate-native-1225/receipt.json`. Source qualification is retained in the three agents' existing aggregate receipts. Superseded DK debugging PNGs were pruned; their hashes and full nametable/OAM/CHR observations remain in the baseline receipt.

No release, patch, ROM backup or Drive upload was created. The user is updating the stable tester file manually. Stop new work at 22% usage remaining, leaving a buffer above the user's 20% floor.
