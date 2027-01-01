# Simultaneous co-op playtest

These controls apply to the private MMC5 co-op candidate. The Downloads nightly still uses the solo menu.

## Partner and death playtest

**Character meters** now have room beside the two scores. Zelda II Link shows the selected spell and experience above HP and MP. Sypha shows health and hearts above the weapon name. The [14 opening checks](coop-meterrows-gate.json) used Mini Mario as P2. These meter positions apply to solo play inside the private build as well. Separate P2 ability meters still need work. Rogue Dawn’s energy and Mega Man’s starting weapon were absent in the opening checks.

**Ship leads** put the score and coin count next to P1’s name. The [four ship openings](coop-shipheader-gate.json) keep the full second row for the upgrade bar. The Parodius ships use SPD for speed to preserve the alphabet for both players. Two Vic Vipers can fire together. P2 still lacks the full upgrade system.

**P2 Mini Mario** keeps his small collision box after a mushroom. The [stock 1-1 route](coop-progress-mini-stock.json) checks the next block from below. A [separate test layout](coop-progress-mini-height.json) puts a flower in reach and checks two simultaneous shots while P1 stays small.

Both controllers should give a character the same moves and upgrades. Selection and stage clears alone do not establish that. Compare the same action on each controller with the same power level and terrain, then repeat with two copies of the character to check that one player's state cannot overwrite the other's.

**P2 Mega Giant Mario** now uses P1's terrain sweep. Walk right into the first pipe in 1-1 to break it. [Mesen tests](coop-sweep-gate.json) cover Mario, Mini Mario and Mega Giant Mario as P1. The P2 Giant lives portrait uses the same idle tiles as P1 Giant.

**Two Mega Giant Marios** can play together. Select Mega Giant Mario for P1 and confirm the same choice on controller 2. Both players share the available sprite slots, so parts of each body can flicker. The [Mesen checks](coop-giantlead-gate.json) also cover Giant and Mini in both player orders.

**P2 block hits** now use the side of the head that touched the block. Try jumping with only one shoulder under the first coin block in 1-1. The [Mesen checks](coop-ceiling-gate.json) confirmed the block at X 256 bumps from either side.

The [co-op lives screen](coop-card-gate.json) shows P1 on the left and P2 on the right. Each counter includes the current life. P1 keeps the original lives portrait. P2 uses the gameplay sprite, so matching characters can differ in size or color.

**The top two rows show P1’s name and score. The next two show P2’s.** The coin counter is shared. Turn off vertical overscan cropping in your emulator if the top name is hidden. In the [World 1-1 test](coop-dualhud.json), Mario earned 20 points from a coin block and Mini Mario earned 1,000 from a mushroom. Both totals stayed visible. Character-specific meters, shell chains and end-of-stage bonuses still need review.

**Rygar on controller 2** can hold Down and tap B to throw the Diskarmor seven pixels lower. Rygar uses the short collision box while crouching and the tall one while standing, even before a mushroom. The [checks](coop-discfast-gate.json) cover both directions with Leonardo leading in Mesen and simulated enemy contact on terrain and a lift. The [latest replay checks](coop-postail-gate.json) recorded seven lag frames standing and eight crouching, down from eight and nine on the previous build.

With Leonardo leading, the [standing throw](coop-rygar-goomba.json) and [low throw](coop-rygar-goomba-low.json) each defeated the first Goomba in 1-1. Both retracted before Rygar touched the enemy. These tests used controller inputs on the private Giant block build.

The [moving platform test](coop-rygar-lift.json) used a single native lift in a cleared 1-1 test room. With Mario and Luigi taking turns as P1, Rygar stayed 12 pixels from the lift’s left edge for 270 sampled updates in each run. He threw the Diskarmor low on both sides of the reversal and then threw it standing. The test room is separate from the playable level.

Open `build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes`. Press Start on controller 2 at the title. Choose P1 first, then use controller 2 to choose P2. Press Select to cycle alternates and A or Start to confirm. Both players may select the same character. Both controllers can choose any of the 102 characters. P1 sets the soundtrack. Starting with controller 1 launches solo play.

