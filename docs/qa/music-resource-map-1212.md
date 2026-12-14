# Expanded MMC5 music resource reservations — December 12

## December 13 Mega Man 3, Proto Man and Prince

From parent 035fc60a, Mega Man and Proto Man use the same PRG64
driver. PRG12 $D455 selects it. The directory reader at PRG64 $A0EF
checks the original null entries before reading the expanded directory.
Keep its guard at $AA39 and preserve the logical owner at $73DD.
The source comparison observed at most 85 more cycles per call and
two extra stack bytes. The verified player requests and output hashes
are recorded in mm3-controls-1213.json.

Prince occupies PRG11 $A000..<$B349 with its playback adapter at
$B400..<$B500. Preserve the intervening manual platform helper
$B378..<$B400, including its existing entry addresses. PRG16 $DF05
and PRG114 $DE97 hold the eight-byte Prince and Thomas bridges.
The dispatcher starts at PRG50 $C118. Its upper roster entry is
$C137. PRG14 $A140 selects a bridge after identifying the character.

The seven original cues are numbered 0–6. Zero plays music. The stop
request is $80. The bonus room switches from cue 3 to cue 5 when the
fanfare ends. Other uses of the same fanfare finish normally. The
selector uses $6FC5, just beyond the private music state.

## December 13 Metroid consolidation and Bubble Bobble

Build a1609d86 consolidates Metroid audio onto PRG17. All seven E-bank
copies now select that physical bank while preserving the logical music
IDs. The new score views occupy $A000..<$A22B and $A300..<$A48B.
The page-aligned start keeps read timing unchanged. Header rows 4 and 7
point into the relocated views. Do not reclaim the upper half of PRG17.
The two formerly duplicated player windows yielded 7,242 bytes net before
installing Bubble Bobble. See metroid-merge-1213.json and bb-controls-1213.json.

Bub and Bob share ID 39. Bit 7 of $5FE8 selects the alternate. PRG15
$B000..<$B096 holds the host, followed by the player through $BFEE.
PRG18 $DFA0..<$E000 also holds the bridge, cue table and replay check
for finite area tracks 29 and 30. Keep PRG14 $A140..<$A180 for dispatch.
The Music Test positions are 57 and 58. The supplied ROM uses seven cues,
so the two playlists reuse the same five area themes in different orders.

## December 13 Metal Storm layout

The next mount uses PRG16 $D000..<$DF05 and $DF3C..<$E000. The lower
half still belongs to Battletoads. Raw ID 35 enters through PRG14 $A140.
PRG50 $C118..<$C155 contains the dispatcher. The original ID 15 branch
at $C4C6 stays intact, with a jump at $C4CA. Only 21, 33, 35 and 39
enter the new family dispatch. Music Test position 59 uses the five
normal stage themes, with four more songs adapted to game events.

## December 13 River City Ransom and Battletoads candidate

The parent is 797bde6e. The two Metroid checks apply to that parent,
including normal initialized music and effects. They exclude corrupted
pointers and savestates from other builds. See metroid-reclaim-1213.json,
metroid-low-1213.json and samus-monitor-1213.json. PRG17 remains unchanged.

* PRG50 $C4B4 goes to $C13C..<$C155. Raw 21 selects Alex or Ryan
  through $5FED. Raw 33 selects Rash or Zitz through bit 5 of $5FE8.
  Other entries resume at $C4B7 with the original ID in A.
* PRG14 $A000..<$C000 and PRG18 $C000..<$E000 hold River City Ransom.
  The source score begins at $A2B6, spans both windows and ends at
  $D800. The event assignments are adaptations. Alex uses 2/7/4/6/8
  and Ryan uses 5/3/1/10/11. The two rows share a single driver.
* PRG15 $A000..<$B000 and PRG16 $C000..<$D000 hold Battletoads.
  Leave the upper half of each bank intact for Metroid. Both toads
  share one driver with ten non-PCM songs. Rash uses 3/13/4/11/1 and
  Zitz uses 17/1/19/15/13. Continue and Intermission serve as event music.
* Both engines use the guest audio overlay starting at $6F3D. They
  cannot run simultaneously. Installed Music Test rows 1–52 retain
  their order. The candidate adds Alex, Ryan, Rash and Zitz in that order.

## December 13 Thomas and packed Music Test metadata

