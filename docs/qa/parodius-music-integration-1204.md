# Original Parodius themes on MMC5

The update adds the original ground themes for Octopus, TwinBee and Pentarou.
Other area and event selections retain their existing music. SMB3 and Chip/Dale
music ports remain separate, unfinished components.

The installed V5 nightly is `b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9`,
based on the delivered `b278486b` nightly. It retains mapper 5, the existing ROM
size, CHR graphics, and all four original fixed-bank aliases. Space comes from
moving one existing song and recompressing six with the unchanged decoder;
all 66 legacy streams retain their decoded content.

Validation:

- All three characters reach gameplay through the normal menus in Mesen,
  acquire their theme naturally, and reproduce the original ordered music
  events. Native DMC sample reads were observed.
- Actual Start pause/resume holds the decoder cursor and DAC output, then
  continues the correct next music frame. Each character has 53 compared
  playback frames across the opening and pause test.
- Source execution checks water/death fallback, ground-theme reacquisition,
  title exit, NMI register/stack preservation, and all 33 shared far-call bytes.
- The final mapped player passes 8,541 source frames and 30,233 ordered APU
  stores: each introduction plus two complete loops for all three heroes.
  Every history write and copy read remains inside `$7400..$7BFF`.
- Native Pentarou playback also passes 601 original music frames and observes
  7,809 DMC sample reads, beyond the rejected version's frame-400 failure.
  Vic Viper's shared dispatch retains his original Gradius path with zero
  sampled lag frames.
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

V4 then failed the complete mapped replay: two custom assembler immediates
compared against `$74` instead of `$7C`. History writes escaped their allocated
buffer, reaching `$8000` at Pentarou frame 400. The earlier flat-memory fixture
failed to trap those stores, so its pass was insufficient. V5 changes exactly
those two immediate bytes, retaining the lower-bound comparison at `$74`, and
passes the full replay with every history access trapped. The installed
parent's legacy decoder already used `$7C` correctly; it was unaffected.

Evidence:

- `parodius-music-v4-source-smoke-1204.json`
- `parodius-music-host-lifecycle-source-1204.json`
- `parodius-owner-tag-source-1204.json`
- `parodius-ram0-publishers-source-1204.json`
- `parodius-music-native-openings-1204.json`
- `parodius-music-native-pause-1204.json`
- `parodius-music-native-controls-1204.json`
- `parodius-music-v5-mapped-replay-1204.json`
- `parodius-music-v5-host-lifecycle-1204.json`
- `parodius-music-v5-native-private-1204.json`
- `parodius-music-v5-native-extended-1204.json`
- `parodius-viper-v5-native-1204.json`
- `parodius-music-nightly-delivery-1204.json`

Downloads was replaced directly and all three actual-path opening/pause
replays match their private result and script hashes exactly. The first
installation attempt rolled back because Windows text output changed script
newlines, despite an identical gameplay receipt; writing exact controller bytes
resolved that check. Pre/post/final patch guards are clear and installed/shared
ROM bytes match. Final delivery receipt SHA: `9835e3f1`.

No releases, patch uploads, backup ROMs, videos or capture sequences were
created. Build storage is back to 2,931,531,805 bytes and 19,997 files; the shared
native queue contains only its ROM and controller. Full-stage, all-powerup,
visual and universal lag-free qualification remain outside this music update.
