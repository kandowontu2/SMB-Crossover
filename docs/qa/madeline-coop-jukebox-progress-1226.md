Downloads is now76CEA6C8, verified through two actual Downloads launches and clean patch guards. It includes Madeline and the jukebox. The user confirmed parentE27B's Celeste audio on NES/N8 Pro; that pulse transport is retained. Releases stay empty. The Drive plugin is not connected; anonymous verification confirms the tester still serves A146. No usage floor applies.

The latest priority is loading music on demand instead of eagerly at reset. Madeline, the jukebox and simultaneous two-player play remain active requests.

Madeline source is implemented with the user's exact Deluxe costume page, unchanged physics, ten poses and four walk frames. The flag is bit7 of existing CheatStartLevel at7FFC. The128-byte cheat-input rewrite preserves all original low-bit behavior and passes4882 CPU cases. Packed names leave189 bytes in A81; the actor uses171. Real SMC/mapper continuation and554 IRQ/NMI cuts pass, including270 actual Celeste playback entries.

Final76CEA6C8 passed native character select, canonical menu/lives/gameplay names and first gameplay updates for Madeline, Celeste Mario, Mario and Mini Mario. A menu screenshot was visually checked; its temporary PNG was removed. Fresh title-ready measurement is427. This is an entry test, not a new full-stage claim.

Madeline's BGM route is fixed in component_madeline_bgm_route_1226.py. The exact95-byte A14 browser retains its argument store and public entries. It passes45600 prefix/status cases,150 full returns,4 cold cases,450 argument controls and246 interrupt cuts, including the combined image. Native Madeline cues0/6/7/9 play source songs48/15/52/51 with exact banks, zero black frames and no nested NMI. Primary cues0/3 still play23/27. Row1 is reachable and alphabetic;99:A391 isFF.

The jukebox uses A+Select. It first publishes a stopped hero change, waits for both queue fields and the deferred02FB marker, then starts playback. Direct hero+A was rejected after a real E109 jam. It borrows7383..<738B only in Mode8 with HpValid0. FooterDone clears Delta/HpSupport on every return, including exit, before stale-helper release. It does not borrow the live portrait pointers.

Final76CEA6C8 jukebox native checks passed transitions at527,7729,14931, zero blank frames and zero visible PPU writes. The7202-frame intervals include the stopped/detail phase. Toggle-off, Select, Stop and exit work. Mesen's RMW callback fires twice, so the observer counts the INC instruction. Source proofs include75 portraits,225 audio NMIs,979 IRQ plus979 NMI cuts,28 nested IRQ cuts and16 cold loaders. See madeline-jukebox-combined-native-1226.json.

Music source checks preserve all ten primary tracks and compare complete loops for Madeline's unused tracks48,15,51,52. See madeline-music-source-1226.json. Only user-provided local music is used.

Startup audit milestones are3,4,399,427, with LOADING at5. About396 frames build Sunny/Zelda's cache and28 finish title setup. E27 retains the measured parent's startup dependencies. There is no long countdown; the visible splash historically added about94 frames.

On-demand loading remains deliberately unqualified and uninstalled. component_deferred_music_boot_1226.py and its qualifier prove a287-byte prefix-only reset constructor in the existing289-byte A62 envelope, with complete1KiB copy/readback, accurate00/59/0B/80 readiness, warm and fault cases. All15 generic clients load exact banks from poisoned WRAM with no uninitialized reads, no RAM7 dependency and no modeled render-disable writes. Its only build artifact is build/madeline-1226/deferred-music-boot-source.json. This is source evidence, not native timing.

Remaining boot work is placed foreground Sunny/Zelda ensures and visible group producers before the unguarded NMI bridges. Sunny needs4150 resident bytes plus three score banks; Zelda's three outputs total6527 bytes. Full Sunny RAM7 decoding invalidates Zelda's tail code. Group flags must track this, and Zelda completion must preserve the active5/6 tag. Each owner producer needs a fresh full prefix remount before executing retired cold tables.

Root's new source-only review permits generic1..15 to reuse the exact existing EXT/AUX/SPLIT envelopes before full production only after verified prefix and with no D900 producer active. A later owner producer must freshly remount the original prefix. The existing boot reader DA65..<DB00, initializer DB00..<DC00, cache DF68..<DFE8 and savedX DFE8 may be studied for Mode8 first use. Preserve DA26..<DA65 while live, Zelda DC00 upward and ungranted DFE9..<DFF0. No extra range or runtime installation is granted. Native visibility, faults and complete consumer coverage remain required.

Simultaneous two-player play remains an engine audit. No mode is implemented. Independent actor state, cache/ExRAM conflicts, combined OAM/CHR and P1 audio during P2 updates remain. Historical title/demo spans now hold live Sonic resources; no reusable kernel allocation was proved.

Root owns Mesen. All producers use the bounded runner with python-B and build/madeline-1226 --resume --max-files1 for stdout-only runs. Build is near20000 files. Keep no capture forest. Shared controller/candidate return to idle/Downloads after every run. Stage only current-task files and preserve unrelated edits.