On 797bde6e use component_music_menu_packed_1213 for all future appends.
Keep its accessor at $AD74..<$AD80 and the Ice data immediately after it.
The 51 previous Music Test rows matched the parent for register writes,
ticks, menu pixels and the first and last SFX labels. The menu capacity
exercise used synthetic rows with shared SFX profiles. Check the actual
data end after each addition.

The shared streams in [319504,345865) and [917520,941884) are now
consecutive within each span, in their previous order. Re-read bank 38's
three descriptor columns before locating any of them. Bank 42 holds the
Kung Fu core at $A324..<$A642 and host at $A642. Bank 114 contains
the score at $DB9D..<$DE82 and the two selection tables at $DE82..<$DE97.
C50 $C4C6 redirects to $C118 for the raw 10 alternate check.
Thomas requires ($5FE5 AND $44) equal to $40. Other variants return to
the legacy dispatcher. The adapter supports music only. Short intros
lead into the main theme. No sampled voice channel is enabled.

## December 13 Excitebike and shared stream change

On 826a467f, bank 38 $CB65 is 2. The match length is the five-bit
field plus two, or the next byte plus two when the field is zero.
The change covers all 52 retained streams. The original 2 KiB history
and flags stay intact. The CPU check decoded 492,660 bytes. See
music-bias-1213.json for original offsets and replacement lengths.
The 15 streams in file offsets [423260,472922) now start at 423260 and
run consecutively in their old order. Follow the live pointer table at
C38 $C0FC for current offsets. Other live roots stay fixed. Record 44
uses optimal parsing to stay within its old span. Rebuild the Ice parent
with install_excite_music_1213.inverse and the delivery journal.

The old whole-bank hashes for 100, 101 and 115 no longer apply. The
installer checks the complete Chip source payload ranges, entry, host,
and relocated code against the original component instead. The Mesen
comparison covered the first 50 menu entries for the opening preview
only. It checked register sequence, ticks and menu pixels.

Bank 47 $DFD1..<$E000 handles the shared dispatch for DK Jr, the Ice
Climbers and Excitebike. Bank 57 holds the Excitebike host at $B0A8,
core at $B180..<$B47E and score at $B480..<$B696. Preserve the Rygar
auxiliary data starting at $B74C. Row 51 uses raw 37. Two short cues
lead into longer looping selections. This release still uses the
six-bit text menu. The separate packed metadata proof predates row 51.

## December 13 Ice Climber and Music Test

The Ice build on parent 91c643aa uses Popo and Nana rows 49 and 50.
Both use raw ID 20 and variant $5FEC. The adapter selects stage music,
title loop, mountain preview, title introduction and mountain completion
for the five area roles. The original title intro leads to the same title
loop. Preview and completion are short cues. Death and game over use the
game's original sound queues. No claim is made for unrelated action effects.

Keep bank 99 $AD80..<$AEC0 intact when rebuilding the six-bit text menu.
On a change of music owner C48 copies this 320-byte area to $6F60..<$70A0.
It contains 319 live bytes, including one header overread from the original.
The 28 bytes $6F3D..<$6F59 contain the driver's state and private DAC value.
The program uses half-open intervals in the following physical banks.

| Bank | CPU range | Use |
| --- | --- | --- |
| C50 | $C4B7..<$C4BB | Route raw IDs 20 and above through the common gate |
| C47 | $DFD5..<$DFD8 and $DFE8..<$DFFA | Select the ice host or retain the fallback |
| C48 | $C2C1..<$C385 | Host in the unused FF score span |
| A50 | $AAA1..<$AC73 | Ice code and tables |
| C49 | $D661..<$D89C and $DED4..<$DFFE | Ice code, score and exit |

See ice-component-1213.json for original CPU comparisons and
music-menu-text-1213.json for the 48-row parent menu regression.
The simulated menu capacity in that test predates the $AD80 reservation.
Use the packed menu reader when appending rows and check the data end
before restoring the reserved bytes. The driver depends on that copy.

## December 13 joint cache update for Zelda II

On 91c643aa the loader decodes Sunny first, then three Zelda II records.
Keep Sunny pages 743–755 intact. The new archive uses 5,569 bytes across
pages 519, 523, 667, 735, 846 and 933 after remapping blank tile consumers.
Cookie $53,$59,$0B,$03 supersedes $53,$59,$0A,$03. Reboot from power on.
WRAM 7 now shares its score tail after the Sunny decode. Preserve the
Sunny prefix through offset $10B7. WRAM 4's first new record occupies
$C56B..<$CD0B including the host at $AC8F in the A window. Leave the
12 bytes before $CD17 clear. Bank 26 dispatches Link variants at $DC00..<$DC55.
See zelda2-archive-1213.json for the cold decoder and zelda2-delivery-1213.json
for the installed checks and inverse journal.

