# THIS IS HEAVILY A WIP - THIS IS NOT READY FOR RELEASE - MOST CHARACTERS ARE LAGGY AND NOT FULLY FUNCTIONAL - PLAY AT YOUR OWN PERIL

# THIS IS HEAVILY A WIP - THIS IS NOT READY FOR RELEASE - MOST CHARACTERS ARE LAGGY AND NOT FULLY FUNCTIONAL - PLAY AT YOUR OWN PERIL

# THIS IS HEAVILY A WIP - THIS IS NOT READY FOR RELEASE - MOST CHARACTERS ARE LAGGY AND NOT FULLY FUNCTIONAL - PLAY AT YOUR OWN PERIL



# SMB Crossover for NES

**One Mushroom Kingdom. A whole NES library of heroes.**

A native NES adaptation of [Super Mario Bros. Crossover](https://www.smbgames.be/smb-crossover.php), built on [SMB1Base](https://github.com/smbstudio/smb1base). Play SMB's levels with character-specific movement, weapons, upgrades, music and health systems.

[Player's guide](<Player Guide/SMB-Crossover-Players-Guide-NU.pdf>) · [Full roster image](docs/images/SMB-Crossover-Full-Roster.png) · [Build from source](#build-from-source) · [Credits](CREDITS.md) · [Report a bug](https://github.com/kandowontu2/SMB-Crossover/issues)

> **In development:** the expanded MMC5 nightly uses a **32-slot, four-row menu** with **102 named entries**, including Select alternates. Madeline is an alternate for Celeste Mario. Sonic and Super Sonic have new sprites and have cleared 1-1 in Mesen. Jay McCray, Steve Hermann, Prince of Persia and Donkey Kong Jr. remain playable work in progress. The prepared source build contains 37 identities. GitHub releases are intentionally empty while development continues. [Sonic and Super Sonic verification](docs/qa/sonic-vol2-delivery-1111.md)

<p align="center">
  <img src="docs/images/character-select.png" width="512" alt="Actual NES character-select screen with four rows of heroes and highlighted Imajin">
</p>

*Actual emulator capture from the November 1 85-character WIP.*

## What's in the game?

- **Distinct characters.** Busters, swords, arrows, Morph Ball bombs, pogo attacks, copy abilities, a Diskarmor and more.
- **Character-specific progression.** Health, ammo, EXP, spells, weapon inventories and upgrades vary by character.
- **Easy and Hard modes.** Easy enables ordinary stomping for ground characters; Hard uses character-specific contact rules and the migrated Crossover 2.02 equipment systems.
- **More than a reskin.** Zelda II Link has an upgrade/spell menu, SMB3 Mario has multiple forms and a P meter, and the Gradius/Parodius ships have graphical powerup bars.
- **Options for testing and play.** Player outlines, level selection, invincibility, mid-air jumps, screen wrapping, a frozen timer and full power.
- **Music that changes with the area.** Each [Final Fantasy class](docs/qa/music-integration-1211.md#final-fantasy-class-playlists) gets five area themes, an intro and a Star theme. The [six wrestlers](docs/qa/music-integration-1211.md#wwf-wrestlemania) each start with their own entrance music and rotate through four other songs. Some characters still [borrow music from another game](docs/qa/character-music-gaps-1211.md#original-music-still-missing).
- **Audio Test.** Open Options → Audio Test. Up and Down pick a character, Left and Right choose a track, A plays it and Start stops it. Select switches between music and effects. **A + Select** toggles the jukebox, which chooses a random character and song about every two minutes. B returns to Options.
- **Faster startup in the expanded nightly.** The title appears in about 0.65 seconds. Music data loads when first needed; some soundtracks take a few seconds on first use.

The title opens a separate character-select screen. Use the D-pad to highlight a slot and **Select** to cycle its alternates. The [complete access list](docs/character-select-access.md) gives the row, column and Select presses for all 102 names, with the unfinished prototypes clearly marked.

## Current roster

This table records the core roster and verified recent additions, including work in progress. Select cycles alternates within a slot. Full-stage and powerup verification is still in progress.

| Slot | Can start | Coming soon |
| --- | --- | --- |
| Mario | Mario / Luigi / Toad / Peach / Super Maaa / Kamikaze Mario / Celeste Mario / Madeline / Mario the Tank / Mini Mario / Mega Giant Mario | — |
| Mega Man | Mega Man / Proto Man | — |
| Metroid | Samus / Rogue Dawn | — |
| Contra | Bill Rizer / Lance Bean | — |
| Zelda | Link / Zelda II Link | — |
| Castlevania | Simon / Grant / Sypha / Alucard / Getsu Fuma | — |
| Kid Icarus | Pit / GB Pit | — |
| Rygar | Rygar / Karnov (WIP) | — |
| DuckTales | Scrooge / Darkwing Duck | — |
| Bass | Bass / Roll / Quick Man | — |
| Ninja Gaiden | Ryu Hayabusa / Shinobi / Thomas | — |
| Blaster Master | Sophia III / Metal Storm | — |
| Kirby | Kirby / Meta Knight | — |
| Rescue Rangers | Chip / Dale | — |
| Punch-Out!! | Little Mac / Doc Louis / Mike Tyson | — |
| StarTropics | Mike Jones / Jay McCray (prototype) / Steve Hermann (prototype) | — |
| SMB3 | SMB3 Mario / Luigi / Toad / Peach | — |
| Gradius / Parodius | Vic Viper / Octopus / TwinBee / Pentarou | — |
| TMNT | Leonardo / Raphael / Michelangelo / Donatello | — |
| Ice Climber | Popo / Nana | — |
| River City Ransom | Alex / Ryan | — |
| Final Fantasy | Fighter / White Mage / Black Mage / Thief | — |
| Super Sunny World | Sunny | — |
| Battletoads | Rash / Zitz | — |
| SMB2 / Doki Doki Panic | Mario / Luigi / Toad / Peach / Imajin / Lina / Papa / Mama | — |
| Mr. Gimmick | Mr. Gimmick / Bub / Bob / Sonic / Super Sonic (WIP) | — |
| Bowser | SMB3 Bowser / SMB1 Bowser | — |
| Donkey Kong | Donkey Kong / Donkey Kong Jr. (prototype) | — |
| WWF WrestleMania | Hulk Hogan / Ted DiBiase / Bam Bam Bigelow / Honky Tonk Man / Randy Savage / Andre the Giant | — |
| Excitebike | Excitebike (WIP) / Prince of Persia (prototype) | — |
| Contra Force | Burns / Smith / Iron / Beans | — |
| Ghosts 'n Goblins / Dragon Power | Arthur / Goku | — |

<details>
<summary><strong>Earlier 80-character portrait sheet</strong></summary>

![Individual portraits for all 80 menu identities, including coming-soon characters](docs/images/SMB-Crossover-Full-Roster.png)

The image includes unfinished characters and predates the two new SMB1 alternates and Goku's move to Arthur's Select alternates. Use the table above for availability.

</details>

The four SMB2 characters, four Final Fantasy classes and both SMB1 and SMB3 Toad/Peach are enabled, with emulator checks recorded for their respective build hashes. Goku is an Arthur Select alternate. Bub and Bob are Select alternates for Mr. Gimmick. Older roster-gap reports describe their recorded builds and should not be treated as a current unlock list.

**Getsu Fuma:** highlight Simon and press Select past the Castlevania III alternates. His movement, sword and original sprites are integrated, and the delivered build clears 1-1 into 1-2 with both lives. Head collisions activate powerup blocks. Real mushroom and Fire Flower pickups finish their transformations after 60 updates and resume movement. The latest idle test missed 2 controller reads in 120 frames, down from 60. Combat lag and broader powerup behavior remain under review.

**Mega Giant Mario:** select his Mario alternate to defeat enemies by body contact and crush question blocks and bricks. Pipes, ground and exit objects retain their structural behavior. The delivered build clears 1-1 with both lives. Firebar and thrown-hammer rules remain under review.

**Bub and Bob:** A jumps; B blows bubbles. Trap enemies, then touch their bubbles to pop them; hold A to bounce on free bubbles. Mushrooms grant the original speed upgrade. Both have separate full non-shortcut 1-1 passes on earlier recorded builds. On `174fa29c`, both pass real Mushroom, Flower, Star and hidden 1UP acquisition, including resumed play. Bub's palette no longer turns Goombas green; Bob's colors are preserved. Star flashing is still missing and is being repaired. Original audio and idle/walk performance remain under test. See the [palette verification](docs/qa/bub-palette-native-root-1115.md), [Star checks](docs/qa/bub-bob-natural-star-native-root-1115.md) and [earlier stage verification](docs/qa/checkpoints/2026-11-03/bub-earned-delivery-v99/receipt.json).

**Excitebike** is selectable on row four, column six. Right accelerates, B uses the original turbo, A jumps, and Up/Down lean the bike. Left reverses travel after stopping. Earlier checks cover coasting, reversing, a 61-pixel back-lean jump, landing, overheat recovery and a full non-shortcut 1-1 run. The latest nightly fixes freezing after collecting a mushroom: actual Mesen runs on both the candidate and installed Downloads ROM earn the first mushroom, complete all 60 animation updates and resume movement. See the [current pickup verification](docs/qa/excitebike-physical-delivery-1110.md) and [earlier stage verification](docs/qa/checkpoints/2026-11-02/excitebike-recovery-native-v2/receipt.json). Shortcut, other naturally earned upgrades and dedicated audio testing remain unfinished.

**Arthur** now has corrected block-side separation, natural flower/torch pickup, and working shot contact with native enemies. The current build passes a full non-shortcut 1-1 route into active 1-2 with no injuries, life loss or helper platforms. Other earned weapons, modes and audio remain under review. See the [weapon and stage verification](docs/qa/checkpoints/2026-11-02/arthur-weapon-tail-v15/receipt.json).

**Metal Storm** now has repaired sprite allocation: his body stays coherent at its native position instead of scrambling during OAM rotation. The latest candidate clears non-shortcut1-1 into active1-2 without life loss or helpers, and the actual Downloads launch passes. His palette/HUD name and original audio remain unfinished; empty-area update cadence is unchanged. See the [November2 verification](docs/qa/metal-reservation-1102-v42.md).

**All six WWF wrestlers** are playable. Select cycles **Hogan → DiBiase → Bigelow → Honky Tonk Man → Savage → Andre**. Their original actor routines, poses, palettes and themes are integrated with SMB terrain and enemies. A jumps; B punches; Down+B kicks, and Up+B retains the original directional attack. Every wrestler passes a cold Mesen opening route through selection, lives, jump/landing, a Goomba defeat and scrolling across a page. All six now support independent **Up + Select** vertical and **Down + Select** horizontal helper platforms, as do all four Final Fantasy classes. Full stages, advanced wrestling, authentic endurance/upgrades and steady performance remain unfinished. See the [81-character verification](docs/qa/checkpoints/2026-11-01/ready81-wwf-native-v1/README.md) and [current helper inventory](docs/qa/helper-platform-inventory-1101.md).

**WWF death recovery:** all six wrestlers now complete the native life-loss sequence and respawn after enemy contact. Hogan also recovers from a natural pit death; the actual Downloads launch is verified. A missing death-tick binding had left them stuck. Full WWF routes and powerups remain unfinished. See the [November2 checks](docs/qa/wwf-death-1102-v2.md).

**WWF powerups:** all six pass natural Mushroom, Fire Flower, Star and hidden 1UP pickups in Easy mode on `7a80f0f3`, including the real item effects, score/life credit and resumed movement. Star expiry, protected contact and broader endurance/gear rules remain under review. [Star and repeated Mushroom/Flower checks](docs/qa/wwf-natural-star-native-1115.md) · [Hidden 1UP checks](docs/qa/wwf-hidden-oneup-native-1115.md)

**Thomas** is playable: highlight Ryu and press Select twice. He keeps Kung-Fu's short jump and uses native SMB moving platforms to clear the four pipes in the tested 1-1 route. The latest nightly fixes ignoring mature mushrooms and getting stuck in the powerup animation. Candidate and Downloads Mesen runs collect the authored first mushroom, complete all 60 updates and resume movement with both lives. Original poses, melee attacks, platform graphics, scrolling and enemy defeats have separate verification; other stages and his full upgrade/audio lineup still need work. See the [current pickup test](docs/qa/thomas-physical-delivery-1110.md).

**Karnov** is selectable: highlight Rygar, press Select, then A or Start. Original movement, fireballs, health, injury/death and stomp rebound are integrated. Shots damage enemies, break eligible bricks with debris and trigger question blocks. Select cycles earned equipment and normal fire; Down+B activates the selected item. Boots give a higher jump, Bomb creates a timed blast, and the reusable Ladder grows upward for Up/Down climbing. Down at its base retracts it and returns ownership. Boomerang and Wings also remain available. Actual Mesen now verifies an uninterrupted five-pickup route through 1-1 and underground 1-2: earn and use Boots, Bomb and Ladder, climb and retract the visible Ladder, restore its background, and retain both lives/full health. Further equipment and broader audio review remain unfinished. See [the natural five-pickup verification and helper locations](docs/qa/karnov-five-current-native-1113.md).

**Kirby** starts suction during the opening animation and slows gradually while inhaling. His copied green and red shells travel at 3 pixels per update. Normal controller replays verify close inhales from both sides in Easy and Hard, shell hits, a 1-1 clear, and all four natural pickups. Use jump and Up to float into the hidden 1-UP block in 1-1. See [Kirby's Mesen checks](docs/qa/kirby-current-native-1114.md).

**Character selection** also has rendering and input repairs. The `13272464` menu test passes 136 D-pad/Select transitions across the compiled roster, including Mini Mario, without sampled heading flashes, extra region-hash transients or visible rendering-register writes. The later Sonic repair preserves those menu assets and code. This checks transition stability; portrait art and facing still have a separate review. Select pressed during construction is deferred, simultaneous Select+confirm chooses the alternate, and returning through the title retains it. Alex and Ryan retain their required outlines. [Menu verification](docs/qa/roster-pixel-regression-1327-root-1116.md) · [Sonic portrait verification](docs/qa/sonic-original-delivery-1110.md)

On **Battletoads**, Select cycles **Rash → Zitz**. On **Contra Force**, it cycles **Burns → Smith → Iron → Beans**. These six use recovered original-game movement, graphics and attacks. The preceding checkpoint repairs Contra Force's projectile contact with native enemies, following the camera and enemy-graphics fixes. All four Contra Force characters passed controller-earned pistol kills with native score, hit sound and original projectile impacts; SMB1 Peach also passed a bounded regression check on that ROM. Those results remain attached to their tested hashes. Full levels, complete special moves, upgrades and dedicated audio remain unfinished. Battletoads and Contra Force are noticeably slow. See the [74-character WIP receipt](docs/qa/functional-roster-ready74-cf-projectile-2026-10-31.json).

**SMB2 / Doki Doki Panic:** Select cycles **Mario → Luigi → Toad → Peach → Imajin → Lina → Papa → Mama**. All eight now clear non-shortcut 1-1 in Mesen and settle in 1-2 with both lives, without helper platforms. The latest nightly fixes stage transitions, pipe rendering and a bad call triggered during sound playback. Shorter jumpers can use their original crouch-charge jump: hold Down to charge, then jump. Doki stays large and does not get the USA B-button speed boost; music currently uses the SMB2 path. [Current stage and rendering verification](docs/qa/smb2-postbg-delivery-1113.md). Further powerups, SMB2J and All Night Nippon campaigns remain in development.

On the SMB3 slot, **Select cycles Mario → Luigi → Toad → Peach**. The new Toad/Peach use graphics and controller routines recovered from Infidelity's SMB3+ hack, including Toad's big-form kick and Peach's hover. Names and lives portraits are updated. Donor ground pound, custom stomp delay, some special art consumers and Toad's kick sound remain unfinished. See the [68-character WIP receipt](docs/qa/functional-roster-ready68-smb3plus-2026-10-31.json).

**SMB3 Bowser and SMB1 Bowser** both clear non-shortcut 1-1 in Mesen and settle safely underground with both lives, without helpers. Separate runs collect the authored mushroom and Fire Flower, finish both 60-tick transformations, refill their health and resume movement. Their current health limits are 34 and 5 respectively. Movement, fire breath and injury handling are integrated; lag, extended attacks and original SMB3 audio still need work. See the [current stage and pickup verification](docs/qa/roster-native-followup-1113.md). The full roster's level and powerup audit is still in progress.

## Choose a build

| Target | Roster | Cartridge layout | Status |
| --- | --- | --- | --- |
| Expanded MMC5 nightly | Expanded roster with Select alternates | 1 MiB PRG + 1 MiB CHR | Includes unfinished characters; frozen source and recipes are in the checkpoint archives. |
| Prepared expanded MMC5 | 37 identities | 1 MiB PRG + 1 MiB CHR | Reproduced by the commands below. |
| Standard MMC3 / MMC5 | 14 identities in 12 slots | 512 KiB PRG + 256 KiB CHR | Smaller original roster. |
| Oversized MMC3 | Expanded roster | 2 MiB PRG + 256 KiB CHR RAM | Experimental; feature parity and physical cartridge compatibility remain unverified. |

**MMC5 is the main target for the full roster.** Mesen 2 is used for development and testing. The oversized MMC3 implementation needs eight-bit PRG banking and 256 KiB CHR RAM; Parodius currently uses a text powerup bar on that target.

Generated ROMs are excluded from this repository. The newer checkpoint source has not yet been folded into the prepared builder, so the commands below do **not** produce the expanded nightly.

## Build from source

Requires **Python 3.10+** and **cc65**. Windows compiler tools are included. On other systems, install cc65 and put `cl65` on your PATH.

1) Figure it out

The prepared build uses repository assets and does not require downloading original ROMs or research archives. Asset regeneration and research tools have additional dependencies; see the [architecture and provenance notes](docs/architecture.md).

## Controls

| Action | Controls |
| --- | --- |
| Main menu | Up/Down selects START or OPTIONS; A or Start confirms. |
| Character selection | D-pad moves; Select cycles alternates; A or Start begins; B returns. |
| Movement and aiming | D-pad. |
| Jump / attack | Usually A to jump and B to attack or run; character-specific exceptions apply. |
| Pause | Start. |
| Mega Man / Bass weapons | Select cycles acquired weapons, including the normal weapon. |
| Supported weapon inventories | Paused Left/Right chooses equipment; paused Select returns to the primary weapon. |
| Gradius / Parodius | A fires; B purchases the highlighted upgrade. |
| Mini Mario, Karnov, WWF and Final Fantasy helpers | Up + Select summons a vertical platform; Down + Select summons a separate horizontal platform. A fresh chord replaces only that axis. |
| Audio test | Up/Down chooses a character; Left/Right chooses a cue; Select switches music/SFX; A plays; Start stops; B returns. |

See the [illustrated player's guide](<Player Guide/SMB-Crossover-Players-Guide-NU.pdf>) for individual moves and tips. Zelda II Link has his own paused spell/stat interface. The guide is updated separately and may lag behind the ROM.

### Easy, Hard and options

**Easy is the default.** Ground characters can ordinarily stomp enemies, and the original guest roster uses the earlier Crossover power progression.

**Hard** uses character-specific enemy contact rules and the migrated Crossover 2.02 equipment systems. Many guests must attack instead of landing on enemies. Mario, Luigi and the SMB3 quartet retain ordinary stomping in both modes; ships and special body attacks follow their own rules.

Options include:

- **Player outlines:** off by default. Extra black sprites improve some characters' contrast but can increase flicker.
- **Mode:** Easy or Hard.
- **Cheats:** invincibility, starting level (1-1 through 8-4), mid-air jumps, screen wrap, freeze timer and full power.
- **Audio test:** character-labelled music and SFX. Some cues share an underlying track.

The chosen starting level applies when confirming a character. Invincibility does not prevent pit or time-out deaths. Full power restores compatible health, ammo and upgrades. Settings last until reset; B returns from submenus.

## Development status

The current local MMC5 nightly is recorded in the [delivery handoff](docs/qa/continuation-current.json). All **101 named roster entries** can start and have a recorded 1-1 clear. A clear or pickup pass still counts after an unrelated change. Sonic and Super Sonic each defeated four Goombas while spinning, cleared 1-1 and resumed movement in 1-2 in their recorded tests. Rogue Dawn's energy and missile display returns at the start of 1-2. Her earned Bomb and Missile each damaged a Goomba in gameplay tests. Mini Mario can fire two GBC-style fireballs with 4×4 collision boxes. [Sonic playtests](docs/qa/sonic-ceiling-native-root-1116.md) · [Rogue Dawn HUD and weapons](docs/qa/rogue-hud-native-1122.md) · [Mini Mario playtests](docs/qa/mini-weapon-owner-native-root-1116.md) · [Roster checklist](docs/qa/expanded-roster-next-native-checklist-1114.md)

Toad, Peach, Kamikaze Mario, SuperMaaa Mario and Excitebike also have separate actual-Downloads Mushroom, Flower, Star and hidden 1UP checks on `91dc4ac5`. These retain their tested version and documented injury/pickup rules; they do not certify every ability or animation. [Peach](docs/qa/smb1-peach-stock-native-root-1116.md) · [Kamikaze](docs/qa/kamikaze-stock-native-root-1116.md) · [SuperMaaa](docs/qa/supermaaa-stock-native-root-1116.md) · [Excitebike](docs/qa/excitebike-stock-native-root-1116.md)

Prince's earned sword still carries across areas. His false-wall repair is included, with separate full 1-1/grounded 1-2 and natural Star tests on `7fb`. Natural 1UP access and equal-facing target release remain under review. Mr. Gimmick's block repair, earlier lag reductions, Steve's armor and Karnov's reusable Ladder remain included. [Prince verification](docs/qa/prince-hidden-point67-native-root-1115.md) · [Gimmick repair](docs/qa/gimmick-empty-side-native-root-1115.md)

Super Sonic is Mr. Gimmick's fourth Select alternate. GitHub releases and public patch assets remain on hold; source development continues. [Character Select access](docs/character-select-access.md)

All four Final Fantasy classes have passed natural Mushroom, Flower, Star and hidden 1UP acquisition in actual Mesen runs. Those results retain their exact tested versions: the latest stock checks use ae66, with Fighter's 1UP on 571. This does not establish every spell, damage rule or animation. Their earlier empty-area benchmark improves from 80 updates in 159 video frames to 80 in 119, with significant lag still present. Kirby's close first-enemy inhales pass on both sides in Easy and Hard, alongside a copied green-shell full 1-1 route and a red-shell return check on 571. [FF stock checks](docs/qa/ff-natural-stock-current-1114.md) · [Kirby native checks](docs/qa/kirby-current-native-1114.md)

**Sonic and Super Sonic** are under Mr. Gimmick in row 4, column 2. Press Select three times for Sonic or four for Super Sonic. Both can roll, charge a spin dash and vary jump height by holding or releasing A. Rolling and spin-dash contact can defeat enemies. Full animation, audio and distinct Super Sonic abilities remain in development. [Mesen replays](docs/qa/sonic-ceiling-native-root-1116.md)

**Jay McCray / Steve Hermann:** highlight Mike Jones and press Select once for Jay or twice for Steve. Jay uses his original movement and can select the three-way shot by pressing Select while paused. Clearing 1-1 earns his machine gun for underground 1-2. Pause and press Select to choose it, then hold B after resuming. Steve uses his original Shatterhand movement and punch. Both have cleared 1-1 in Mesen. Steve also passes a natural four-item run collecting both Alpha tokens, the hidden 1UP and the Star, with no life lost. [Jay's machine gun](docs/qa/jay-machinegun-delivery-1111.md) · [Steve's route](docs/qa/steve-full-route-native-1111.md) · [Steve's stock pickups](docs/qa/steve-four-pickups-current-1113.md)

**Select on Excitebike** starts Prince of Persia. Hold Up and toward a pipe to approach and climb it. A Fire Flower grants his sword. Face a nearby enemy and stop to draw it, then press A to attack or B to parry. The sword carries into the next area. Death and a new game clear the upgrade. The tested Easy route reaches 1-2 after pipe climbs and armed combat. Release Right and use a standing jump to catch the flagpole. Equal-facing target release remains under review. [Pipe approach verification](docs/qa/prince-pipe-approach-1123.md) · [Sword verification](docs/qa/prince-sword-persistence-native-root-1115.md)

**Select on Donkey Kong** starts DK Jr. He clears the tested 1-1 route using native lifts, a moving platform and his original backward jump for the final stairs. The latest nightly also repairs his forced 1-2 drop. [DK Jr. delivery](docs/qa/dkjr-entry-native-root-1116.md)

Mini Mario, Karnov, **all six WWF wrestlers and all four Final Fantasy classes** use **Up + Select** for a vertical platform and **Down + Select** for a separate horizontal platform. The horizontal one spawns to the right regardless of facing, moves right first for 112 pixels, then travels back and forth. One of each can coexist; a fresh chord replaces only that axis. GitHub releases remain empty while development continues. Getsu's powerup/head repairs, Giant contact/crushing repairs and **BY KANDOWONTU** credit are retained.

Highlight Mario and press Select until **MINI MARIO**. A jumps and B runs. Three native vertical platforms help him cross the taller pipes in 1-1; Up + Select creates or replaces a platform beneath him. Fire Flower grants up to two small fireballs using the Game Boy Color moving/impact sprites and 4×4 collision boxes. The current non-shortcut replay reaches active 1-2 with both lives. Its measured gameplay window has **3,493 updates over 3,493 video frames**, including one missed update followed by a catch-up update. That run still has one lag frame. See the [current measurement](docs/qa/mini-platform-baseline-1113.md) and [helper inventory](docs/qa/helper-platform-inventory-1101.md).

**Bub and Bob:** the earlier November 13 benchmark takes 76 video frames for 48 idle updates that previously took 96, and 64 frames for 36 walking updates that took 72. Its recorded builds also pass full non-shortcut 1-1, bubble combat and safe 1-2 arrival. The newer palette repair is a correctness change; it does not claim a further speed gain. Lag remains. [Earlier performance verification](docs/qa/bub-combined-delivery-1113.md) · [Current palette verification](docs/qa/bub-palette-native-root-1115.md)

Earlier Metal Storm, Excitebike and Arthur repairs remain included, with verification scoped to their recorded ROM hashes. Full roster stages, shortcuts, every earned powerup and steady performance remain unfinished.

The earlier `58e50db6` checkpoint (November 1) added native elevator assistance for Karnov's tall pipes in 1-1 and repaired moving/jumping off platforms. Its two cold controller runs clear both pipes; its menu sweep and 160 platform-manager CPU comparisons pass. Those changes and Kirby's immediate suction, inhale friction and shell repairs remain included. See the [earlier verification](docs/qa/checkpoints/2026-11-01/karnov-platform-nightly-v1/README.md).

The earlier `a4410264` checkpoint fixed a Contra Force camera stall and a CHR mapping error that displayed portrait fragments as enemies. Its four Contra Force runs and SMB1 Peach regression covered camera crossing and rendered pixels; the following `f4767d59` checkpoint added successful projectile-contact checks. See the [camera/CHR receipt](docs/qa/functional-roster-ready74-cf-scroll-chr-2026-10-31.json) and [projectile-contact receipt](docs/qa/functional-roster-ready74-cf-projectile-2026-10-31.json).

The preceding `a12661c1` checkpoint enabled Rash, Zitz and the four Contra Force characters. Its shorter checks covered selection, lives screens, movement, jumping, landing, attacks and interrupt restoration, but did not reach the camera and enemy-art faults found in the longer runs. The [earlier receipt](docs/qa/functional-roster-ready74-bt-cf-2026-10-31.json) is retained with its original ROM hash.

The earlier `01a40d40` checkpoint enabled SMB3 Toad and Peach. Their source-derived graphics and controller routines, including Peach's 80-update hover, remain included. Their earlier native checks and remaining donor ground-pound, stomp-delay and audio work are recorded in the [68-character receipt](docs/qa/functional-roster-ready68-smb3plus-2026-10-31.json).

The earlier `f56e55cd` checkpoint corrected SMB1 Peach's normal colors after `98048319` selected an enemy palette. That correction is retained. SMB1 Toad/Peach use Benj Edwards' supplied sprites and recovered float behavior; their HUDs still say MARIO, and special float contacts and fire/star/area palette progression remain unfinished. See the [palette correction checks](docs/qa/checkpoints/2026-10-30/peach-palette-correction-native/README.md).

The earlier `dfdb194a` checkpoint enabled the SMB2 quartet and four Final Fantasy classes, moved Goku behind Arthur, and repaired SMB2 backdrop/palette handling and both families' lives screens. Those changes and the Donkey Kong icon, facing and fourth-row menu fixes remain included. Its [eight native checks](docs/qa/checkpoints/2026-10-30/ready62-native-unlocks/README.md) apply to that earlier hash.

**Known FF issues:** an earlier full-level Fighter attempt exposed a render-timing glitch that remains unfixed. Required black outlines and White Mage's reported damage problem are also pending. The eight new bounded checks do not establish complete level, combat or powerup coverage; this checkpoint prioritizes playable unlocks.

Work still in progress includes lag and sprite flicker, remaining character implementations, dedicated audio, some animations/HUDs, broader collision checks and complete campaign/powerup coverage. “Playable” means selectable in the development checkpoint; it is not a claim that every character or level has passed the full audit. Adaptations for SMB's levels and NES controls also mean the project does not promise exact original-game or Crossover 2.02 behavior for every character.

For detailed records:

- [Earlier checkpoint history](docs/development-checkpoints.md)
- [Architecture and provenance](docs/architecture.md)
- [Source comparison notes](docs/reference/parity.md)
- [Checkpoint source archives and QA](docs/qa/checkpoints/2026-10-30/)
- [Recorded roster playthroughs](docs/qa/current-roster-progress-2026-10-27.json)

QA results apply to their recorded ROM hashes. A passing older test does not certify a later build.

## Report a bug

[Open an issue](https://github.com/kandowontu2/SMB-Crossover/issues) with:

- Character and alternate, Easy/Hard mode, level and mapper target.
- Emulator/version or the hardware and flash cartridge used.
- Steps to reproduce, expected behavior and what happened.
- A screenshot or short clip, and the ROM hash from its build receipt if available.

## Repository map

| Folder | Contents |
| --- | --- |
| `src/`, `inc/` | Game code and assembly includes. |
| `chr/`, `audio/` | Prepared graphics and audio. |
| `tools/`, `tests/` | Builders, conversion tools and emulator checks. |
| `docs/` | Architecture, research, provenance and checkpoint QA. |
| `Player Guide/` | Illustrated guide and editable source material. |

## Credits

The original game teams, Exploding Rabbit, SMB1Base, ROM-hack authors, sprite artists and rippers, and audio and tool contributors are listed in [CREDITS.md](CREDITS.md).
