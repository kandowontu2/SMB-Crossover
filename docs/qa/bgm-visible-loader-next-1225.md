# Next requirement: never blank the BGM screen

The user explicitly requires the screen to remain visible when starting **every** song, including Alucard and Arthur. This remains unfinished. Do not describe the BGM screen as fully fixed because its portraits are now correct.

Current installed nightly is **0B1A9F9F**. It fixes inherited direct-CHR interpretation in legacy portraits. Source checks cover all 75 routes and canonical indexed artwork. Native checks cover all 13 selectable reported rows after Mini Mario, before and after A; Mario/Mega Man also match clean reference frames pixel for pixel. The exact Downloads file passes the same 26 portrait observations and cold boot. The prior Options 29-byte toggle fix, cold-load OAM refresh, palette repair and Celeste audio ownership repair remain included.

Song-start blackouts are deliberate in the current blocking loaders. Alucard uses the legacy decoder route; Arthur uses the extended route. Both need coverage. Fetch/Refill and the inline LiteralFast path read `$2007`; Refills also change `$5127`, `$512B`, `$5130` and PPU addressing. Removing `$2001=0` or broadening the existing pulse gate would expose those reads and temporary mappings during visible rendering.

The next concrete source step is an **all-16-score, per-output-bank staging and overwrite ledger**, followed by an exact same-envelope staging/decoder/fallback layout. A visible transport must read compressed CHR data only during vblank and restore all hardware CHR, upper/last-set state and PPU scroll/t/w before visible rendering. Decoding staged CPU data can then proceed while genuine normal NMI keeps the existing menu visible. Stop the old audio owner before temporarily reusing its invalid output banks. Preserve full bootstrap copies/readbacks, final score/header publication and generic fallbacks.

Existing page-wait and in-place staging experiments do not grant this implementation: their admitted producer is Menu 2 Start scores 10/11, whereas the required producer is Mode 8 and includes all 16 score tags. The existing 414-byte controller drops generic routes. There is no assumed free helper space in EXT 464/466, AUX 24/25, SPLIT 19/22, source 510/512 or C108 119/206. Establish the typed producer and temporal overlay/layout proof before installation. No new bank is implied or granted by this note.

The original lives-screen goal is also unfinished: several character constructors still stall. Celeste's NES/EverDrive N8 Pro audio still needs the user's hardware listening retest. The stable Drive tester upload is deferred to the user; the last remotely verified build is A146, not a claim about its current contents.

All work must remain above the user's 20% usage floor; stop starting tasks at 22% remaining and reserve the rest for a verified delivery, source push and handoff. Shared Mesen queue must remain idle when handed back. No releases, patch assets, ROM backups, videos or capture forests.
