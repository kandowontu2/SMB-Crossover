# Menu and Celeste audio follow-up

Installed nightly: **D8C642CF**, at `Downloads/SMB-Crossover-Latest-WIP-MMC5.nes`. It includes DK, Options movement/toggles, the mixed-input BGM guard, Celeste audio, cold-load OAM and Celeste palette repairs. The newly reproduced legacy-avatar history bug is still open.

**New user report:** Bill, Bass, Sophia, Simon, Scrooge, Samus, Ryu, Rygar, Pit, Mega Man, Mario/Luigi, Link and Lance can show garbled BGM portraits after an expanded portrait. Native Mini→Mario and Celeste→Mega comparisons reproduce it. Legacy BGM rendering omits character select's graphics reset and inherits direct CHR modes/windows. This is distinct from the repaired cold-load missing-sprite bug; transition stability alone does not establish canonical art. See [the retained diagnostic](bgm-legacy-corruption-1225.json).

| Report | Finding and verification |
| --- | --- |
| Donkey Kong's roster portrait disappears after visiting | **Fixed and delivered.** The next character's arrow overwrote DK's right-middle tile, then cleared it to a blank. A revised bottom-row layout gives every arrow a blank cell. The full portrait survives native visit, leave and revisit checks, including the actual Downloads ROM. It fits the original 440-byte stream; no CHR artwork changed. |
| Down flickers in Options | **Movement and toggles fixed and delivered.** Navigation uses 20 bytes; toggles use 29 bytes for the changed row and focused cursor. Twelve real toggles and eight Up/Down moves all finish within vblank, including the actual Downloads ROM. The 25-byte proposal was rejected because it changed the final PPU address. |
| BGM blackouts or corrupt avatars | **Avatar publication fixed; cold blackouts remain.** The transition observer now includes the portrait and cold-song interval omitted by the old settled-navigation check. Cold restore refreshes hardware sprites before rendering resumes. All 56 targeted transitions pass both privately and from the actual Downloads file. |
| BGM portrait has the wrong color | **Fixed and delivered.** Returning from Contra Force to Celeste left one sprite color from the previous character. A Colors-only thunk initializes her state. Wrong-color revisits fall from two to zero in the targeted native run. |
| Celeste music distorts on NES / EverDrive N8 Pro | **Driver repair delivered; hardware retest pending.** The port ran vanilla audio setup around Celeste's own driver, including a DAC reset after playback. The repair isolates Celeste's entry, retains native SFX, and avoids that reset. Full-wrapper CPU cases and a 512-frame native music run pass on the composed build; the NES/N8 Pro listening test is still required. Original supplied Zap & Dash sounds correct on the user's hardware. |

The [delivery receipt](menu-audio-repairs-delivery-1225.json) binds all installed bytes to the tested candidate. The same-name Downloads boot, Options movement, DK lifecycle and Celeste lives-to-stage controls match their private observations exactly. Seven composed private controls also include Mario and DK lives screens and Celeste's 512-frame playback.

The original lives-screen goal remains unfinished: portraits, names and startup splash are delivered, but several character constructors still stall. On the last measured EB8C build, Jay/Steve's music-loading missed-input frames fell to zero; each still had 121 pre-card missed-input frames from its character constructor. This menu repair does not change those constructors.

Native evidence is retained in `build/dk-spacing-native-1225/receipt.json`, `build/options-cursor-native-1225/receipt.json`, `build/bgm-avatar-native-1225/receipt.json`, and `build/celeste-dmc-candidate-native-1225/receipt.json`. Source qualification is retained in the three agents' existing aggregate receipts. Superseded DK debugging PNGs were pruned; their hashes and full nametable/OAM/CHR observations remain in the baseline receipt.

No release, patch, ROM backup or Drive upload was created. The user is updating the stable tester file manually. Stop new work at 22% usage remaining, leaving a buffer above the user's 20% floor.