**Stars belong to the player who picks them up.** When P2 collects a star, their sprite flashes for roughly 12 seconds. During that time, running into a Goomba defeats it. Falling into a pit still costs a life. P1 retains control of the soundtrack. The [pickup tests](coop-star-gate.json) and [sprite checks](coop-flash-gate.json) use a test version with a star in the first mushroom block in 1-1. The private playtest keeps the original block contents.

**On an EverDrive N8 Pro**, copy the private folder with the matching `.nes`, `.rbf` and license together outside EDN8. Open the NES file fresh. The mapper comes from the supplied Planet Mario MMC5 ANS Test 6 folder. Its [bus simulation](coop-edn8-bus.json) covers all 16 RAM banks, the co-op loader's six pages and every sprite page. The physical N8 Pro still needs testing. Mesen uses the NES file by itself. Old save states are incompatible with the expanded RAM layout.

**Vic Viper, Octopus, TwinBee and Pentarou** use the D-pad for eight-way flight. Release it to hover. Hold **A** to fire. P1 determines the scrolling rules.

**P2 can buy Speed Up with B.** Have Mario hit the first mushroom block in 1-1 and fly through the mushroom once it emerges. Press B to spend it. The [four ship tests](coop-shiplink-gate.json) measured 21 pixels in 14 updates after purchase. P1 stayed small.

**P2 Vic Viper** uses his native weapon slots. Save pickups before pressing B to select Missile (2), Double (3), Laser (4), Option (5) or Shield (6). The [weapon checks](coop-vic-weapons-openings.json) started each test with a meter selection and verified that P1 kept the base weapon.

**Vic’s Shield** starts with five charges. In the [four ship tests](coop-shipguard-gate.json), each P2 ship spent one shield charge on the first Goomba and kept flying. The same collision without protection killed P2. Vic’s test supplied the meter selection before purchase. Octopus, TwinBee and Pentarou started with test charges inserted directly into their counters. Getting those shields in ordinary play remains unverified.

**Octopus, TwinBee and Pentarou on controller 2** now use their native weapon logic. In [1-1 tests](coop-pn-fire-gate.json), each shot the first Goomba, collected the mushroom and bought Speed with B. In separate tests starting with the shield cell highlighted, B activated the shield on P2 alone.

The [12 additional purchase tests](coop-pn-purchases.json) covered four other meter positions for each ship. Both players pressed B, but only P2 had a selection. Only P2 gained the weapon. These tests supplied the highlighted cell and counted active objects while both players fired.

[All four P2 ships](coop-vic-blocks-gate.json) can shoot the first coin block, break the next brick and release the mushroom behind it. [P2 Scrooge](coop-ship-blocks-gate.json) can break that brick with Down+B from above. These 1-1 tests used Mario on controller 1.

**P2 Vic Viper** can earn a capsule by shooting three Goombas. Fly into the drifting capsule and press B to buy Speed. In the [1-1 capsule test](coop-vic-reward-gate.json), Vic collected it between the third and fourth pipes while Mario stayed small.

**P2 ship shots** can defeat Buzzy Beetles and Bullet Bills. Vic gets capsule credit only for a defeated enemy. [Eight Mesen tests](coop-ship-fixtures.json) replaced the opening Goomba with each enemy for all four ships. The playable build retains the Goomba. [Additional checks](coop-ship-immunity-gate.json) cover Vic’s Speed purchase in 1-1 and Bowser’s damage handling in CPU tests.

Podoboo still absorbs a shot. Vic's capsule uses a single pose. The Parodius ships need their own weapon artwork and enemy drops. A visible P2 bar, Big Bell and projectile protection remain open.

**Fly over solid terrain even with Shield.** Both controllers crash on contact with a solid wall, including during the brief protection after an enemy hit. The [terrain checks](coop-vic-terrain-gate.json) cover both shield states against the first pipe in Mesen and compare all 256 tile IDs with Down released in CPU tests. Flagpoles, axes and side entrances bypass crash damage. Triggering those transitions with each ship still needs testing.

