# Original music updates — December 11

The Downloads nightly is **`c3baa9a4`**. Darkwing Duck now uses his original
NES music driver and complete score, with all twelve area/event roles mapped.
His actual Downloads start and the 41-entry Music Test exactly match the
private candidate. Eight other-character gameplay controls retain their
hardware audio and lag counts. [Qualification](darkwing-music-qualified-1211.json)
and [actual delivery](darkwing-music-delivery-1211.json) record the scope.

Darkwing still measures **20 lag NMIs per 64 opening updates**, compared with
zero using his previous DuckTales music. The first uninstalled prototype
measured 37, then 27 after faster ROM reads. The delivered version also uses
proven direct readers and a smaller temporary register loan. More performance
work remains; this is a usable original-music update, not a lag-free claim.
Source checks cover all roles/SFX/lifecycle, 512 all-flag bridge pairs, 280
Main interruption cases and 1,934 changed-domain IRQ vectors. They explicitly
exclude recursive music NMIs. The final menu test stayed static and advanced
one audio tick per physical frame for every entry.

Fighter, White Mage, Black Mage and Thief share the original NES
**Final Fantasy** music driver and score, delivered in parent `46a31512`.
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

The [101-identity inventory](character-music-gaps-1211.md) now lists **36 full
donor identities**, three partial Parodius soundtracks and version-specific
gaps. Ninja Gaiden's replacement driver is being integrated to reclaim space
for the remaining music while preserving Ryu and every shared consumer.
TMNT's original driver is prepared but unmounted. No mapper, header, CHR or
RAM-size expansion was needed for these deliveries.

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