Music Test row 48 uses source tracks 2, 4, 14, 12, 7, 5, 15, 24, 24, 6,
17, 24, 6 and 15. The final composer swaps the ground and intro assignments
from the buffered component test. All five area openings had distinct pitch
traces. Mesen checked all 14 installed previews and the openings for both
Links and Sunny. Nine additional candidate openings checked isolation.
These checks cover starts and previews only.

Root granted the following storage for the Sunny joint-music integration on
parent `4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9`.
The grant binds candidate
`06f1730d748fb14b4ceb5b63b6904a93cddeffb9700880819273a2138d49f1f0`.
It reserves storage; root separately owns final playback tests and delivery.

The final three-bank hurry-area and Chip/Dale playlist revision binds candidate
`efe9fce7ccf829d76af42cab42ed9e58e0b2a34596bfbb4b466581e9fe97dee7` over
that `06f1730d` image. It uses the same reserved CHR/PRG/WRAM extents and retains
complete original score banks 12, 11 and 14. Its source component and cold
decode proof pass; root owns the final native qualification and installation.

All CPU address intervals below are half-open. CHR page numbers are physical
1 KiB pages; WRAM and PRG bank numbers are physical 8 KiB banks.

| Resource | Reserved interval | Owner and constraint |
| --- | --- | --- |
| CHR ROM | Pages 743-755, 13,312 bytes | Joint music archive. The final revision uses 13,243 bytes; all remaining 69 bytes remain reserved. The initial two-bank grant used 10,792 bytes. |
| CHR ROM | Pages 740–742 | Retained live Celeste body art. The archive grant excludes these pages. |
| WRAM | Bank 4 | Sunny native code, dispatcher and cold kernel. The 302-byte host occupies `$C43D..<$C56B`, including the current-area hurry selector. |
| WRAM | Bank 5 | Decoded original Sunny score bank 12. |
| WRAM | Bank 6 | Decoded original Sunny score bank 11. |
| WRAM | Bank 7 | Retained complete original Sunny score bank 14 after cold loading. Also serves as cold compressed-input scratch before the final decode. |
| WRAM | Banks 0–3 | Existing owners unchanged; this grant does not reclaim them. |
| PRG 62 | `$A0D3..<$A154`, 129 bytes | Compact CHR publisher with exact physical mappings; no global blank-page alias rewrite. |
| PRG 62 | `$A154..<$A275`, 289 bytes | Sunny cold/warm constructor, funded by the compact publisher. Treat the whole interval as reserved. |
| E PRG 110 | `$FD52..<$FD80`, 46 bytes | Sunny joint bridge and late-play tail. |
| E PRG 110 | `$FD41..<$FD52`, 17 bytes | Retained preceding TMNT bridge; excluded from the Sunny allocation. All other prior TMNT resources retain their owners. |

The NES 2.0 WRAM header byte at file offset 10 changes from `$09` to `$0A`,
selecting 65,536 volatile WRAM bytes. This is a 64 KiB configuration, with no
128 KiB assumption. The archive payload SHA-256 is
`be4b5f53f5ed854a8ee2a24a5de7eaddf9ccd5ddd7bb56822f255a4651e086c0`.
The original full Celeste source asset remains a reference, not permission to
overwrite the newly reserved archive pages during art regeneration.

For the three-bank revision, the cold kernel occupies 357 bytes at `$D900`;
compressed payload starts within the first archive page at byte offset 613,
using space after the kernel/directory rather than padding to the next page.
Bank 14's 2,793 compressed bytes stage at CPU `$7517..<$8000`, physical RAM7
offset `$1517..<$2000`. The final output maps the same physical bank at
`$A000..<$C000`. The actual isolated kernel/decoder proof checks this alias:
all compressed input bytes are read, no write hits unread input, and all three
complete 8 KiB score banks match the supplied source. Cold/warm cookie checks
and publication must both use `$53,$59,$0A,$03`; the old two-bank cookie was
`$53,$59,$06,$01`. This is cold-load behavior, not a playback or interrupt proof.

