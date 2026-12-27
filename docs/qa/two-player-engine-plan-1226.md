# Simultaneous two-player engine plan — December 26

This is a read-only architecture audit, not a kernel, allocation grant or gameplay qualification. The target is one shared stage/camera, sequential P1 then P2 roster selection, P1 music, and no player-to-player blocking or damage. The first usable implementation should be a limited pair before promising arbitrary roster combinations.

Audit ROM snapshot: Downloads nightly SHA256 `2800d2c9f80ed4e35681590a88b6c36359a73886bc1f68dfa128aadf1501e947`, NES2 header `4E45531A4080510800000A0000000000` (expanded MMC5, 64 KiB WRAM). Music delivery is advancing separately; rebind these entry preimages to the final nightly before producing co-op code. No stable on-demand component was changed. No emulator, ROM, capture or historical tree extraction was used.

## Reusable infrastructure and the existing 2P distinction

- [OAM/input reader](../../src/reset.s#L911) samples both physical ports: $4017 becomes SavedJoypad2Bits $DD, $4016 becomes SavedJoypad1Bits $DC. The current ROM has the complete 43-byte reader at physical PRG127:E000..<E02B. Ordinary NMI reaches it after DMA; the lag-NMI branch runs audio and retains old video without this poll. [IdleLoop](../../src/game.s#L4) can then run one catch-up GameLoop with the previous input sample.
- [GameCoreRoutine](../../src/game.s#L199) reads CurrentPlayer $0758, loads $DC,X, then overwrites master SavedJoypadBits $DC. This is controller selection for ONE actor, not two actors. Snapshot both raw pads before any P2 pass can overwrite P1's byte.
- [NativeRareTransposePlayersCore](../../src/bill_native_rare.s#L628) flips CurrentPlayer and swaps exactly seven bytes: OnscreenPlayerInfo $075F..<$0766 and OffscreenPlayerInfo $0766..<$076D (lives, halfway, level, hidden 1-UP, coins, world, area). [PlayerLoseLife](../../src/player.s#L363) invokes it after death. Neither motion nor personality state is swapped. NumberOfPlayers $077B is forcibly zeroed by [CrossoverMenuInput](../../src/character_select.s#L15).
- Native score/HUD selectors and two score displays exist. They do not supply a second physical body; some award paths even address Player1ScoreDisplay in both CurrentPlayer branches. [Ice Climbers](../../src/ice_climbers_state.inc) is a one-controller Popo/Nana alternate, not a second host player.
- Existing character movement, terrain probes, collision adapters, metasprite primitives, stage parser and native enemies are reusable behind explicit actor-context boundaries. Generic FarCall is bank transport only; it is not a state switch.
- Scoped source/filename inspection found no wired simultaneous SMB co-op kernel or separate local co-op reference. Jay/Steve “cooperative loading” is a yielding cold loader, not multiplayer. Imported donor routines may contain multiplayer-era names; their P2 integration has not been proved.

Current ROM entry bindings (physical PRG bank, CPU address; first 16 bytes):

| Reader | Bank:PC | Preimage |
|---|---|---|
| OAMandReadJoypad | 127:$E000 | `a9028d1440ad7a078d0120a20186dc8e` |
| GameCoreRoutine | 126:$839A | `ae5807b5dc85dc202be0208f858dde06` |
| NativeRareTransposePlayersCore | 9:$BDF4 | `38ad7b07f021ad6607301cad58074901` |
| PlayerCtrlRoutine | 1:$A0C3 | `a50fc90bf04fad5307d020a4a4d00fad` |
| PlayerMovementSubs | 1:$A5D7 | `ad0260d0128d6a01a9be8d6c01a9bf8d` |
| PlayerGfxHandler | 1:$A2CD | `48ad0260c929d01ead0760d01968b02c` |
| DrawAllMetasprites | 4:$A000 | `206b83ad0260c903b00d4a90034c29b8` |
| AudioUpdate | 127:$F05D | `ad450148a9e08d15514cb9bc20eca44c` |

## Required actor context: concrete worklist, not a free RAM claim

The linked symbol packet is the existing scoped authority in audit_lives_roster_names_1214.py. These fields identify 65 native working bytes including the four-byte player bounding box. Some derived fields can instead be recomputed; this is a conservative worklist, not a proved minimal save block. Adjacent enemy, terrain and global bytes must not be copied accidentally.

| Category | Exact current fields |
|---|---|
| Native control and coordinates | GameEngineSubroutine $000F; Player_State $001E; Player_MovingDir $0045; Player_X_Speed $0046; Player_PageLoc $005C; Player_X_Position $0075; Player_Y_Speed $008E; Player_Y_HighPos $00A4; Player_Y_Position $00BD; PlayerFacingDir $053E |
| Input edges | A_B_Buttons $0558; Up_Down_Buttons $0559; Left_Right_Buttons $055A; PreviousA_B_Buttons $055B |
| Derived body/render state | Player_Rel_XPos $0571; Player_Rel_YPos $057C; Player_SprAttrib $0587; Player_OffscreenBits $05A0; Player_CollisionBits $063C; Player_BoundBoxCtrl $0645; PlayerGfxOffset $06D3; PlayerMetasprite $06E1; PlayerVerticalFlip $06FA |
| Motion and animation | Player_X_Scroll $0701; Player_XSpeedAbsolute $0702; FrictionAdderHigh $0703; FrictionAdderLow $0704; RunningSpeed $0705; SwimmingFlag $0706; Player_X_MoveForce $0707; DiffToHaltJump $0708; JumpOrigin_Y_HighPos $0709; JumpOrigin_Y_Position $070A; VerticalForce $070B; VerticalForceDown $070C; PlayerChangeSizeFlag $070D; PlayerAnimDirection $070E; PlayerAnimTimerSet $070F; PlayerAnimCtrl $0710; JumpspringAnimCtrl $0711; FlagpoleCollisionYPos $0712; PlayerEntranceCtrl $0713; FireballThrowingTimer $0714; DeathMusicLoaded $0715; CrouchingFlag $0717; DisableCollisionDet $0719 |
| Native fractions | SprObject_X_MoveForce $05CF; Player_YMoveForceFractional $05E5; Player_Y_MoveForce $0602 |
| Form and control | PlayerSize $0759; Player_Pos_ForScroll $075A; PlayerStatus $075B; JoypadOverride $075D |
| Player timers | PlayerAnimTimer $077E; JumpSwimTimer $077F; RunningTimer $0780; SideCollisionTimer $0782; JumpspringTimer $0783; ClimbSideTimer $0786; InjuryTimer $079B; StarInvincibleTimer $079C |
| Bounding box | $0658..<$065C, four bytes |

The current Mario is not a pure vanilla-state counterexample: [mario_source.s](../../src/mario_source.s#L1) aliases shared guest state. Another 32 identified bytes are MmVX/MmVY/fractions/last speed $68A5..<$68B0 (11); MmJumpReleased $68BF and MmFrictionYActive $68C0 (2); XgIndex $6EB2 plus XgDash..XgWallLock $6EB4..<$6EBD (10); MegaManShotPose $6005 (1); Mario water state $72FF..<$7307 (8). Thus even Mario/Mario has a **97-byte identified worklist before identity, lifecycle, inventory and projectiles**. Scratch can be shared only across completed, non-reentrant actor calls. Injury/power-up/death state (GuestHurt*, GuestPowerup*, MmDeath*), throwing, climbing and scripted entrances still require a complete read-before-write closure before sizing a context.

Each actor also needs its own selected identity/variant, power/health/ammo, previous buttons, source cooldowns, carried object/support reference, attack receipts and owned shots. SelectedCharacter is $6002; MarioVariant is $730A. A menu slot alone is insufficient: X5MenuVariants $5FE0..<$5FF0, Zelda variant $73F8 and other personality fields can select two different forms of the same raw ID. Store a canonical selection record and restore its actual selectors. Do not rerun MenuResolveCharacter every pass as though it were a pure lookup: [CmHostResolveCharacter](../../src/celeste_mario_host.s#L229) can ensure/clear active Celeste state.

Do not duplicate the whole $6000..<$8000 bank. [Mega Man state](../../src/megaman_weapons.s#L36) contains shared enemy HP and 416-byte terrain/coin dictionaries alongside private velocity. [Inventory](../../src/inventory.s#L5) has per-character ledgers and 192 ammo bytes, not per-controller ledgers. Two instances of the same character would otherwise share equipment. World HP, consumed blocks, pickups and stun/freeze remain common; per-attacker hit receipts remain separate.

## Frame boundary and shared-world schedule

Calling GameCoreRoutine twice would also advance enemies, bullets, blocks, cannons, whirlpools, flagpole, game timer, parser, palette rotation and rendering twice. The required split is:

1. Latch both ports and a frame/input epoch once. Maintain independent held/previous/fresh state; catch-up updates must not invent a second press.
2. Advance shared RNG, pause/interval timing and world timers once. Tick both actors' private timers using the same interval pulse. The current [GameLoop timer loop](../../src/game.s#L84) only sees the active scalar timer set.
3. Restore P1; run its control/movement and background collision; save it. Do the same for P2. Separate the camera/transition portions of PlayerCtrlRoutine; calling PlayerMovementSubs alone omits collision, support, pit and lifecycle work.
4. Advance each shared enemy/platform once. Then evaluate body/contact against both actor contexts. PlayerEnemyCollision currently runs within enemy processing, uses one player box and Enemy_CollisionBits bit0. P2 needs a distinct contact latch/receipt; bit1 is not established spare storage.
5. Update each owned attack/shot once, with an owner tag, against shared canonical enemy HP. Preserve native damage/stomp rules. Never place P2 into an enemy slot: current hostile-shot and enemy collision loops could damage it and would consume real world capacity.
6. Resolve one shared camera, then recompute both actors' relative coordinates/boxes. Existing ScrollHandler both scrolls and clamps the active player and clears Platform_X_Scroll, so it cannot simply run unchanged twice.
7. Build one OAM image and one compatible CHR/palette image, then publish the completed frame. Restore the P1 audio view before returning.

World logic itself sometimes branches on SelectedCharacter, e.g. [EnemyMovementSubs](../../src/object.s#L358) and roster stun handling. Merely running the world under P1 would lose P2-induced effects. Those effects need shared status/owner records. Likewise a pickup can be claimed only once even when both overlap; contact order must be deterministic. The native loss/pipe/flag/victory routines change global modes. A team transition arbiter must coalesce them rather than let P2's second pass overwrite P1's decision.

No player-player collision is needed: keep the two bodies outside the enemy pool and exclude both from all friendly attack targets. Shared platforms remain collidable by each player independently.

## Arbitrary roster pairs: actual conflicts

| Existing owner | Concrete conflict |
|---|---|
| Celeste/Madeline, DK, Gimmick, Ice, Sunny and others | Their exclusive active overlays overlap $5C00..<$5C80. Constructors visibly clear all 128 bytes; Celeste host also owns $5FF8..<$5FFE. Swapping raw ID alone destroys the other actor's state. Zelda additionally uses $5E00..<$5E80 and inventory aliases; many alternates share other ExRAM spans. |
| Gimmick | GmNmiClock checks SelectedCharacter, reads master $DC, and modifies $5C37..$5C39 input/clock state during real NMI. A foreground-only memcpy is insufficient, and pinning only P1's identity would stop a P2 Gimmick clock. Design a per-actor clock/input handoff or equivalent event queue. |
| Mini Mario | Its bound resource ledger owns physical WRAM3 $A000..<$BFE0, WRAM2 $C200..<$C2EA, $C300..<$C340 and $D000..<$D400 plus headers. The lease explicitly requires exclusive bank2/3 ownership. |
| Contra Force | Current reserved native images occupy WRAM1/2/3; the PRG78 cold ingress mounts the decoder in invalid WRAM2 $C000..<$C500 and restores it before publication. Existing native input/body are RAM1:B03C/B308; numerical aliases in RAM3 are not equivalent. CF plus Mini is not a pair of independent caches. |
| Arthur and other native cache clients | Existing loaders map physical WRAM2 through $5115 and invalidate/check owner headers. Per-frame cold reload is not a simultaneous-play strategy; both immutable code residency and mutable native state must be separated. |
| Music | WRAM4..7 remain reserved. Prefix-only boot does not release them for player contexts. P2 native SFX must not replace P1's music banks5/6 or restart GuestAudioCharacter. |

The Mini ledger is [the scoped resource grant](allocations/mini-mario-private-resources-1103-v24.json); CF mounting is [compose_cf_resident_mount_1214.py](../../tools/audit/compose_cf_resident_mount_1214.py); original CF mapped readers are documented in [the checked cost binding](contra-force-current-costs-1115.md). These references establish conflicts, not permission to replay old producers.

## OAM, CHR, palettes and P1 music

[DrawAllMetasprites](../../src/metasprite_engine.s#L303) is one-frame infrastructure. It hides the player reservation or entire 64-sprite ring, draws world objects/shots and finally draws object slot0 at a player-specific cursor. Calling it twice erases/overwrites the first body. Refactor a single frame begin/clear, one world draw and two appendable actor draws. Preserve OAM rotation/full-page handling and the original HUD/IRQ arrangement. PlayerOAMReservation returns 16 bytes for Mario, larger reservations for guests, and 96 bytes during the guest death burst; two actors consume real existing capacity and the eight-sprites-per-scanline limit remains.

There are eight sprite CHR windows, not two independent sets of eight. CurrentCHRBank $0147..<$0153 (12 sprite/background values), X5ChrMode $73E0..<$73EC and upper/special/HUD/wide flags form one global publication. [CmDraw](../../src/celeste_mario_render.s#L133) writes slots0..3; other bodies/shots reuse those windows. Copy complete native pose records before changing their C-window data bank; a saved SmPosePtr alone can become a pointer into the other owner's code.

Build a per-pose tile-use/CHR compatibility ledger and remap each actor's tiles into a joint map. Mapping four slots does not prove a pose actually reads all four: census real tiles before declaring a pair impossible. A Mario/Mario prototype could alias existing atlas pages into distinct sprite windows and remap P2 tile references, subject to a 1-1 world/shot/helper reader closure. This is not a grant of “unused upper slots” or new CHR pages. Normal big/small/fire combinations must also work. Four shared sprite palettes require a pair policy; two exact original guest palettes plus enemies/effects may not fit unchanged.

Publication needs its own proof. [Lag NMI](../../src/reset.s#L288) intentionally retains guest CHR, but raw Mario ID0 still calls BankSwitchCHR on a lag frame. NmiDisable=$FF therefore does not alone protect a half-composed Mario/Mario CHR map. Publish joint OAM and CHR atomically with a co-op-ready gate or proved shadow/commit protocol.

P1 music must be pinned at every AudioUpdate, GetAreaMusic, event and backend-selection reader, including an NMI interrupting P2. Lag NMI still executes AudioUpdate. [GuestAudioBegin](../../src/guest_audio.s#L91) detects identity changes and clears native audio/mixer state; ExpandedAudioUpdate can also call CrossoverGraphicsBank afterward. Do not let audio publish P1-only CHR over the joint frame. Separate audio identity/state from active actor identity, or supply a complete P1 NMI view and restore the interrupted P2 view. Filter/merge P2 writes to AreaMusicQueue and EventMusicQueue as well as pinning the driver: a P2 Star or source injury cue must not silently replace the P1 theme. P2 common SFX can use shared queues initially; arbitrary native P2 SFX/backend mixing is a separate compatibility task.

## Selection, milestone and allocation gates

Use a distinct co-op mode and selection phase, not NumberOfPlayers=1. Phase1 accepts P1's edges only; save a complete choice and phase2 accepts P2's edges only. Require release/reset the relevant edge latch between confirmations so held A cannot confirm P2. Do not run the real fresh-game constructor/ChkContinue after phase1. After both choices, initialize both actor contexts and run one shared-world start. Retain existing queue-empty/deferred portrait/name rules. P1's music producer finishes before gameplay publication; P2 setup must preserve that ownership.

**Smallest honest playable milestone:** a clearly labelled Mario/Mario pair with both controllers active in the same 1-1, independent motion, health/forms and enemy contact, P1 music, no mutual blocking/damage, one camera and one world update. Verify normal big/small/fire combinations through the joint atlas mapping; “two small standing sprites” is only an earlier technical probe. Suggested initial team rules are camera advance limited by the trailing player's visible margin, joint checkpoint restart on death, and P1-led pipe/flag exits that move both actors once. These are proposed milestone rules, not an implemented or final arbitrary-pair policy. Then add a compatible second backend, followed by pairwise cache/graphics compatibility; do not expose every roster pair before that matrix closes.

Exact unresolved resource obligations:

1. **ROM:** no kernel, scheduler, selector, context-copy or collision-hook bytes are granted. Assemble a concrete proposal before asking for a sized envelope; size is currently unknown. Old title/demo bytes and live ChkContinue are not established funding.
2. **RAM:** fund the complete second context after read/write closure. The identified 65 native +32 Mario-source bytes are a worklist, not an approved/minimal 97-byte block. Add resolved identity, health/inventory/power-up/death, owned weapons and policy state. The two raw-pad snapshot bytes and separate edge history also need explicit ownership.
3. **Contact/projectiles:** a source-compatible P2 contact array would need six player/enemy latch bytes (or a separately proved packed-mask rewrite). Shared shot pools need owner metadata; giving each player the original two-fireball allowance also requires storage/loop expansion, not only two owner bytes.
4. **ExRAM/native caches:** fund private copies or refactor each overlapping active overlay; no second physical ExRAM bank exists. Establish a pairwise immutable-code/mutable-state residency plan for WRAM1..3. There is no blanket free bank. On-demand music does not donate banks4..7.
5. **Rendering:** size two pose/CHR requests and a joint publication record after actual tile/descriptor census. The existing CHR shadow set is 27 bytes (12 low +12 modes +3 special/HUD/wide); duplicating it or borrowing upper windows requires a scoped lease/temporal proof. Reuse existing atlas pages where compatible; any repacked atlas needs separately identified ROM/CHR funding. Existing OAM can hold one combined image; no second OAM page is assumed.
6. **Timing/interrupts:** budget both actor passes plus one world/render pass, and prove context/SMC/mapper/ExRAM lifetimes at every IRQ/NMI cut. Both actor update counts must match; alternating actor frames is not simultaneous gameplay. Current one-player lag receipts do not qualify two-player cadence.

Do not reuse Jay/Steve's source-only RAM1 B800..<BFE0 coroutine or PRG108 CF32..<D000 child, the occupied jukebox/Madeline ranges, UI helper loans, or music arenas without a new scoped review. No allocation follows from this plan.

## Source snapshot hashes

- `src/game.s`: `ce537bee52525815762b89d5e2a432aa10140bbadac28560344f18cf4c367dd6`
- `src/player.s`: `2fdb1b643956ccd1d220311f3e17bf4c4b84868de546871b4ca05a0f64a5ef6f`
- `src/memory.s`: `943859a99c781171a5769aec8efbf18921e38a5a87e72262b41bc60997a28119`
- `src/reset.s`: `e108562a322dfe93c95caec209dd44329bee5ecedc6bd08083f80497f05172f5`
- `src/metasprite_engine.s`: `f328cab1c2a649317e0dbebe6c6dc892b27e105046acc0207e1c6a3ceaf00ebe`
- `src/character_select.s`: `405bc5250be8dee5133460d961af489babbb505bff6deb3032d7af1ac42e8a42`
- `src/mario_source.s`: `d634f221acb00322480cd4cd45d5a6f724dc253a71b6a8dbe3c5621bbfb8cd3e`
- `src/mmc5_expanded.s`: `50e543516718372613a0b45a567bc8d7bd718709f57fcca7e67c76e6eec9fbfc`
- `src/guest_audio.s`: `c916cc7a9836aa8b7d0e94849acc16ab51bcce0da39a8cffabe76ac0de34eb91`
- `src/expanded_audio.s`: `39600ed73bcc08c66b7d4c726a8f398c8470d70d72ce865091c94733b72e5422`
- `src/celeste_mario_host_state.inc`: `faff9adbcc7ba7753b2ae940a212526668f0b96713e75760415a4f3aa0b1238f`
- `src/gimmick_core.s`: `a47f511d6d8925a4070741ea02ff877b1af37f68e66a3a4e6121743cc72c3a84`
