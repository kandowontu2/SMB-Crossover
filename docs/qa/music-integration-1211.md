# Original music updates — December 11

The Downloads nightly is **`46a31512`**. Fighter, White Mage, Black Mage and
Thief now share the original NES **Final Fantasy** music driver and score.
All twelve area/event roles are mapped, including water, underground,
castle, Star, death and stage clear. Shared world sound effects still work.

The actual Downloads file passed all four character starts and the expanded
**41-entry Music Test**. Its controller and observation hashes exactly match
the private candidate. Each character start matched the original driver's
notes and all 100 source-state bytes. Music Test ran sustained playback with
30 static-screen checks per entry, without flickering or a stale gameplay
split. The ROM was replaced directly: no backup ROMs, captures or releases.
Automatic-patch checks are clear. Reopen the ROM and start fresh.

Source checks cover cue changes, all shared SFX queue bits, pause/resume,
silence, title/character changes and the four new Music Test rows. Independent
review passed 2,460 interrupt cases, 118 mapper publication states, and the
new name renderer's register, stack and interrupted-update checks.

The first private FF version added one Kirby lag frame. It was rejected.
The delivered version gives FF a separate transport entry and restores the
existing characters' hot paths. Six actual parent/candidate gameplay controls
have identical hardware audio and lag counts:

| Character | Lag NMIs per 64 gameplay updates, before → after |
| --- | ---: |
| Kirby | 14 → 14 |
| Mini Mario | 0 → 0 |
| Chip | 2 → 2 |
| SMB3 Mario | 4 → 4 |
| Rogue Dawn | 11 → 11 |
| Bass | 0 → 0 |

The four FF classes still have substantial gameplay lag: each measured 64
lag NMIs in this opening. Fighter's earlier baseline also measured 64.
This music delivery does not claim a full-stage clear, every powerup, or
lag-free gameplay. Existing character passes remain valid unless affected.

Earlier delivered music is retained: original SMB3 music/samples for all five
SMB3 identities, the original Kirby/Meta Knight driver and percussion,
Rescue Rangers music for Chip/Dale, and native SMB music for Mini Mario and
SMB1 Bowser. Kirby and Meta still carry the previously measured music cost
of 14/9 lag NMIs per 64 opening updates; SMB3 Mario/Luigi measure four and
Toad/Peach five. Further performance work remains.

The [101-identity inventory](character-music-gaps-1211.md) now lists **37 full
donor identities**, three partial Parodius soundtracks and version-specific
gaps. Darkwing's original driver has a tested layout that fits MMC5, and its
real host integration is underway. TMNT's original driver is prepared but
unmounted. No mapper, header, CHR or RAM-size expansion was needed for FF.

Evidence: [FF qualification](ff-music-qualified-1211.json),
[actual Downloads delivery](ff-music-delivery-1211.json),
[source host](ff-music-host-source-1211.json),
[independent review](ff-music-independent-review-1211.json),
[native openings](ff-music-openings-native-1211.json),
[Music Test](ff-music-menu-native-1211.json), and
[foreign gameplay controls](ff-music-controls-native-1211.json).
Earlier [Kirby/SMB3 qualification](kirby-smb3-qualified-1211.json) and
[delivery](kirby-smb3-delivery-1211.json) retain their exact recorded scopes,
including the water-theme sample and timing checks.