The final Sunny source wrapper is `tools/audit/compose_sunny_events_hurry_area_1212.py`,
SHA-256 `2ff733236243b1b9529200f946b0c7a5c998561579de2701bbe51e065cb24fe6`.
Its bounded source receipt is `build/sunny-events-hurry-area-1212/receipt.json`,
SHA-256 `26037656907775aa905c6c3c85bc6797e8d4d166a90239f64f6948c52a341120`.
`tools/audit/compose_music_playlist_followup_1212.py` composes this with the
disjoint Chip/Dale journal. Hurry restarts the current area's song through
Init/Play before applying the faithful native speed decrement; playback phase
is not retained. Music Test uses the ground song for hurry.
The full reserved extents and existing HUD repair requirement remain in force.

The grant requires the native inventory HUD upper-latch repair in
`tools/audit/component_hud_chr_upper_reset_1212.py`. It closes the legacy
font-low 236–243 plus stale upper-2 combination that could otherwise select
physical pages 748–755. No global six-blank-page alias allocation was granted.

The safety scope is current normal initialized roster producers and their
typed private-frame/FarCall contracts. Evidence covers all 26 Celeste poses on
both faces, 48 current writer boundaries, 54 current table bindings, typed
constructors and paired restores, plus 101 actual cold openings with no
foreign reads of the archive tail or foreign writes into the new WRAM banks.
This does not promise arbitrary corrupted low/high tuples, detached callbacks,
malformed descriptors or old-savestate compatibility.

The authoritative grant is
[sunny-storage-1212.json](sunny-storage-1212.json),
SHA-256 `50af0f38587143b3c3e210cdd67a74f9ea5deb0ea1d0d0de83d4913833de6532`.
Its exact evidence hashes are:

| Receipt | SHA-256 |
| --- | --- |
| `celeste-chr-tail-current-1212` | `b0f5609dbcdd22b0836d3e3bb4410d6efc95810576b57bcff71e8bfe592c43c0` |
| `celeste-chr-tail-leases-current-1212` | `1845e3ca905143abc76f4832f9f217845ddcc4cfed555059513f9a80e90bc603` |
| `hud-chr-upper-reset-1212` | `a5f214e8f81964666e123a35c02519d82629267cf4ee0749518d814f857bc7bc` |
| `sunny-cache-roster-1212` | `976d5bc98767662d3b2c6005ec1014763372640d0c4a80a7658bd4730939a8b3` |

## Karnov, December 14

Row 61 uses native loops 28, 30 and 34. The five room assignments are 28,
30, 34, 30 and 34. Event slots reuse music. Raw 34 goes through PRG50
$C118, PRG14 $A140 and PRG114 $DE97. The latter shares dispatch with Thomas.
PRG17 holds the host at $A22B, directory and masks at $A2A9..<$A2F9
and core at $A48B..<$AFF8. Keep PRG114 $DEAC..<$DF1D mapped for the
pointer translator and filtered writes. Initialize once on request and
defer parsing until the next frame. Do not reset the player twice on entry.
Private RAM spans $6F3D..<$7054. The 52,032 paired ticks cover three
loops and transitions. Mesen checks cover room openings, not full levels.
Alternate room indexes 1 and 2 kept X=40 under both builds.

## December 14 Contra Force

Rows 62–65 share five distinct area requests and adapted events. Physical CHR pages 308–318 now hold the compressed music after the Zelda II pose repack. Keep pages 319–320 for the poses. A14 $A2EC through $A77A contains the reader and hooks called from bank 66. Preserve the routing edits in banks 50, 70, 99 and 102, including $BE56 through $BE5F in 102. E110 $F940 through $FC7F holds DPCM samples. Do not overlay the earlier private Ryu trial.

The $DFF0 cache tag switches between $43 for Contra Force and $53 for Sunny. Switching families reloads WRAM with rendering off. The Sunny source archive stays intact. Mesen matched 1,500 audio writes after the first nonzero pitch write on both repeat and restore. See cf-switch-1214.json and cf-delivery-1214.json. Tests covered room openings, not entire levels.

## December 14 Mini Mario

Music Test row 66 uses eleven Game Boy tracker arrangements adapted for NES pulse, triangle and noise. The percussion and envelopes approximate the original. The installed cue table reuses the star track for bonus, with repeated clear and game-over events. The five openings and 14 selections passed, along with a 65-row comparison and three-family reload test. No full-level or waveform equivalence claim.

