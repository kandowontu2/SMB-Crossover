# BGM test visibility, December 26

## Installed menu and lives checks

The [directory check](bgm-installed-directory-1226.json) covered 576 actions across 72 rows. The [first half](bgm-cues-0-35-1226.json) and [second half](bgm-cues-36-71-1226.json) covered all 14 cues per row. Across 1,008 starts and 30,546 observed frames, Mesen showed no blank frames or changes to the fixed header and footer. This visual test cannot establish audio fidelity or the correctness of every portrait. Celeste Mario still needs a physical NES and N8 Pro listening check.

The [17-character timing run](bgm-lives-installed-1226.json) measured 167 frames to the card for Jay, 166 for Steve and 157 for Burns. Mario and Sunny took 18 each. Music accounted for 28, 27 and 26 missed input polls respectively for the three slowest entries. Profile their other initialization work separately. The user prioritized a stable picture over shortening these waits.

**380ABE94 is the current Downloads nightly.** It retains the stable picture during all 16 tested cold starts and reduces loading time from the first no-blink revision. The [installed checks](bgm-quick-delivery-1226.json) matched the private candidate for cold boot and sustained playback. Both sides of installation passed the patch guard. No Drive upload or GitHub release was made.

The second revision changes only 510 bytes in CHR493. The reader copies an entire literal run when it fits both the remaining fragment and the current cache. Otherwise it falls back to the single-byte reader. The [11,152 boundary cases](bgm-quick-boundaries-1226.json) cover carry, byte limits and both directory modes. [All 28 decoded images](bgm-quick-cpu-1226.json) matched the installed baseline hashes. The full remount resets the modified opcode and operands before every cold entry.

The [nine native comparisons](bgm-quick-lives-1226.json) preserved both screenshots and exit timing. Times are physical frames from confirmation to the observed lives screen, including normal screen setup.

| Character | Before visibility fix | First stable version | Current |
| --- | ---: | ---: | ---: |
| Alucard | 36 | 48 | 45 |
| Arthur | 37 | 44 | 41 |
| Jay McCray | 158 | 172 | 167 |
| Steve Hermann | 157 | 171 | 166 |
| Celeste Mario | 35 | 55 | 48 |
| GB Pit | 27 | 38 | 35 |
| Burns | 147 | 162 | 157 |
| Mini Mario | 35 | 40 | 39 |
| Sonic | 53 | 66 | 63 |

## First stable version, 2F3CBC9D

The old loader deliberately disabled rendering for a cold music change. Mesen measured 18 black frames for Alucard, 8 for Arthur and 106 for Sunny. All 16 cold routes were affected. See [the installed baseline](bgm-cold-native-1226.json).

## What changed

The visible loader keeps the current picture on screen while it reads up to 128 bytes each vblank. In BGM mode it changes only the background CHR group. The sprite page varies by hero, even when the last background page is always 7. It restores the upper selector, background page, control and zero menu scroll. NMI stays inhibited until the normal return. The machine is busy during this time, so a stable picture does not imply immediate input or immediate sound.

Hidden loads require both groups. The first private build 92CFD67E stalled on Jay when only the background group was selected. The first packet contained 494 wrong bytes out of 510. The revised 2F3CBC9D wrote both groups for hidden loads and matched all 510 bytes for all nine native launches. The old failed receipt remains in commit 74f939db.

## Lifetime and scope

This revision uses the same 128-byte reader cache in physical RAM4 at DF68 through DFE7 for a second, disjoint lifetime. This is a scoped extension of the [reset reader](visible-boot-splash-grant-1214.json) for the initialized, synchronous cold loader. No resident FIFO, stack buffer or additional RAM bank is allocated. The full bootstrap runs unchanged. The reset reader has retired before a normal browser or game call. The cache is not entered on a warm hit. Each refill writes all 128 bytes before reading any, and every new packet initializes its index before use. X is saved in the already stacked zero page, leaving DFE8 and the ungranted bytes above it alone. The score ending at DF68 is excluded. The original reader code, splash, CHR 743–755, RAM7, C108 and directory trailer remain intact. The C108 Jay/Steve input pulse is no longer called by this slower synchronous path.

The [reversible record](bgm-visible-records-1226.json) changes only PRG14 A3E5–A4DE and A4F6–A55E plus 510 bytes in the second half of CHR493. The synthetic CPU layout uses a placeholder cache address. Only the hash-bound integration maps the actual cache. The 16 decoded score groups matched all 28 output hashes in the [CPU test](bgm-layout-cpu-1226.json). The [public call test](bgm-private-call-1226.json) also returned the expected registers, bank map and saved zero page. These are initialized callers, excluding stale save states and arbitrary corrupted packets.

## Verification

The [candidate test](bgm-visible-qualification-1226.json) starts each cold group using controller input. It compares full screen hashes while loading and monitors visible scanline mask writes, visible PPU access, blank frames and sustained APU activity. Grant had no channel writes in the initial 32-frame sample and had 753 in the extended 240-frame sample. The other groups used 90-frame playback samples. Mask changes entirely inside vblank are ordinary NMI activity. The independent [navigation and repeat test](bgm-private-native-1226.json) includes warm replay, mixed input and Stop. This is NTSC Mesen evidence, not an audio quality or hardware certification.

The user chose to prioritize stable BGM rendering and accept extra entry time pending optimization. [Nine comparisons](bgm-private-lives-1226.json) matched both screenshot hashes and lives-to-stage timings. Additional frames from confirmation to lives were Alucard 12, Arthur 7, Jay 14, Steve 14, Celeste Mario 20, GB Pit 11, Burns 15, Mini Mario 5 and Sonic 13. Reducing this delay and restoring input cadence are still open. The earlier 121-frame Jay/Steve character stalls are a separate issue.
The exact Downloads file **2F3CBC9D** passed the same cold boot and 16 playback checks with matching observations. [Installed verification](bgm-visible-delivery-1226.json) records the pre/post sidecar checks. The tester upload remains deferred to the user.