The [sprite checks](coop-vic-fire-gate.json) inspect the first projectile tile in sprite memory. Busy frames can skip the partner redraw, especially with two ships. These checks do not measure the final pixels after the NES sprite limit.

The first partner ship update copies and checks the ship code in a separate RAM bank. This costs about 18 NTSC frames of CPU time. The [older stage clears](coop-fleet-gate.json) predate this change.

**Coverage.** The [expanded menu and controller checks](coop-expanded-gate.json) cover all 10,404 menu combinations in simulation and the 55 newly available partners in Mesen with Mario leading. This revision uses 128 KiB WRAM. If banks 4 and 12 mirror each other, the startup check leaves solo input active. The title still shows the co-op hint in that case.

In the [ship movement checks](coop-shipmotion-gate.json), P2 keeps a steady screen position during automatic scrolling with another ship. The four ships start at one pixel per update along a straight path. Vic Viper requests repeat fire every 20 updates. The Parodius ships request the first repeat on held update 64 and subsequent repeats every 64 updates.

The [diagonal flight checks](coop-shipfraction-gate.json) found matching movement on both controllers in open air, including all four diagonals and reversals. Octopus, TwinBee and Pentarou move 181/256 of a pixel along each axis per diagonal update. Vic Viper moves one pixel along each axis. The compact partner graphics tables add up to 86 CPU cycles per ordinary sprite piece in the coordinate calculation. Full-stage timing remains unverified.

**Quick Man** now keeps his movement state separate from P2’s projectile positions. In the previous co-op build, he could freeze shortly after the level started. The [Quick Man checks](coop-quick-gate.json) cover a matching pair, Donkey Kong and Vic Viper as partners, Mario with Quick Man on controller 2, and solo play. The [55 matching-pair checks](coop-quick-doubles.json) cover selection and the opening of 1-1, including names, movement, landing, P1 music ownership and P2 graphics pages.

**Pit and GB Pit on controller 2** can hold A during a fully powered jump for up to 60 updates of lift. Release A or hold Down to stop using fuel. Landing restores it. Flight is disabled underwater. The [powered tests](coop-pit-lift.md) used a test build that supplied the power tier.

**Celeste Mario and Madeline on controller 2** stay small after powering up. After the first power-up, press toward a wall in the air to slide. Add Up to hold your position. Press A to kick away. Holding Up during the kick costs extra stamina. Landing restores stamina. The [wall checks](coop-wall-gate.json) include tests at the second pipe in 1-1.

At full power, tap B and aim with the D-pad to dash in eight directions. With no direction held, you dash the way you face. Landing restores the dash. You can adjust your aim during the first four updates. The [dash tests](coop-dash-gate.json) cover powered starts and separate regular level runs. P2 still uses standard land movement, whole-pixel dash speeds and the regular jump sprite for wall moves.

The [combined playtest checks](coop-body-gate.json) cover those four partners with Mario and Luigi leading through 1-1 and into 1-2. Power-specific tests are separate from the level clears.

**SMB3 Mario, Luigi, Peach and Toad on controller 2** use their small walking and jumping sprites. Holding B keeps the animation going. The [movement checks](coop-walk-gate.json) cover the opening of 1-1 with and without B held. Suit graphics and individual abilities still need work.

**Mini Mario on controller 2** now shows the same idle, walk and jump tiles as P1. Holding B keeps the walking animation active. The [matching pair and held-button checks](coop-tiny-gate.json) cover the opening of 1-1. After a Fire Flower, tap B for up to two [bouncing fireballs](coop-bounce-gate.json). P2 uses the standard Mario fireball graphic and shared movement.

**Bub, Bob, Kamikaze Mario, Karnov and Supermaaa Mario** now walk and jump using tiles from their P1 gameplay sprites. The [matching pair tests](coop-runs-gate.json) cover the opening of 1-1. P2 Supermaaa Mario has a fixed torso length.