Physical CHR 110 contains all 24 Samus death pieces. CHR 111 through 113 now store Mini music. Samus draws from PRG10 and PRG13 were repacked together. The 43 Mesen frame hashes matched after first enemy contact. The WRAM4 tag $4D selects Mini in WRAM5 at $C000, with state at $DF00. Preserve PRG14 through $A77A, the PRG50 owner list and the PRG63, 66, 99 and 102 dispatch changes. See mini-samus-1214.json, mini-switch-1214.json and mini-delivery-1214.json.

## December 14 Castlevania III

Music Test rows 11 through 13 use a shared player in WRAM5 and distinct score sets in WRAM6. The five area requests for Grant, Sypha and Alucard are unique across the three sets. Bonus and event slots reuse cues. Preserve physical CHR 460 through 475 for the repacked poses and 476 through 493 for the 17,901-byte archive. Leave the 531-byte tail reserved.

PRG14 $A2EC through $A57E hosts the shared loader. PRG66 dispatches to it for game and browser. Cache tags $31, $32 and $33 select the three sets. Preserve the PRG28 wrapper hooks and PRG83 and PRG85 pose records. E125 percussion starts at $F880, $F8C0 and $F9C0. Bass retains his full E127 sample.

Mesen verified all 42 music selections, 15 room openings and three B-button attacks. The 66-row comparison aligns Sunny at the first nonzero pitch because it reloads after CV3. The three installed openings matched the private tests. Full levels and hardware playback remain untested. See cv3-delivery-1214.json and cv3-regression-1214.json.

### Celeste Mario, December 14

Nightly 87bf42bb adds Music Test row 67. The original Karmic player uses two MMC5 pulses, both NES pulses, triangle, noise and seven shortened DPCM attacks. Failure also covers Game Over. The low-time cue returns to the area theme after 48 ticks. This is an adaptation. The original sampled voice is absent.

Cache tag $5A loads the score into WRAM5 and player into WRAM6. WRAM4 $DC00 through $DDFF receives the loader extension from CHR493 offset 512. The 10,212-byte stream occupies part of the 10,528 bytes listed in audit_celeste_tails_1214.STARTS. Protect these suffixes when changing art. Darkwing 300 and Excitebike 733 are excluded. The 101-character read check covers selection and opening only.

PRG 5 hosts the vanilla hook. Bank 63 checks the active owner before entering the shared return path. Keep the return instruction aligned in all seven E mirrors, including Pit 43. E125 $F6C0 through $F87F holds the new kit before CV3 percussion. Preserve Bass in E127. The menu uses a shared bit in the address and value indices. See component_music_menu_packed_1213.py.

Mesen covered five room openings, all 14 menu cues, effect-first and mixed player switches, plus 66 prior rows. CPU tests covered paused playback, variant isolation and SFX ownership. Downloads 1-1 matched the tested opening. No full-level or hardware qualification. See celeste-delivery-1214.json and celeste-regression-1214.json.

### Arthur, December 14

Music Test row 68 uses raw character 32 and tag $47. Horizontal sprite
reflection freed 3,680 bytes from CHR page 421 offset 416 through page 424.
Arthur occupies 3,388 bytes. Keep the remaining 292 bytes reserved.
The shared loader uses 619 bytes at A14 $A2EC and 459 bytes in the extension
on CHR 493 offset 512. The extension runs in WRAM4 at $DC00.
WRAM5 holds the player at $C380 through $D6FD and state at $DF80 through $DFCF.
PRG50 adds owner 32 at $C14F. PRG102 $BE56 through $BE5F handles keepalive.

The five area choices use cues 2, 4, 3, 5 and 13. Event cues are adapted.
The delivery receipt covers the installed 1-1 opening, candidate room openings,
Music Test and comparison against the previous 67 rows.

### Loader options for the next soundtrack

The installed Arthur nightly still uses the 459-byte extension. The shared
decoder in shared_decode_music_1214.py takes 394 bytes with the original
page table. The more flexible scatter_music_1214.py version takes 400 bytes
and accepts any 32-byte aligned start in a 1 KiB page. That leaves 112 bytes
for more descriptors and dispatch code. Each additional page costs two bytes.

Reassemble and install both HOOK and EXT together. Internal jump targets move.
The split reader patches four JSR operands in WRAM4 on each split cold load.
Every non-Sunny cold load must reload the extension before dispatch.
Keep the Sunny restore path separate.

The CPU tests in shared-decode-1214.json and scatter-1214.json compare ten
transitions against the installed loader. They cover all eight cache tags.
The synthetic boundary test does not grant ownership of any graphics page.
Check live tile references, including transparent tiles, before assigning
storage. Run the emulator tests on the resulting combined build.

