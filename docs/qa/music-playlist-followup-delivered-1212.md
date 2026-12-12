# Sunny and Rescue Rangers music update

The installed and publicly shared nightly is now
`efe9fce7ccf829d76af42cab42ed9e58e0b2a34596bfbb4b466581e9fe97dee7`.

Sunny now loads ten complete original source tracks, retaining all three score
banks. Death uses original bank 14/index 2 and Game Over uses bank 14/index 3.
The supplied original ROM was observed through repeated natural life losses,
terminal loss, and a full timer expiration. The actual low-time behavior keeps
the song and lowers its speed value from 4 to 3. The port uses that same
original signed speed-adjustment routine. In the crossover, low time restarts
the current room's song before accelerating it; playback phase is not retained.
The Music Test uses the ground song for its low-time choice. Victory and Star
assignments still include documented adaptations.

Chip and Dale now have different tracks for the four main area types. The
new playlists use the previously unused Zone A/C/E, Zone G and Zone F/H/I
themes. Castle completion uses the original Ending track. Bonus, intro,
invincibility, death and Game Over cues remain shared where appropriate.
All source data was already present; only 195 code/table bytes changed.

Actual Downloads verification covered Sunny's fourteen Music Test choices,
the default choice on all 43 rows, all fourteen choices for each Rescue
Rangers character, and cold 1-1 openings for Sunny, Chip and Dale. Every
observed Sunny and Chip/Dale driver call matched its original source state
and ordered sound-register requests. Chip and Dale each matched 4,382 calls
in their Music Test runs. Menu images stayed stable. The openings measured
0, 0 and 2 lag frames respectively over 64 gameplay updates.

Four additional private Sunny room starts covered water, underground, castle
and sky. These were direct starts, not traversals. A preceding three-bank
candidate passed all 101 cold/warm roster openings with no foreign reads of
the archive or foreign writes into WRAM banks 4 through 7. The final update
keeps that storage layout and changes Sunny's area selector and Chip/Dale's
existing code only; the 101-case census is not claimed at the final hash.

The lossless archive occupies 13,243 of its 13,312 reserved bytes and retains
complete score banks 12, 11 and 14. Its last decode safely shares RAM7 input
and output. The real decoder and all 13,824 area-selector cases passed;
65,536 original tempo-setter cases matched. The cold-cache cookie is
`53 59 0A 03`. No additional cartridge size or mapper change was needed.

The same tester URL was updated using Drive's version replacement. An
unauthenticated download matched the Downloads ROM exactly. Patch guards
passed, no backup ROM or release was created, and the emulator queue is idle.

Evidence: [delivery](music-playlist-followup-delivery-1212.json),
[native checks](music-playlist-followup-native-1212.json),
[source composition](music-playlist-followup-1212.json),
[fresh source recovery](music-playlist-parent-recovery-1212.json),
[original timer](sunny-source-timer-1212.json),
[area/hurry source checks](sunny-events-hurry-area-1212.json),
[Chip/Dale source checks](chip-varied-music-1212.json).

TMNT's four unused tracks are not in this delivery. Three have candidate
placements needing a separate allocation and playback qualification. The
fourth still collides with twelve packed bytes. DK's complete source player
relocation is also retained as a source-only prototype. Celeste's full MMC5
player still needs a safe solution for its asynchronous DPCM sample ranges.
