# Character music status - updated December 4

The MMC5 nightly now includes the original ground themes for Octopus, TwinBee
and Pentarou. Their other area/event music still uses the existing fallback.
The corrected player passed 8,541 complete source replay frames, fresh host
lifecycle checks, native opening/pause tests for all three, and 601 native
Pentarou music frames. The actual Downloads tests match the private results.
Installed build: `b060ef3c`. See the [integration record](parodius-music-integration-1204.md).

All 101 current identities were audited against the installed ddfd build using actual source routes. The audit found 50 confirmed cross-game placeholders, three franchise/version cases needing review, and 18 native routes whose soundtrack provenance still needs classification. Same-game alternate sharing is counted separately.

SMB3's 12 area/event selections remain staged for Mario and Luigi. That component
retains ordered APU writes and DMC sample data; its runtime integration and
emulator verification remain pending.

Together the staged Parodius and SMB3 components need 25,383 unique compressed music bytes and 5,061 sample bytes, plus player code, descriptors and persistent DMC mirrors.

Chip and Dale now have a separate original-driver component: 14,714 bytes of shared code and music data before the host adapter. It passed 11,275 source comparisons with 56,512 ordered APU writes. This component is not installed in the ROM. The earlier Chip frame-replay trial and the TMNT replay trial remain failed; neither is being used as a replacement.

The delivered storage layout moves one existing song and recompresses six with
the unchanged decoder format. All 66 legacy streams retain identical decoded
content. Source timing comparisons and native legacy controls passed. This
provides room for the three Parodius ground themes while retaining MMC5.

The original flat-memory player fixture missed a real buffer-wrap bug. V4 was
rejected without delivery. V5 corrects both wrap comparisons; its mapped replay
traps every out-of-range history access and passes each introduction plus two
loops for all three heroes. Existing native code aliases remain literal.

The table below reports current music, not the staged replacements. An unclassified native route is not a completed soundtrack audit.