### Indexed loader, December 14

The indexed loader replaces Arthur's skip loop with a direct page offset.
It also supports nine additional one-bank or two-bank streams in the CPU
fixture. With four descriptors per extra stream the hook uses 592 of 660
bytes and the extension uses 494 of 512. The synthetic pages are test data
only. No space for scores is granted by this result.

Use run_indexed_loader_1214.build on the Arthur nightly for the eight real
sets. Its private candidate ad0bf96d matched all 68 installed Music Test
rows in Mesen for the measured playback window and label checks. See
indexed-menu-1214.json and indexed-loader-1214.json. The nine new stream
indexes still need real scores, allocation and character dispatch. Keep
the installed nightly at 9b40ce93 until a character update is ready.

### Candidate suffixes on 9b40ce93

The 101 roster openings in music-tails-1214.json recorded reads beyond
the visible art on pages 21, 43, 433, 512, 687, 729 and 733. Exclude those
pages. Also exclude page 300 for transparent Darkwing tiles, 511 for the
Thomas loader, 636 for the WWF executable template and 679 for a River City
record mismatch. Page 318 remains part of the Contra Force archive.

The ten page offsets in music-packing-1214.json total 6,912 candidate bytes.
The source records matched installed PRG and the pages matched source CHR
in music-suffixes-1214.json. The CPU test decoded synthetic single and double
bank streams and restored Arthur, Celeste and Sunny. The 101 openings did
not exercise every attack, death or item. Before assigning these bytes,
verify those paths and protect the suffixes from full-page art regeneration.

### Gameplay screening supersedes the ten-page estimate

Use music-packing-screened-1214.json for planning. Keep music-packing-1214.json
only as the original ten-page probe input. The 18 gameplay probes narrow
the estimate to **4,672 bytes** on pages 120, 246, 335, 425, 849, 858 and 787.
Both single-bank and two-bank synthetic streams decoded and restored the
previous owners. No music payload has been installed in these regions.

* music-gameplay-1214.json covers 13 characters and 620 frames each after
  the opening. It records controller polls, game states and physical reads.
* music-poses-1214.json includes the Thief at tier two using Full Power in
  Cheats. Enemy contact triggered the hurt pose and reads of page 787.
* music-contact-1214.json shows why page 686 is excluded. Left-facing inputs
  followed by a fall in 1-3 produced 384 reads beyond the expected end of
  Rogue Dawn's sprite records, reaching byte 895. Pages 689 and 855 remain
  unverified because none of these tests demonstrated a read on either.

These checks cover specific routes. They do not certify every game state.

### Music Test selector capacity

The installed 68 rows rebuild byte for byte. The private 75-row test fits
seven new labels with 37 bytes left using existing effect profiles. Roll
and GB Pit already have rows. Keep the two existing Zelda II positions
stable until their callers have been reviewed. The new rows are sizing
fixtures only. Do not expose them until their corresponding tracks play.

The selector table now partitions addresses between two eight-value
dictionaries when the historical grouping cannot represent the added
variants. All 128 subsets of the seven additions passed the partition
check. Mesen verified navigation and selector writes for the full fixture.
See music-variants-1214.json, music-layout-1214.json and music-menu-1214.json.

* Getsu Fuma changes from raw 5 to 42 on entry. The variant at $5FE7 stays 4.
* Jay and Steve use raw 16 with $730B equal to 32 or 64. Mike uses zero.
* Sonic and Super Sonic use raw 43 with $5FFE equal to 3 or 4.
* Shinobi uses raw 36, $5FE5 equal to 4. Mr Gimmick uses raw 26.

### Private combined selector test

The nine pending entries can select cache tags $61 through $69 in this order:
Getsu Fuma, Shinobi, Jay, Steve, Mr Gimmick, Sonic, Super Sonic, Roll, GB Pit.
Do not install the marker fixture. It verifies selection and decoding only.
The shipped nightly still uses its original 68 rows and eight cache tags.

The maximum tested directory uses 659 of 660 bytes in A14 and 509 of 512
in the extension with 36 extra descriptors. The nine-marker Mesen test
uses fewer descriptors. Different starts on a single page require disjoint
compressed extents. The fixture checks every occupied byte before copying.

See music-select-1214.json for 900 menu and 1,580 gameplay CPU cases,
music-select-menu-1214.json for 18 Mesen requests including replay and
restoration, and music-select-game-1214.json for 27 natural roster launches.
