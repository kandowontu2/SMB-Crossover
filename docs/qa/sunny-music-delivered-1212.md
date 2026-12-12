# Sunny music delivered — December 12

The Downloads nightly and the existing public tester link now contain
`06f1730d748fb14b4ceb5b63b6904a93cddeffb9700880819273a2138d49f1f0`.
Sunny uses six themes from the supplied Super Sunny World ROM, played by its
original 6502 music engine. Every area and event slot is covered. Several event
slots deliberately reuse themes; this is not the entire original soundtrack.
Original scene names for the numbered source cues remain unverified.

The Music Test adds a SUNNY row. All fourteen choices on the final composite
matched 4,417 original driver calls, complete 242-byte source state, and
40,062 ordered register requests. Each choice advanced once per physical NMI
and passed thirty static menu-image checks. The combined build also passed the
default music choice on all 43 rows, with no reads of the retired E-bank data
tail. Peak measured menu NMI was 24,259 cycles.

Five private room starts exercised ground, water, underground, castle and sky
music with 64 gameplay updates per room and exact original-player replay.
These were direct room starts, not full traversals. Sky used the ordinary
entrance and timer bits. Lag counts were 0, 0, 32, 0 and 8 respectively; these
are measurements of this build, without a paired room baseline.

The actual Downloads launch repeated all fourteen music choices and the
ordinary 1-1 opening, which measured zero lag frames in 64 gameplay updates.
Both automatic-patch guards passed and installed bytes matched the tested
candidate. The public link was downloaded without authentication and matched
the same bytes. No backup ROM, release, patch asset, video or screenshot was
created.

The SFX browser lists nine common effects using the existing SMB3 Mario table.
Controller navigation, static pixels and register activity were checked, but
this does **not** establish that every effect is audible. Eight choices had
only seventeen APU writes, consistent with reset activity; the brick effect
had 58. The existing common-effect/Pit fallback needs a separate fidelity
check. No active gameplay SFX/music-overlap claim is made.

The shared native owner now remains active in victory mode 2 and Game Over
mode 3; title mode 0 remains on its existing route. This correction has finite
source/caller tests. The room tests do not claim a complete flagpole, Bowser or
Game Over controller sequence.

The cartridge still occupies 2 MiB and uses MMC5. Its header now requests
64 KiB WRAM. The music archive loads once during a roughly 3.25-second blank
cold boot; warm constructors take 102 cycles and perform no PPU data reads.
All 101 roster entries passed the earlier cache-only cold/warm opening census.
That census used the preceding cache prototype, not this final playback hash.
The final art allocation separately binds the normal initialized producer
domains and the inventory HUD latch repair. See the
[resource map](music-resource-map-1212.md).

Evidence: [delivery](sunny-music-delivery-1212.json),
[final Sunny choices](sunny-final-menu-1212.json),
[43-row check](sunny-all-menu-1212.json),
[room starts](sunny-rooms-native-1212.json),
[storage grant](sunny-storage-1212.json),
[shared download](shared-nightly-download-1212.json).

The live tracker now reads 63 completed, 3 partial, 33 not done and 2 requiring
source review. Celeste Mario remains not done: the original MMC5 pulse/DPCM
port is source-verified, but its asynchronous sample ranges conflict with
resident ROM code and have not been installed. DK source research is retained
as a separate unfinished port; it is not included in this nightly.