**Kamikaze Mario on controller 2** uses Mario’s land controls. Hold B to run and hold A for a higher jump. After collecting a Fire Flower, tap B to fire up to two shots. If you were already holding B when you picked up the flower, release it and press again. Losing fire power lets existing shots finish. The [firing checks](coop-costume-gate.json) cover power changes and running. The [new fireballs](coop-bounce-gate.json) bounce off the ground. The [movement tests](coop-guestsmb-gate.json) matched P1 Mario’s jump height and measured up to two pixels of horizontal drift after reversing and running. P1 Kamikaze still moves differently.

**Mega Giant Mario on controller 2** defeats enemies vulnerable to star power on contact. Walk into bricks to smash them or into question blocks to release their contents. The [1-1 test](coop-giantcrush-gate.json) recorded seven hits and a mushroom for P2. He can trigger one block per eligible redraw. Hold Down on the ground to crouch and lower his reach. P2 still uses ordinary terrain collision for pipes and floors. If the lead is using the required graphics page or fewer than eight sprite slots remain, the mixed pair temporarily uses the small body and reach. Mega Giant Mario still uses shared guest shots.

**Sonic and Super Sonic on controller 2** use the same [graphics pages](coop-banks-gate.json) as their P1 counterparts. Both turn when you change direction. They still use a standing pose and the shared partner palette.

**Character selection** now restores P1’s graphics mode after P2 confirms. Choosing Kamikaze Mario, Sonic or Super Sonic on controller 2 used to change Mario’s graphics on controller 1. The [selection checks](coop-skin-gate.json) cover all 10,404 combinations in simulation and those three pairings in Mesen. Kamikaze’s five small-body poses use his own graphics.

**Rash and Zitz on controller 2** now walk and jump using four original poses. They share the partner movement timing, colors and basic attack. The [pose checks](coop-toads-gate.json) cover both facing directions with Mario leading and with two players choosing the same Battletoad.

**Wrestlers on controller 2** now use their full gameplay sprites. Hulk Hogan, Bam Bam Bigelow, Honky Tonk Man, Randy Savage, Ted DiBiase and Andre the Giant have an idle pose and two walking poses. Jumping reuses the longer stride. The [opening tests](coop-ring-gate.json) cover each wrestler with Mario leading and both players choosing the same wrestler.

**Donkey Kong Jr., Shinobi, Thomas and Metal Storm** use [movement frames from P1](coop-stride-gate.json) on controller 2. Thomas reuses a walking frame in the air. Metal Storm uses poses that fit on a single graphics page for standing and jumping.

**Current limitations.** The 55 new partners use a shared palette and provisional abilities. Thirty-four have multiple poses including Giant. The other 21 move using their standing pose.

**Kirby on controller 2** can hold Up to inflate and rise. Release Up to descend. B currently fires the shared ranged shots. Inhale and copy powers are still pending. The controller tests cover flight with Mario, Luigi, Kirby and Meta Knight leading, plus a 1-1 clear and 1-2 reentry with each brother. The earlier flight build covered 4,794 menu pairs, including 47 matching pairs. See [the flight checks](coop-flight-gate.json) for the exact private build and [the preceding checks](coop-partner-gate.json) for earlier tests.

Mario/Mario and Luigi/Luigi each reached 1-2 twice on the ship build. One route tested P1 losing a reserve and rejoining. A second route kept P1 on the first life. P2 lives were not counted on those routes.

With reserve lives available, a defeated player rejoins beside the survivor with temporary protection. Losing both players restarts the stage. The two brothers passed both survivor orders and the team restart in Mesen. The assembled reserve debit was tested separately in both directions. P2 disappears during the delay and P1 uses the native death arc.

Each player starts with two reserves. A 1-Up goes to the player who picks it up. P2 receives the life immediately, while P1 receives it during the native points popup. The 1-Up test replaces the contents of the first mushroom block and checks both collectors with Mario/Mario, Mario/Luigi, Luigi/Mario and Luigi/Luigi.

On the [unmodified co-op build](coop-live-growth-gate.json), P2 opened the first mushroom block in 1-1. Only the player who caught the mushroom grew, even when both chose the same brother. All four pairs passed with either player catching it. When P2 grew, a second jump broke the nearby brick.

