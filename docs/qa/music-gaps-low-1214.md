# Static CHR gap screen: pages 0–420

`tools/audit/music_gaps_low_1214.py` screens the installed `6074f145` image
using `music_gaps_1214.gaps` and the occupied pages in `music-five-1214.json`.
It identifies **39 suffixes totaling 8,960 bytes**. Reserving four bytes per
suffix for linked-reader metadata leaves **8,804 bytes**, exceeding 8 KiB.
No interior gap survives the owner exclusions and record checks.

All ranges below have the exclusive end **1024**; notation is `page:start`.

| Bound owner | Physical pages and byte starts |
| --- | --- |
| Bill | 23:960, 31:960, 34:768 |
| Link | 42:832 |
| Simon | 44:960, 45:960, 123:928 |
| Bass special bodies | 78:704, 79:384, 158:832, 161:768, 164:896 |
| Lance | 82:928, 83:896, 84:928, 85:928, 88:800 |
| Scrooge | 114:800, 115:832, 116:672 |
| Mega Man special bodies | 118:832, 119:256 |
| Sophia | 121:768, 150:896, 151:928, 152:928, 153:960, 154:832 |
| Pit | 127:960 |
| Rygar | 131:704 |
| Luigi | 134:704 |
| Bass ordinary/hurt | 135:896, 138:864, 139:928, 140:800, 141:832, 245:544 |
| Ryu | 149:352 |
| Darkwing projectile window 5 | 303:256 |

The helper binds all thirteen generated owners' installed bank arrays and
four pointer planes, then resolves every variant/facing record and compares
its literal bytes to current source. No owner table fails binding. Every
referenced 8x16 tile counts as owned, including transparent tiles. The helper
also includes all ordinary weapon/chain table targets, Lance's shared Bill
gun tiles and the independent white injury overlays. All seven installed
legacy map mirrors match, and every logical alias of each selected legacy
page occurs in the bound owner corpus.

Darkwing is checked separately: all sixty projectile records bind to their
installed PRG68 pointers. Window 5 uses only pairs 0–7, ending at byte 256.
The literal physical-page-303 publisher at file offset 552023 is checked,
and the complete page matches source `darkwing.chr` page 27.

The screen excludes both Mega Man/special-weapon repack pools, every page
already used by the five-track candidate, common native pages 0–21, Giant/
special/HUD pages 168–243, Samus death/music pages, the old Zelda II repack,
known transparent-fetch hazards and unknown executable page 255. Other
unbound private owners are not counted.

`music-gaps-low-1214.json` contains exact `[page,start,end]` ranges, table
bindings, source hashes, page hashes, overlays and exclusions. This is a
static candidate qualification, not an allocation or complete runtime
publisher/PPU proof. No ROM, emulator, capture or source art was changed.
