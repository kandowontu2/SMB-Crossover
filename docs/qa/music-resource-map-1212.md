# Expanded MMC5 music resource reservations â€” December 12

Root granted the following storage for the Sunny joint-music integration on
parent `4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9`.
The grant binds candidate
`06f1730d748fb14b4ceb5b63b6904a93cddeffb9700880819273a2138d49f1f0`.
It reserves storage; root separately owns final playback tests and delivery.

All CPU address intervals below are half-open. CHR page numbers are physical
1 KiB pages; WRAM and PRG bank numbers are physical 8 KiB banks.

| Resource | Reserved interval | Owner and constraint |
| --- | --- | --- |
| CHR ROM | Pages 743â€“755, 13,312 bytes | Joint music archive. Current payload is 10,792 bytes; all remaining 2,520 bytes remain reserved. |
| CHR ROM | Pages 740â€“742 | Retained live Celeste body art. The archive grant excludes these pages. |
| WRAM | Bank 4 | Sunny native code, dispatcher and cold kernel. |
| WRAM | Bank 5 | Decoded original Sunny score bank 12. |
| WRAM | Bank 6 | Decoded original Sunny score bank 11. |
| WRAM | Bank 7 | Cold compressed-input scratch. |
| WRAM | Banks 0â€“3 | Existing owners unchanged; this grant does not reclaim them. |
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

The grant requires the native inventory HUD upper-latch repair in
`tools/audit/component_hud_chr_upper_reset_1212.py`. It closes the legacy
font-low 236â€“243 plus stale upper-2 combination that could otherwise select
physical pages 748â€“755. No global six-blank-page alias allocation was granted.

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
