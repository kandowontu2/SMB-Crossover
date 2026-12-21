# Roster constructor and lives costs

Performance measured on `4e79253b3d3657802ebf28557367d51d177be6270c4dae2c5e7a1e5ee125d3d7`.

Census: 101 recorded cases; 101 native executions bound; names 100/101 PASS.
Failed name contracts: KARNOV.

Every miss cell is frames without a controller poll / observed frames. Stage denominators are the actual window, not an assumed 23 frames. N/A means missing or invalid evidence.
Confirmation-to-card ends at the eighth visible-frame capture. Card time includes the intentional timer hold. Main and NMI cycle statistics are inclusive, may overlap, and must not be added or described as exclusive CPU costs.
No empty-enemy condition, absence of every bug, full 1-1 clearance, zero lag, or performance on a later nightly is established.

Input: `build/roster-lives-costs-1221/receipt.json`; SHA256 `73db16943f3d8f50922ad47de53557bb1886159a91d3193e0344e956d8e81d30`.
Observer SHA256 `e6ad734b762ba748ea8c4336b6a0b45b30685de38b09794f558a62a9f283cde5`. Full per-case Lua/receipt/input bindings and inclusive statistics are in the companion JSON.

Installed bytes when summarized: `e55aeec94f3626f87a65fa40a9eee53f781e0a7a5e24abd719ccedda1032dfec`. These measurements remain scoped to 4e79; no retest of those installed bytes is inferred.

## Separate Karnov follow-up

Receipt `docs/qa/karnov-header-hint-nightly-delivery-1221.json`, SHA256 `3a688e884d3a3733c5f3f9e7b56bdeba52845dbf459b16f7679adc0f8222492f`.
Reported image `e55aeec94f3626f87a65fa40a9eee53f781e0a7a5e24abd719ccedda1032dfec`; reported pass `True`.
This annotation does not replace the original 4e79 Karnov row or change any performance ranking.

## Largest confirmation-to-card intervals

| Name | Frames | Miss before | Miss loading |
|---|---:|---:|---:|
| STEVE HERMANN | 157 | 139/147 | 0/3 |
| JAY MCCRAY | 157 | 139/147 | 0/3 |
| SMITH | 149 | 131/139 | 0/3 |
| IRON | 149 | 131/139 | 0/3 |
| BURNS | 149 | 131/139 | 0/3 |
| BEANS | 149 | 131/139 | 0/3 |
| PRINCE PERSIA | 134 | 116/124 | 0/3 |
| SUPER SONIC | 54 | 36/44 | 0/3 |
| SONIC | 54 | 36/44 | 0/3 |
| TED DIBIASE | 49 | 31/39 | 0/3 |
| RANDY SAVAGE | 49 | 31/39 | 0/3 |
| HULK HOGAN | 49 | 31/39 | 0/3 |
| HONKY TONK MAN | 49 | 31/39 | 0/3 |
| BAM BAM BIGELOW | 49 | 31/39 | 0/3 |
| ANDRE THE GIANT | 49 | 31/39 | 0/3 |

## Largest observed stage input-poll miss fractions

| Name | Miss stage / window | Main median cycles | Main max cycles | NMI max cycles |
|---|---:|---:|---:|---:|
| SMITH | 15/23 | 26079.5 | 40087 | 8423 |
| SMB3 BOWSER | 15/23 | 32419.5 | 36435 | 8395 |
| KARNOV | 15/23 | 30529.5 | 37886 | 5497 |
| IRON | 15/23 | 30026.0 | 39203 | 10749 |
| BURNS | 15/23 | 25386.0 | 36874 | 7527 |
| BEANS | 15/23 | 26785.5 | 39755 | 9179 |
| TED DIBIASE | 14/23 | 24864.5 | 35265 | 5016 |
| SUPER SONIC | 14/23 | 31780.0 | 41381 | 5165 |
| SONIC | 14/23 | 32269.5 | 41918 | 5294 |
| RANDY SAVAGE | 14/23 | 24616.5 | 36131 | 5596 |
| QUICK MAN | 14/23 | 27710.0 | 34769 | 9155 |
| PRINCE PERSIA | 14/23 | 31253 | 38006 | 5654 |
| HULK HOGAN | 14/23 | 23983.0 | 35180 | 5625 |
| HONKY TONK MAN | 14/23 | 24722.0 | 35556 | 4854 |
| FF WHITE MAGE | 14/23 | 27301.0 | 34443 | 7238 |

## All 101 census records

