# Original Parodius themes on MMC5

The update adds the original ground themes for Octopus, TwinBee and Pentarou.
Other area and event selections retain their existing music. SMB3 and Chip/Dale
music ports remain separate, unfinished components.

**V4 is rejected and must not be installed.** The final mapped whole-theme
replay found a real history-buffer wrap bug at Pentarou frame 400. Two custom
assembler immediates compared against `$74` instead of `$7C`; writes eventually
escaped RAM to `$8000`. The early permissive player fixture did not trap those
writes, so its whole-song pass is insufficient. A separate V5 recipe must fix
both comparisons and pass the mapped replay with out-of-range stores trapped.
Downloads remains b278.

The candidate is `faa184547b3ada51d1209bb071a61f2a57ca872da1ecd81d3963d3b171018b5a`,
based on the delivered `b278486b` nightly. It retains mapper 5, the existing ROM
size, CHR graphics, and all four original fixed-bank aliases. Space comes from
moving one existing song and recompressing six with the unchanged decoder;
all 66 legacy streams retain their decoded content.

Verified so far:

- All three characters reach gameplay through the normal menus in Mesen,
  acquire their theme naturally, and reproduce the original ordered music
  events. Native DMC sample reads were observed.
- Actual Start pause/resume holds the decoder cursor and DAC output, then
  continues the correct next music frame. Each character has 53 compared
  playback frames across the opening and pause test.
- Source execution checks water/death fallback, ground-theme reacquisition,
  title exit, NMI register/stack preservation, and all 33 shared far-call bytes.
- Mario, Bass and Ryu pass existing-music opening controls with zero sampled
  lag frames. Octopus/TwinBee also have zero over 32 measured updates; Pentarou
  has one, versus zero with its previous placeholder. This is not a lag-free
  or full-stage claim.

Independent reviews found no concrete interrupt or registered-caller blocker.
The unchanged IRQ handler neither remaps PRG nor reads the mutable far-call
operands. The new status transport restores the original logical A mapping
and the genuine `$9D:A572` hardware caller. The fixed `$ECF3` status call is
excluded by the actual family branches while the new F0 owner is active;
fallback restores the original E bank before entering those drivers.
SoundTest's virtual character path re-enters the universal guard first.
These conclusions assume initialized registered APIs, valid stack frames and
non-nested NMI; fabricated owner tags and arbitrary direct driver calls are
outside the existing source contract.

Earlier genuine integration failures are preserved: the first reset hook
restored the wrong physical bank, its successor corrupted shared far-call
operands, and the third version initially read an unmapped compressed stream.
The fourth version fixes all three. Two native controller mistakes are also
retained: empty Lua tables serialize as `{}`, and the original pause input
debounce lasts 43 completed updates.

Evidence:

- `parodius-music-v4-source-smoke-1204.json`
- `parodius-music-host-lifecycle-source-1204.json`
- `parodius-owner-tag-source-1204.json`
- `parodius-ram0-publishers-source-1204.json`
- `parodius-music-native-openings-1204.json`
- `parodius-music-native-pause-1204.json`
- `parodius-music-native-controls-1204.json`

Delivery requires the final mapped whole-theme replay and a byte-verified
Downloads launch check. Until those pass, the installed nightly stays b278.
No releases, patch uploads, backup ROMs, videos or capture sequences are created.