Name | Post-Start owner | Actual current source path | Assessment
--- | --- | --- | ---
SMB3 MARIO | 17 | Kid Icarus | confirmed cross-game placeholder
SMB3 LUIGI | 17 | Kid Icarus | confirmed cross-game placeholder
OCTOPUS | 18 | Parodius ground; Kid Icarus fallback | ground theme implemented; other area/events pending
TWINBEE | 18 | Parodius ground; Kid Icarus fallback | ground theme implemented; other area/events pending
PENTAROU | 18 | Parodius ground; Kid Icarus fallback | ground theme implemented; other area/events pending
FF FIGHTER | 22 | Rygar | confirmed cross-game placeholder
HULK HOGAN | 29 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
SONIC | 43 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
MARIO | 0 | unclassified typed/native route | intentional native Mario-family sharing
LUIGI | 8 | unclassified typed/native route | intentional native Mario-family sharing
TOAD | 0 | unclassified typed/native route | intentional native Mario-family sharing
PEACH | 0 | unclassified typed/native route | intentional native Mario-family sharing
SUPERMAAA MARIO | 0 | unclassified typed/native route | intentional native Mario-family sharing
KAMIKAZE MARIO | 0 | unclassified typed/native route | intentional native Mario-family sharing
CELESTE MARIO | 0 | unclassified typed/native route | intentional native Mario-family sharing
MARIO THE TANK | 0 | unclassified typed/native route | intentional native Mario-family sharing
MINI MARIO | 41 | Rygar | confirmed cross-game placeholder
MEGA GIANT MARIO | 0 | unclassified typed/native route | intentional native Mario-family sharing
MEGA MAN | 1 | MegaMan native family | source-game family/shared same-game alternates
PROTO MAN | 1 | MegaMan native family | source-game family/shared same-game alternates
SAMUS ARAN | 2 | Metroid native family | source-game family/shared same-game alternates
ROGUE DAWN | 2 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
BILL RIZER | 3 | Contra/Zelda1/Castlevania1 native family | source-game native family
LANCE BEAN | 3 | Contra/Zelda1/Castlevania1 native family | source-game native family
LINK | 4 | Contra/Zelda1/Castlevania1 native family | source-game native family
ZELDA II LINK | 4 | Contra/Zelda1/Castlevania1 native family | confirmed cross-game placeholder
SIMON BELMONT | 5 | Contra/Zelda1/Castlevania1 native family | source-game native family
GRANT | 5 | Contra/Zelda1/Castlevania1 native family | confirmed cross-game placeholder
SYPHA | 5 | Contra/Zelda1/Castlevania1 native family | confirmed cross-game placeholder
ALUCARD | 5 | Contra/Zelda1/Castlevania1 native family | confirmed cross-game placeholder
GETSU FUMA | 42 | Rygar | confirmed cross-game placeholder
PIT | 6 | Kid Icarus | source-game match
GB PIT | 6 | Kid Icarus | franchise/cross-system sharing: intent review
RYGAR | 7 | Rygar | source-game match
KARNOV | 34 | Rygar | confirmed cross-game placeholder
SCROOGE MCDUCK | 12 | DuckTales | source-game match
DARKWING DUCK | 12 | DuckTales | confirmed cross-game placeholder
BASS | 9 | Mega Man10 | source-game match
ROLL | 9 | Mega Man10 | franchise sharing: intent review
QUICK MAN | 9 | Mega Man10 | franchise sharing: intent review
RYU HAYABUSA | 10 | Ninja Gaiden | source-game match
SHINOBI | 36 | Rygar | confirmed cross-game placeholder
THOMAS | 10 | Ninja Gaiden | confirmed cross-game placeholder
SOPHIA III | 11 | Blaster Master | source-game family/shared same-game alternates
METAL STORM | 35 | Rygar | confirmed cross-game placeholder
KIRBY | 13 | Kirby | source-game family/shared same-game alternates
META KNIGHT | 13 | Kirby/Meta | source-game family/shared same-game alternates
CHIP | 14 | Kid Icarus | confirmed cross-game placeholder
DALE | 14 | Kid Icarus | confirmed cross-game placeholder
LITTLE MAC | 15 | Punch-Out | source-game family/shared same-game alternates
DOC LOUIS | 15 | Punch-Out | source-game family/shared same-game alternates
MIKE TYSON | 15 | Punch-Out | source-game family/shared same-game alternates
MIKE JONES | 16 | StarTropics | source-game match
JAY MCCRAY | 16 | StarTropics | confirmed cross-game placeholder
STEVE HERMANN | 16 | StarTropics | confirmed cross-game placeholder
SMB3 TOAD | 17 | Kid Icarus | confirmed cross-game placeholder
SMB3 PEACH | 17 | Kid Icarus | confirmed cross-game placeholder
VIC VIPER | 18 | Gradius | source-game family/shared same-game alternates
LEONARDO | 19 | Rygar | confirmed cross-game placeholder
RAPHAEL | 19 | Rygar | confirmed cross-game placeholder
MICHELANGELO | 19 | Rygar | confirmed cross-game placeholder
DONATELLO | 19 | Rygar | confirmed cross-game placeholder
POPO | 20 | Rygar | confirmed cross-game placeholder
NANA | 20 | Rygar | confirmed cross-game placeholder
ALEX | 21 | Rygar | confirmed cross-game placeholder
RYAN | 21 | Rygar | confirmed cross-game placeholder
FF WHITE MAGE | 22 | Rygar | confirmed cross-game placeholder
FF BLACK MAGE | 22 | Rygar | confirmed cross-game placeholder
FF THIEF | 22 | Rygar | confirmed cross-game placeholder
SUNNY | 23 | unclassified typed/native route | intentional native-SMB adaptation (source contract)
RASH | 33 | Rygar | confirmed cross-game placeholder
ZITZ | 33 | Rygar | confirmed cross-game placeholder
SMB2 MARIO | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
SMB2 LUIGI | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
SMB2 TOAD | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
SMB2 PEACH | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
IMAJIN | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
LINA | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
PAPA | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
MAMA | 25 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
MR GIMMICK | 26 | Rygar | confirmed cross-game placeholder
BUB | 39 | Rygar | confirmed cross-game placeholder
BOB | 39 | Rygar | confirmed cross-game placeholder
SUPER SONIC | 43 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
SMB3 BOWSER | 27 | Rygar | confirmed cross-game placeholder
SMB1 BOWSER | 27 | Rygar | confirmed cross-game placeholder
DONKEY KONG | 28 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
DONKEY KONG JR | 40 | Rygar | confirmed cross-game placeholder
TED DIBIASE | 29 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
BAM BAM BIGELOW | 29 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
HONKY TONK MAN | 29 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
RANDY SAVAGE | 29 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
ANDRE THE GIANT | 29 | unclassified typed/native route | typed/native path: authenticity not classified by this audit
EXCITEBIKE | 37 | Rygar | confirmed cross-game placeholder
PRINCE PERSIA | 38 | Rygar | confirmed cross-game placeholder
BURNS | 31 | Rygar | confirmed cross-game placeholder
SMITH | 31 | Rygar | confirmed cross-game placeholder
IRON | 31 | Rygar | confirmed cross-game placeholder
BEANS | 31 | Rygar | confirmed cross-game placeholder
ARTHUR | 32 | Rygar | confirmed cross-game placeholder
GOKU | 24 | Rygar | confirmed cross-game placeholder

Evidence: [sealed audit and component packet](character-music-audit-components-1203.json), SHA-256 d730f44f0ff67a543cd5afbe886f2d27d4f4f7695b41b8102724e81cd15e4866.