P2 can press Start to continue after running out of lives, then rejoin P1 with two fresh reserves. The starting-reserve fixtures check borrowing in both directions and P2 continuing with mixed and identical brother pairs. The movement compactor saves 67 bytes, which supplies this continue helper within the existing movement allocation.

If P1 runs out of lives, P2 can keep scrolling, enter pipes and take the flag alone. Stand over the center of the fourth pipe in 1-1 and press Down. In the underground room, walk right into the exit pipe. The timer pauses while P1 is out. Press Start on controller 1 to bring P1 back alongside P2 with two reserves.

In Mesen, Mario and Luigi each finished 1-1 alone on controller 2 and kept moving in 1-2. The [shortcut runs](coop-shortcut-pipe.json) and [surface runs](coop-survivor-pole.json) used zero starting reserves to trigger the last-life case. Separate runs checked P1 rejoining and normal two-player clears.

**When P1 is out of lives**, P2 stays visible during the flag slide, castle walk and 1-2 entrance. The [before](coop-visual-pole.json) and [after](coop-sdraw-pole.json) traces compare both Mario/Luigi orders. The [checks](coop-sdraw-gate.json) cover sampled sprite positions and background priority on the surface route. The [shortcut](coop-sdraw-pipe.json) also reached 1-2. Other characters have only been checked for sprite output in simulation during these transitions.

In the [powered shortcut tests](coop-survivor-power-gate.json), P2 received fire power once at pipe entry. Both brothers kept it through the underground room. With no damage, P2 could fire two shots in 1-2 after P1 rejoined small. Taking a hit on the surface left P2 big and unable to shoot, even after the stage change. These tests skip the initial item pickup.

## Land physics playtest

Open `build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes` for the movement revision. Mario, Luigi, Toad and Mario the Tank use standard SMB land movement. Peach shares the movement tables and can hover for up to 60 updates by holding A near the apex. This follows Super Duper Mario Bros. 4P v44 and v45.

To choose **Mario the Tank** as P2, highlight Mario and press Select on controller 2 until the name appears. Hold B to keep firing up to two bouncing shots, even before collecting a Fire Flower. P2 uses the standard Mario body without P1's flashing shoes.

The physics checks compare 211 updates per input sequence for each of the five matching pairs. They cover walking, reversing, running, tapped jumps and held jumps. Both brothers cleared 1-1 as leads with Mario, Luigi, Toad, Peach, Mario the Tank and Sunny as partners. The full-roster results below apply only to the earlier playtest.

## Full-roster 1-1 playtest

Use `build/coop-local/SMB-Crossover-2P-MMC5.nes` to play the version covered by the following results. The newer physics playtest adds independent P2 activation of two platform types.

All 102 leads started in Mesen with Mario and Luigi as partners, for 204 openings. The guest checks cover P1 identity and music routing, P2 sprite data, movement in opposite directions, jumping and landing. The four brother pairings use separate input and identity checks. The menu simulation accepted 4,488 pairings and rejected 5,916 locked choices. See [the coverage summary](coop-opening-coverage.json) for the exact ROM hash and test scope.

On the private physics ROM with the restored fourth row (SHA-256 `a49f260fe15dc09341d870e23f53a9e8f2ed54eb3a35e2345fbfb1d8f257a2b2`), Mario and Luigi each led all 44 selectable partners through 1-1. All 88 controller runs reached the pole and resumed with both players active in 1-2. The lead finished on the first life in 56 runs and used retries in 32. P2 can respawn independently. These counts track P1 life changes only.

The stage queue checks the digest and partner identities across the full set. Run `python -B tools/audit/run_bounded_build_v1.py --output build/madeline-1226 --resume --max-files 1 --timeout 600 -- python -B tools/audit/coop_stage_queue.py` to audit the receipts with the existing unfinished runner directory. Pass a small batch size after the script name to replay missing routes. The controller adjusts jump timing around the shelf, pipes and stairs. It never writes player positions or grants lives.

## Taking the high route in 1-2

P2 can ride the rising elevator near the end of 1-2. Let go of A after landing, then run right and jump again near the edge to reach the roof. All five warp checks require Mario on controller 2 to ride the lift at world X 2476 and land on the roof.