| Name | Names | Confirm to card frames | Miss before | Miss loading | Miss card | Miss stage / window |
|---|---|---:|---:|---:|---:|---:|
| MARIO | PASS | 18 | 0/8 | 0/3 | 0/149 | 0/23 |
| LUIGI | PASS | 18 | 0/8 | 0/3 | 0/158 | 0/23 |
| TOAD | PASS | 18 | 0/8 | 0/3 | 0/146 | 0/23 |
| PEACH | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| SUPERMAAA MARIO | PASS | 18 | 0/8 | 0/3 | 0/143 | 0/23 |
| KAMIKAZE MARIO | PASS | 18 | 0/8 | 0/3 | 0/152 | 0/23 |
| CELESTE MARIO | PASS | 37 | 19/27 | 0/3 | 0/161 | 0/23 |
| MARIO THE TANK | PASS | 21 | 3/11 | 0/3 | 0/149 | 0/23 |
| MINI MARIO | PASS | 35 | 17/25 | 0/3 | 0/158 | 0/23 |
| MEGA GIANT MARIO | PASS | 21 | 3/11 | 0/3 | 0/146 | 0/23 |
| MEGA MAN | PASS | 18 | 0/8 | 0/3 | 0/158 | 0/23 |
| PROTO MAN | PASS | 19 | 1/9 | 0/3 | 0/146 | 0/23 |
| SAMUS ARAN | PASS | 18 | 0/8 | 0/3 | 0/146 | 0/23 |
| ROGUE DAWN | PASS | 18 | 1/8 | 0/3 | 0/155 | 1/23 |
| BILL RIZER | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| LANCE BEAN | PASS | 18 | 0/8 | 0/3 | 0/143 | 0/23 |
| LINK | PASS | 18 | 0/8 | 0/3 | 0/143 | 0/23 |
| ZELDA II LINK | PASS | 18 | 0/8 | 0/3 | 0/152 | 0/23 |
| SIMON BELMONT | PASS | 18 | 0/8 | 0/3 | 0/152 | 0/23 |
| GRANT | PASS | 38 | 20/28 | 0/3 | 0/161 | 0/23 |
| SYPHA | PASS | 37 | 19/27 | 0/3 | 0/149 | 1/23 |
| ALUCARD | PASS | 37 | 19/27 | 0/3 | 0/158 | 2/23 |
| GETSU FUMA | PASS | 39 | 21/29 | 0/3 | 0/146 | 0/23 |
| PIT | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| GB PIT | PASS | 28 | 10/18 | 0/3 | 0/149 | 0/23 |
| RYGAR | PASS | 18 | 0/8 | 0/3 | 0/149 | 0/23 |
| KARNOV | FAIL | 41 | 23/31 | 0/3 | 0/158 | 15/23 |
| SCROOGE MCDUCK | PASS | 18 | 0/8 | 0/3 | 0/158 | 1/23 |
| DARKWING DUCK | PASS | 18 | 0/8 | 0/3 | 0/146 | 2/23 |
| BASS | PASS | 18 | 0/8 | 0/3 | 0/146 | 0/23 |
| ROLL | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| QUICK MAN | PASS | 40 | 23/30 | 0/3 | 0/143 | 14/23 |
| RYU HAYABUSA | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| SHINOBI | PASS | 44 | 26/34 | 0/3 | 0/143 | 4/23 |
| THOMAS | PASS | 34 | 16/24 | 0/3 | 0/152 | 12/23 |
| SOPHIA III | PASS | 18 | 0/8 | 0/3 | 0/143 | 1/23 |
| METAL STORM | PASS | 38 | 20/28 | 0/3 | 0/152 | 13/23 |
| KIRBY | PASS | 18 | 0/8 | 0/3 | 0/152 | 4/23 |
| META KNIGHT | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| CHIP | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| DALE | PASS | 18 | 0/8 | 0/3 | 0/149 | 0/23 |
| LITTLE MAC | PASS | 18 | 0/8 | 0/3 | 0/149 | 0/23 |
| DOC LOUIS | PASS | 18 | 0/8 | 0/3 | 0/158 | 0/23 |
| MIKE TYSON | PASS | 18 | 0/8 | 0/3 | 0/146 | 0/23 |
| MIKE JONES | PASS | 18 | 0/8 | 0/3 | 0/158 | 0/23 |
| JAY MCCRAY | PASS | 157 | 139/147 | 0/3 | 0/146 | 10/23 |
| STEVE HERMANN | PASS | 157 | 139/147 | 0/3 | 0/155 | 11/23 |
| SMB3 MARIO | PASS | 18 | 0/8 | 0/3 | 0/146 | 0/23 |
| SMB3 LUIGI | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| SMB3 TOAD | PASS | 18 | 0/8 | 0/3 | 0/143 | 1/23 |
| SMB3 PEACH | PASS | 18 | 0/8 | 0/3 | 0/152 | 1/23 |
| VIC VIPER | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| OCTOPUS | PASS | 18 | 0/8 | 0/3 | 0/143 | 3/23 |
| TWINBEE | PASS | 18 | 0/8 | 0/3 | 0/152 | 2/23 |
| PENTAROU | PASS | 18 | 0/8 | 0/3 | 0/161 | 4/23 |
| LEONARDO | PASS | 18 | 0/8 | 0/3 | 0/143 | 0/23 |
| RAPHAEL | PASS | 18 | 0/8 | 0/3 | 0/152 | 0/23 |
| MICHELANGELO | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| DONATELLO | PASS | 18 | 0/8 | 0/3 | 0/149 | 0/23 |
| POPO | PASS | 18 | 0/8 | 0/3 | 0/152 | 0/23 |
| NANA | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| ALEX | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| RYAN | PASS | 18 | 0/8 | 0/3 | 0/149 | 0/23 |
| FF FIGHTER | PASS | 28 | 10/18 | 0/3 | 0/149 | 14/23 |
| FF WHITE MAGE | PASS | 28 | 10/18 | 0/3 | 0/158 | 14/23 |
| FF BLACK MAGE | PASS | 28 | 10/18 | 0/3 | 0/146 | 14/23 |
| FF THIEF | PASS | 28 | 10/18 | 0/3 | 0/155 | 14/23 |
| SUNNY | PASS | 18 | 0/8 | 0/3 | 0/158 | 0/23 |
| RASH | PASS | 27 | 10/17 | 0/3 | 0/146 | 0/23 |
| ZITZ | PASS | 27 | 10/17 | 0/3 | 0/155 | 0/23 |
| SMB2 MARIO | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| SMB2 LUIGI | PASS | 18 | 0/8 | 0/3 | 0/143 | 0/23 |
| SMB2 TOAD | PASS | 18 | 0/8 | 0/3 | 0/152 | 0/23 |
| SMB2 PEACH | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| IMAJIN | PASS | 18 | 0/8 | 0/3 | 0/149 | 0/23 |
| LINA | PASS | 18 | 0/8 | 0/3 | 0/158 | 0/23 |
| PAPA | PASS | 18 | 0/8 | 0/3 | 0/146 | 0/23 |
| MAMA | PASS | 18 | 0/8 | 0/3 | 0/155 | 0/23 |
| MR GIMMICK | PASS | 36 | 18/26 | 0/3 | 0/143 | 10/23 |
| BUB | PASS | 29 | 11/19 | 0/3 | 0/152 | 14/23 |
| BOB | PASS | 29 | 11/19 | 0/3 | 0/161 | 14/23 |
| SONIC | PASS | 54 | 36/44 | 0/3 | 0/149 | 14/23 |
| SUPER SONIC | PASS | 54 | 36/44 | 0/3 | 0/158 | 14/23 |
| SMB3 BOWSER | PASS | 28 | 10/18 | 0/3 | 0/152 | 15/23 |
| SMB1 BOWSER | PASS | 27 | 9/17 | 0/3 | 0/161 | 10/23 |
| DONKEY KONG | PASS | 18 | 0/8 | 0/3 | 0/161 | 0/23 |
| DONKEY KONG JR | PASS | 31 | 13/21 | 0/3 | 0/149 | 14/23 |
| HULK HOGAN | PASS | 49 | 31/39 | 0/3 | 0/149 | 14/23 |
| TED DIBIASE | PASS | 49 | 31/39 | 0/3 | 0/158 | 14/23 |
| BAM BAM BIGELOW | PASS | 49 | 31/39 | 0/3 | 0/146 | 14/23 |
| HONKY TONK MAN | PASS | 49 | 31/39 | 0/3 | 0/155 | 14/23 |
| RANDY SAVAGE | PASS | 49 | 31/39 | 0/3 | 0/143 | 14/23 |
| ANDRE THE GIANT | PASS | 49 | 31/39 | 0/3 | 0/152 | 14/23 |
| EXCITEBIKE | PASS | 33 | 15/23 | 0/3 | 0/158 | 10/23 |
| PRINCE PERSIA | PASS | 134 | 116/124 | 0/3 | 0/146 | 14/23 |
| BURNS | PASS | 149 | 131/139 | 0/3 | 0/146 | 15/23 |
| SMITH | PASS | 149 | 131/139 | 0/3 | 0/155 | 15/23 |
| IRON | PASS | 149 | 131/139 | 0/3 | 0/143 | 15/23 |
| BEANS | PASS | 149 | 131/139 | 0/3 | 0/152 | 15/23 |
| ARTHUR | PASS | 37 | 19/27 | 0/3 | 0/155 | 14/23 |
| GOKU | PASS | 18 | 0/8 | 0/3 | 0/143 | 0/23 |
