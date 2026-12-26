# Next requirement: never blank the BGM screen

**December 26 update** — [2F3CBC9D is installed and verified](bgm-visible-1226.md). All 16 tested BGM groups started with a stable picture. The next priority is reducing the longer waits. The notes below describe earlier builds.


The user explicitly requires the screen to remain visible when starting **every** song, including Alucard and Arthur. This remains unfinished. Do not describe the BGM screen as fully fixed because its portraits are now correct.

Current installed nightly is **0B1A9F9F**. It fixes inherited direct-CHR interpretation in legacy portraits. Source checks cover all 75 routes and canonical indexed artwork. Native checks cover all 13 selectable reported rows after Mini Mario, before and after A; Mario/Mega Man also match clean reference frames pixel for pixel. The exact Downloads file passes the same 26 portrait observations and cold boot. The prior Options 29-byte toggle fix, cold-load OAM refresh, palette repair and Celeste audio ownership repair remain included.

Song-start blackouts are deliberate in the current blocking loaders. Alucard uses the legacy decoder route; Arthur uses the extended route. Both need coverage. Fetch/Refill and the inline LiteralFast path read `$2007`; Refills also change `$5127`, `$512B`, `$5130` and PPU addressing. Removing `$2001=0` or broadening the existing pulse gate would expose those reads and temporary mappings during visible rendering.

The next concrete source step is an **all-16-score, per-output-bank staging and overwrite ledger**, followed by an exact same-envelope staging/decoder/fallback layout. A visible transport must read compressed CHR data only during vblank and restore all hardware CHR, upper/last-set state and PPU scroll/t/w before visible rendering. Decoding staged CPU data can then proceed while genuine normal NMI keeps the existing menu visible. Stop the old audio owner before temporarily reusing its invalid output banks. Preserve full bootstrap copies/readbacks, final score/header publication and generic fallbacks.

Existing page-wait and in-place staging experiments do not grant this implementation: their admitted producer is Menu 2 Start scores 10/11, whereas the required producer is Mode 8 and includes all 16 score tags. The existing 414-byte controller drops generic routes. There is no assumed free helper space in EXT 464/466, AUX 24/25, SPLIT 19/22, source 510/512 or C108 119/206. Establish the typed producer and temporal overlay/layout proof before installation. No new bank is implied or granted by this note.

The original lives-screen goal is also unfinished: several character constructors still stall. Celeste's NES/EverDrive N8 Pro audio still needs the user's hardware listening retest. The stable Drive tester upload is deferred to the user; the last remotely verified build is A146, not a claim about its current contents.

All work must remain above the user's 20% usage floor; stop starting tasks at 22% remaining and reserve the rest for a verified delivery, source push and handoff. Shared Mesen queue must remain idle when handed back. No releases, patch assets, ROM backups, videos or capture forests.

## Read-only staging inventory retained at the stop

This inventory reads current routing and retained receipts; it is not a new decode, overwrite test or allocation grant. Every listed output bank is the complete 8,192-byte output. Byte counts below are retained measurements and must be rebound to the installed inputs before a new transport is qualified.

| Tag | Owner | Decoder | Output WRAM | Retained compressed bytes per output |
| ---: | --- | --- | --- | --- |
| 0 | Sunny | Sentinel | 5 + 6 | Current lengths not established here |
| 1 | Contra Force quartet | Legacy byte-LZ | 5 + 6 | 5583 / 5083 |
| 2 | Mini Mario | Legacy byte-LZ | 5 | Not established |
| 3 | Grant | Legacy byte-LZ | 5 + 6 | 5801 / 4474 |
| 4 | Sypha | Legacy byte-LZ | 5 + 6 | 5801 / 3607 |
| 5 | Alucard | Legacy byte-LZ | 5 + 6 | 5801 / 4019 |
| 6 | Celeste Mario | Extended byte-LZ | 5 + 6 | Historical 4823 / 5471; rebind after 4D9 host change |
| 7 | Arthur | Extended byte-LZ | 5 | Not established |
| 8 | Getsu Fuma | Extended byte-LZ | 5 + 6 | 5118 / 3112 |
| 9 | Shinobi | Extended byte-LZ | 5 | 4301 |
| 10 | Jay | Extended byte-LZ | 5 + 6 | 5181 / 4284 |
| 11 | Steve | Extended byte-LZ | 5 + 6 | 2508 / 6157 |
| 12 | Mr. Gimmick | Extended byte-LZ | 5 + 6 | 5711 / 5225 |
| 13 | Sonic | Extended byte-LZ | 5 + 6 | 3351 / 3899 |
| 14 | Super Sonic | Extended byte-LZ | 5 + 6 | 3280 / 3899 |
| 15 | GB Pit | Extended byte-LZ | 5 | 5633 |

Retained analysis covers the 22 listed two-bank outputs individually with one-byte prefetch; strict no-prefetch fails at zero-gap first banks for tags 3/4/5/8/11. Single-bank overwrite proofs remain open. Sonic and Super Sonic's combined streams fit in one bank at 7250/7179 bytes; the other retained two-bank combined streams exceed one bank. A single-bank route does not lease RAM6.

Staging requires an invalid output and a stopped old audio owner. Sunny's sentinel reader needs its own closure; RAM7 retains its final Sunny bank14 and the shared Zelda tail. Preserve RAM4's Sunny resident code/public entry/decoder and live Zelda `$DC00..<$DF68`. The old Sunny v6 lengths 3118/3649 are obsolete. The boot cache at `$DF68..<$DFE8` is not a persistent FIFO lease. No all-16 mounted stager or funded generic fallback was produced in this inventory.