P2 also rides horizontal platforms and both halves of the small paired lifts. The Mesen checks in `coop-carry.json` and `coop-pairlift.json` use a cleared 1-1 room with a single native platform actor. Both brothers took turns as P2. The tests cover a reversal without horizontal drift and a transfer between the two rising platforms. The special spacing in the World 2 and 5 water rooms has only been checked in simulation.

In the physics playtest, P2 can start a stationary right-moving platform and trigger a drop platform. In both tests P1 waits short of the platform and P2 jumps onto it. The test room places one existing platform at world X 304 (left edge), Y 144 (initial top). The tests check that P2 rides to the right or descends to solid ground. These fixtures do not add platforms to the playable level. See `coop-rightlift.json` and `coop-droplift.json`.

Hold Up with Kirby or a ship to fly above the ceiling bricks. Follow the roof to its end, descend through the opening, then steer left over the rightmost pipe and hold Down. With a ship, start steering left as you descend to counter auto-scroll. You can still crash into the far wall.

In Mesen, Kirby and all four ships entered the World 2 warp pipe with Mario as P2. The test changes the opening area byte to start directly in the 1-2 underground room. It checks the pipe transition and destination selection. P2 can fall and rejoin during the crossing. See `coop-warp.json` and `coop-warp-ships.json`. The playable build starts normally in 1-1.

The shared P2 collision routine allows movement above the top brick row and still blocks jumps into it from below. Mike, the Ice Climbers and the River City characters also have more headroom as P1. Their warp routes remain untested.

## Starting a game

1. Connect standard NES controllers to ports 1 and 2. Press Start on **controller 2** at the title.
2. When the prompt says **P1**, use controller 1 to choose the lead. Press A or Start to confirm.
3. When the prompt says **P2**, release Start and use controller 2 to choose a partner. Select cycles alternates. Confirm with A or Start.

P1 sets the soundtrack. The players can pass through each other. When P2 trails at the left edge, the camera stops and P1 can walk [three more tiles](coop-room-gate.json) past the midpoint before waiting for P2. When P2 leads, they can walk to the right edge while P1 catches up. Falling into a pit or taking damage can still bring P2 back to P1.

To use two different characters in one slot, press Select on controller 2 after P1 confirms. For example, P1 can keep Rogue Dawn and P2 can switch to Samus.

To play as two Marios or two Luigis, confirm the same choice on controller 2 without pressing Select. P2 uses a separate sprite palette. The opening and stage checks are in `coop-mirror.json` and `coop-mirror-stage.json`.

Vic Viper, Octopus, TwinBee and Pentarou have automatic scrolling as P1. Their camera waits at the left edge for P2. Hold Right on controller 2 to let it advance. See `coop-camera-ships.json` for the stop and restart checks. The simultaneous weapons test in `coop-vehicles-fire.json` gives P2 fire power at the start of the test.

## Earlier full-roster playtest

All 42 supported partners reached 1-2 with Mario and Luigi leading, including Mario/Mario and Luigi/Luigi. Of the 84 final controller runs, 70 finished on the first life and 14 used a retry. These tests check that both players are active again in 1-2. P2 can respawn during a run. The totals in `coop-menu-matrix.json` count P1 life changes and exclude earlier attempts used to adjust the controller inputs. See `coop-camera.json` and `coop-camera-reverse.json` for the separate tests with one player standing still.

Use Left and Right to move and A to jump. Tap B for each shot. P2 can have two shots in flight. Changing aim leaves shots already in flight on their original paths.

