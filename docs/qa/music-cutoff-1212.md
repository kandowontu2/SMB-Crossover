# Stopped at the requested 20 percent allowance

Account usage reached 80 percent used on December 12 at 18:40 New York time.
Root interrupted all three active music helpers. Do not resume the goal until
the user requests it. No emulator or source test was active at cutoff.

Installed/public ROM: `efe9fce7ccf829d76af42cab42ed9e58e0b2a34596bfbb4b466581e9fe97dee7`.
Downloads, anonymous Drive bytes and native delivery checks agree. Source was
pushed as `2a1e8d9e`; this checkpoint follows it. Releases stay empty.
See [delivered changes](music-playlist-followup-delivered-1212.md).

TMNT follow-up is unfinished. Root granted exactly three bank-107 score spans
in [the allocation decision](tmnt-extra-music-allocation-1212.md), based on
[current keeper exclusion](tmnt-extra-lease-review-1212.json). No extra score
or turtle-selector candidate has been installed. Track 4's twelve-byte
collision remains excluded. Additional tracks 9, 12 and 15 still need complete
source graph/read-boundary/playback and actual native/IRQ qualification.

The proposed playlists keep shared normal/water/bonus/intro/star/death/gameover
and hurry cues. Leonardo keeps underground 3, castle 10 and clear 13/11;
Raphael uses underground 9 and castle 12 with clear 13/11; Michelangelo uses
underground 3, castle 12 and clear 15/15; Donatello uses underground 9, castle
10 and clear 15/15. These are source song numbers, not zero-based core inputs.
Confirm the actual `JTnTracks` representation before encoding them.

One possible code plan avoids growing the packed A102 host: encode base/alt
track IDs in nibbles of the existing twelve-byte `JTnTracks` table, replace
its nine-byte init lookup with a call through the existing `SyBridge`, and
put a compact selector in the remaining RAM4 host extent. This is a proposal,
not qualified code. The current archive has only 69 bytes free. The selector
must leave the 273-byte TMNT image at 7400 through 7510 untouched, including
Sunny's overlapping command scratch at 7503. Any C4 prefix must intercept only
selected character 19 **and commands below 12**. Sunny's retire command 81 can
arrive after character 19 is selected and must retain the original stop path.
The E bridge restores A/C mappings and caller registers; preserve that contract.
Any new archive must advance both kernel and constructor cache-cookie versions.

All source recovery is in memory: use
`recover_music_playlist_followup_parent_1212.parent()` for current EFE9 to 06f,
then the previous Sunny recovery for 06f to 4fa. No backup ROM is needed.
DK's relocated source player remains unhosted; its old proposed C52C origin
now overlaps Sunny's enlarged C43D to C56B host and must be rebased. Celeste's
asynchronous DPCM sample placement remains unresolved.