| Partner | What to try |
| --- | --- |
| Mario, Luigi | Collect a mushroom and a flower, then tap B to throw fireballs. Luigi jumps higher. |
| Leonardo, Raphael, Michelangelo, Donatello | Use Select on the Turtle slot to switch partners. Face an enemy and tap B to strike. The four weapon poses share a melee hitbox. |
| Popo, Nana | Press Select on the Ice Climber slot to switch between them. Jump with A and tap B to swing the hammer toward an enemy. |
| Toad, Peach | Try the same jump with both partners. Hold A through the apex as Peach to hover for up to 60 gameplay updates. |
| Mega Man, Proto Man | Fire forward on the ground or while jumping. |
| Samus | Hold Up and tap B to shoot vertically, including while moving. |
| Bill, Lance | Tap B to fire. After a mushroom, hold B for automatic fire. Aim with the D-pad, including diagonals and straight down in midair. P2 can have two shots on screen. The flower tier still uses single shots. |
| Link, Zelda II Link | Press Select on Link to switch versions. Tap B to thrust in the direction Link faces. The first part of the swing reaches farthest. Release and press B again for the next attack. Zelda II Link uses his own sprites and shares the partner sword controls. His RPG progression and spells are unavailable on P2. |
| Simon Belmont | Tap B to whip. Face the target before attacking. The tip reaches farther than Link's sword at the start of the swing. P2 uses the basic whip without subweapons or upgrades. |
| Pit, GB Pit | Press Select on Pit to switch versions. Tap B to shoot forward or hold Up and tap B to [shoot straight up](coop-arrows-gate.json), even while moving or jumping. Two shots can travel together. At full power, hold A during a jump for up to 60 updates of lift. Landing refills it. Both versions use the shared ring graphic. |
| Rygar | Tap B to throw the Diskarmor. After a short windup it extends and retracts four pixels per update, following you as you move and jump. Reach starts at 40 pixels, increases to 64 with a mushroom and reaches 88 with a flower. Contact with an enemy or wall starts the return. Release B and press again after the catch. |
| Bass | Hold B for rapid fire at any power level. Aim straight up or combine Up or Down with Left or Right for diagonals. Down alone fires diagonally in the direction you face. Two shots can be active at once. Special weapons are pending. |
| Ryu | Move down to the second row. Tap B to fire forward, including during jumps. His solo weapons and special moves are pending. |
| Sophia III | Hold Up and tap B to fire straight up, even while moving or jumping. Release Up and tap B for a horizontal shot. Both shots [keep their direction](coop-cannon-gate.json). The cannon still uses the shared ring graphic. |
| Scrooge McDuck | From Mario, press Down once. Tap B to swing the cane. Face a [brick or question block](coop-swing-gate.json) and swing as you jump alongside it. Release and tap again for the next swing. Hold Down+B to bounce off the floor or [rebound higher on a successful stomp](coop-pogo-gate.json). Aim the center of his feet at a [brick or question block](coop-cane-gate.json) to strike it from above. Release to stop bouncing. Underwater, use A to swim. Select switches to Darkwing Duck. |
| Chip, Dale | On the second row, highlight Chip and press Select to switch to Dale. Either can lead while the other joins. Tap B to fire the shared ring. Picking up and throwing boxes is pending for P2. |
| Mike Jones | Highlight Mike at the right end of the second row. Tap B to throw one yo-yo. It follows your hand as you move, jump or turn, using the [solo 12-step throw](coop-yoyo-gate.json). Release B and press again after catching it. This version uses the shared ring graphic. The tether, weapon upgrades and secondary items are pending. |
| Jay McCray, Steve Hermann | Press Select on Mike to cycle through Jay and Steve. Tap B to fire forward on the ground or in the air. Both use their own sprites and the shared two-shot attack. Jay’s weapon selection and Steve’s punches and bots are pending for P2. |
| FF Fighter, White Mage, Black Mage, Thief | Highlight the sixth slot in row three and press Select to cycle classes. Tap B to fire a ring on the ground or in the air. All four use their own walking, jumping and attack sprites with outlines. They share the same two-shot attack. Class-specific magic, melee attacks and upgrades are pending. |
| SMB2 Mario, Luigi, Toad, Peach, Imajin, Lina, Papa, Mama | Highlight the first slot in row four and press Select to cycle all eight. Jump with A and tap B for ring shots. Hold B to [run faster](coop-pace-gate.json) as one of the four SMB2 characters. Imajin, Lina, Papa and Mama keep their walking speed while firing. Hold Down while standing still for 60 gameplay updates, then press A for a [charged jump](coop-superjump-gate.json). You can release Down after charging. Moving sideways cancels the charge. Hold A through the apex with SMB2 Peach or Lina to float for up to 60 updates. Lifting and throwing are pending. |

Underwater, tap A on controller 2 for each stroke. Holding A lets P2 sink again.

P2 can collect coins by passing through their centers. Both players share the coin counter. The controller test in `coop-coins.json` puts three coins at ground level in 1-1 and checks the return trip for duplicate credit. Underwater coins and the second block-buffer page have separate simulated checks.

## Opening coverage

Mesen started all 102 leads with Mario and again with Luigi as the partner, including both matching pairs. These 204 opening tests used controller input to check independent movement and P2 jumps and landings. The 100 guest leads also have checks for the selected music owner and P2 sprite presence. The two brothers have separate crossing and matching-pair checks. This covers the opening of 1-1, not every stage or every combination of two guests.

## Remaining checks

Mario and Luigi each reached 1-2 with all four Final Fantasy partners in Mesen. Luigi with White Mage lost one life. The other seven final routes kept all lives. These controller tests verify the partner's graphics pages and lead music owner on reentry. They do not verify every class pairing or hardware playback.

All 16 final SMB2 and Doki Doki Panic partner routes with Mario and Luigi reached 1-2. Mario needed a checkpoint retry with Toad, Imajin and Papa. The checks cover reentry, not a full 1-2 crossing.

Mesen reached 1-2 with Mario and Luigi each leading Samus, Bill and Lance. Luigi with Lance lost one life. The stage checks verify the lead, music owner, P2 identity and graphics page mappings during reentry. See `coop-stage-samus.json`, `coop-stage-bill.json` and `coop-stage-lance.json`.

The [current menu matrix](coop-expanded-source.json) checks A and Start for each pairing and restoration of the saved P1 identity. The [opening tests](coop-expanded-openings.json) use real controller inputs to verify the 55 added partners with Mario leading. Full game coverage of every pairing remains open.

Mesen verified independent and simultaneous strokes in both Mario/Luigi orders on an earlier build. The test ROM redirects the opening area to the 2-2 water room, so the entry pipe and full crossing remain untested. See `coop-swim.json`. Separate simulated checks cover 41 movement IDs, three form values and four gravity phases. Pit and GB Pit share a movement ID.

The Chip and Dale opening test in `coop-cd-pair.json` switches P2 to the other character and checks P1's variant and music owner in both orders. The stage tests in `coop-stage-chip.json` and `coop-stage-dale.json` use Mario and Luigi as leads.

The Jay and Steve opening test in `coop-js-pair.json` checks both orders, including the lead's music owner and the partner's physical graphics page. Expect slowdown with this pairing. A short B tap can be missed, so hold it for a few frames and release it between shots.

The paired Pit test in `coop-pit-pair.json` checks both selection orders. It verifies that switching P2 leaves the lead's variant and music owner intact. The GB Pit checks include graphics pages 808, 809 and 812, covering the distinct third walking frame.

Partner support is partial. The roster, special moves, weapon upgrades, palettes, collision coverage and campaign tests are unfinished. The aiming tests cover two active shots, camera motion and independent P1 fire. They do not establish full visual parity. Bill and Lance still use a shared airborne pose for different firing angles. Scrooge uses the shared melee reach and stomp rules. His pogo still uses ordinary stomp eligibility. The downward block strike needs a landing. His horizontal swing stops registering hits after the first enemy or block.

The 1-1 controller test records each life change and checkpoint restart in `coop-stage.json`. Check both fields before calling a run deathless. The shell and Spiny tests change the opening enemy in a test ROM. Their results are separate from normal level play.

### Mega Giant Mario on both controllers

In [the paired opening test](coop-dual-giant.json), each Giant had two graphics pages and independent poses. The game rotates the visible columns to share limited sprite slots. Expect flicker, particularly where the players overlap. The test measured sprite entries and page selections on 79 redraws. It did not measure which pixels survived the NES scanline limit.

The [qualification report](coop-dualgiant-gate.json) records the CPU and emulator checks. The older `coop_giant_probe.reproduce()` reads the original failure on 8b1367d6.
