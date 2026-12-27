# Workspace storage rules

- Physical PRG108 CF32..<D000 (206 bytes, A aliasAF32..<B000) is a
  source-only child lease for Jay/Steve cooperative lives loading. Preserve
  all joint Kirby/SMB3 Ccore belowCF32 and original raw page8 atD000.
  Reader closure and exact preimage are bound in
  `docs/qa/allocations/jay-lives-c108-tail-1215.json`. Do not replay a full
  joint-host composer over this child or infer any other free PRG range.

- Jay/Steve cooperative-loading source experiments may reuse only the
  existing retired RAM1 B800..<BFE0 arena and existing10048-byte packet,
  with a1280-byte executable mount,256-byte FIFO,two128-byte genuine
  stack buffers and224-byte context. Preserve history and original header.
  This is not a production grant or extra ROM/RAM allocation. See
  `docs/qa/allocations/jay-lives-coroutine-1215.json` for exact ranges,
  native-input/frame, transport, timing and failure requirements.

- Prince byte-codec source experiments may execute the temporary helper
  in existing WRAM2 C26A..<C2BA, already inside its verified512-byte
  bootstrap, with source staging wrapping atC2C0. The helper must retire
  before final state overwritesC100 upward; independently remount/verify
  the254-byte prior decoder first. No new ROM/RAM lease is granted.
  See `docs/qa/allocations/prince-byte-codec-1215.json` for required fault,
  validator, interrupt and native gates before any installation.

- December15 menu NMI header: `compose_menu_nmi_header_1215.py` owns the
  source-qualified 19-byte helper in PRG116 CE5B..<CE6E after equivalent
  branch relaxation of its existing CD28..<CE70 function, and the retired
  PRG66 BB30..<BB50 worker. This supersedes the rejected deferred-name
  worker reservation; do not compose that trial. Preserve generic/capture
  paths and exact post-header PPU t restoration. See
  `docs/qa/bgm-ui-grants-1214.json:menu_nmi_header_1215` for the complete
  scoped grant and remaining native requirements.

- December20 joint-music page-wait source lease: physical CHR755
  `$03BB..<$03FE` (67 bytes) may supply a freshly verified temporary worker
  in RAM4 `$D900..<$D943`; RAM4 `$D943..<$D959` (22 bytes) may hold its
  generic gateway/table split. Keep `$03FE..<$0400` reserved/literal,
  EXT `$DA2C..<$DBFE`, AUX `$D767..<$D780`, and live Zelda score `$DC00`
  upward unchanged. All later boot entries require the original complete
  1 KiB prefix copy/readback first. This is source-only, with exact typed
  Start admission and no installation grant. See
  `docs/qa/allocations/music-page-wait-1215.json` for the bound preimage,
  retirement evidence and remaining qualification conditions.

- December21 A62 wait-gate source funding: after the exact reviewed 244-byte
  full eager constructor in physical PRG62 `$A154..<$A248`, its remaining
  `$A248..<$A275` (45 bytes) is a nested source-only admission-gate lease.
  Preserve all compact parent bytes, original full 1 KiB copy/readback and
  all public callers. Unused child bytes stay reserved. This does not enlarge
  the RAM/CHR page-wait lease or qualify runtime/native delivery. See
  `docs/qa/allocations/music-wait-gate-1215.json`.

- December21 music staging source experiment: only initialized Mode0/menu2
  Start scores10/11 may temporarily stage each compressed bank separately in
  its existing invalid RAM5/RAM6 output, with bounded one-byte prefetch for
  zero-gap in-place cases. No additional allocation or D800 operand loan;
  preserve RAM7 and all final score/header/publication behavior. No runtime
  installation is authorized by this source grant. See
  `docs/qa/allocations/music-bank-staging-1221.json`.

## Current gameplay priority

- Use GPT-6.1 Sol (`gpt-6.1-sol`) with `xhigh` reasoning for helper agents,
  as explicitly requested by the user. Keep root's single Mesen queue.
- Prioritize making every roster character playable and able to clear 1-1.
- Defer extended cosmetic polishing to the later per-character review.
- Address overwhelming lag while idle or walking without enemies; zero lag is
  not an acceptance requirement for this pass.
- Where a character cannot traverse 1-1 with their intended abilities, reuse
  existing native platform actors as helpers. Verify the assisted crossing.
- Maintain `docs/qa/helper-platform-inventory-1101.md`; final reporting must name
  every affected character/alternate and each helper's stage and world-pixel
  location, distinguishing initial height and left edge versus center.

## Nightly delivery

- GitHub releases must stay empty until the user explicitly changes this
  instruction. The November 13 request stops all `Current` patch publishing:
  do not create/recreate releases or upload IPS/BPS/UPS assets. Continue source
  pushes and verified local Downloads nightlies; this supersedes the earlier
  sole-IPS `Current`/Latest release workflow. Do not publish private candidates.

- Publish usable character updates frequently to
  `C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes`.
- Replace that file directly. The user explicitly requests **no backup copies**.
- After each successful Downloads nightly delivery, replace the contents of the
  same tester file in Google Drive using Manage versions and Upload new version.
  The stable file ID is `1B0E83IyBxbL-jfQm5_-cTYsmdlNlfs19`, in
  `ChatGPT/SMB Crossover Nightly`. Keep its filename and viewer link unchanged.
  The user authorized sharing this ROM with anyone who has the link.
  Never create a new Drive file for each build.
- Verify the public download against the installed bytes with
  `python tools/audit/check_shared_nightly_download_1212.py` through the bounded
  runner and record the result in `docs/qa/shared-nightly-current.json`.
  Upload only the final verified local build. A temporary candidate or a
  rolled-back install must not replace the tester file.
- Verify installed bytes against the tested candidate and record verification
  scope. A GitHub push alone is not a nightly delivery.
- Current active handoff: `docs/qa/continuation-current.json`.
- Before and after delivery, run `python tools/audit/nightly_patch_guard_v1.py
  C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes`. A same-name
  IPS/BPS/UPS can silently overwrite the nightly through Mesen's automatic
  patch loading. Resolve stale generated patches before claiming delivery;
  do not delete unrelated user patches. Test the Downloads launch context,
  not only an isolated build path. On November 1 a stale October 31 IPS
  caused Karnov to remain locked despite the new ROM being installed.

## Reserved expanded MMC5 music resources

- The December 12 Sunny storage grant reserves physical 1 KiB CHR pages
  **743–755** for the joint music archive, including its unused payload tail.
  Celeste body pages **740–742** stay owned by Celeste. Do not regenerate the
  old full Celeste asset over the archive.
- The 64 KiB WRAM configuration reserves physical 8 KiB banks **4–7** for
  Sunny music code/cold kernel and original score banks 12, 11 and 14,
  respectively. Bank 7 also stages compressed input during cold loading;
  the final bank-14 decode retains its complete score there. Existing WRAM
  banks **0–3** retain their prior owners. The three-bank event revision uses
  13,243 archive bytes, leaving 69 bytes reserved, and requires matching
  cold/warm cache cookie `$53,$59,$0A,$03`. RAM4 `$C43D..<$C56B` holds the
  current 302-byte Sunny host, including current-area hurry selection.
- Physical PRG bank 62 reserves `$A0D3..<$A154` for the compact exact-mapping
  CHR publisher and `$A154..<$A275` for the Sunny cold/warm constructor.
  Physical E bank 110 reserves `$FD52..<$FD80` for the Sunny bridge/late-play
  tail. The preceding TMNT bridge `$FD41..<$FD52` and prior TMNT resources
  remain intact.
- This grant requires the native inventory HUD upper reset and applies to
  normal initialized roster producers with their typed private-frame/FarCall
  contracts. It does not cover arbitrary corrupted tuples or old savestates.
  See [the resource map](docs/qa/music-resource-map-1212.md) and its bound grant
  receipt before changing these ranges. The storage grant alone is not a
  final playback or delivery qualification.

- December14 compatible decoder update: shared RAM4 `$D800` now uses a
  sentinel bit buffer and inline 4/8-bit reader. Its five-byte restore tail
  occupies `$D8F9..<$D8FE`, beyond the exactly16-byte dictionary at
  `$D8E9..<$D8F9`. Retain the optimized prefix in physical CHR743; do not
  regenerate the older decoder over it. Compressed scores, tables and archive
  size are unchanged. The current joint Sunny/Zelda archive cookie is
  `$53,$59,$0B,$03`; `$0A,$03` above describes the earlier Sunny-only revision.
  All new music loaders still require the full existing reset bootstrap;
  the experimental partial/lazy bootstrap is not installed. See
  `docs/qa/fast-music-boot-1214.json` for exact inverses and qualifications.

- December14 Zelda II repair grant: the generic cold-music extension may
  borrow physical RAM4 `$D767..<$D780` (25 bytes, exactly between the
  source-bound Sunny core and public wrapper) and `$DA2C..<$DBFE` (466
  bytes, retired cold tables/secondary-loader workspace). This is a warm
  lease after the complete version11 archive producer; A62 must copy and
  verify the entire original 1 KiB bootstrap before reentering `$D900`.
  Preserve live reader state `$DA26..<$DA2C`, Sunny public `$D780`, and
  Zelda II's live score `$DC00..<$DF68`. Every generic cold load recopies
  its extension before execution. Only existing PRG14 `$A2EC..<$A580`
  and CHR493 offset512 source bytes fund the repair. See
  `docs/qa/zelda2-workspace-grant-1214.json`; this grant does not substitute
  for root's native playback and delivery checks.

- December14 reset splash grant: CHR933 offset `$265..<$400` stores the
  exact 411-byte Sunny compressed head formerly at CHR743's same offset.
  CHR743 offset `$265..<$400` supplies boot-only code: RAM4
  `$DA65..<$DB00` contains the persistent reader (143 bytes used), and
  `$DB00..<$DC00` contains the initializer (171 bytes used), retired before
  the fresh Zelda secondary-loader mount. RAM4 `$DF68..<$DFE8` is the
  128-byte cache and `$DFE8` alone saves X; `$DFE9..<$DFF0` is ungranted.
  Restore the original three-byte `$D9E1` ingress before publishing the
  full version11 cookie. The generic warm extension may then overwrite the
  boot code. Preserve CHR933's existing payload and 164-byte gap, all 11
  decoded outputs, and every cookie byte. Splash rendering applies only
  before the actual `$07C4` warm-boot marker becomes `$A5`; other full cold
  entries use the normal reader. See `docs/qa/visible-boot-splash-grant-1214.json`.
  Root accepted the measured approximately94-NTSC-frame startup cost for
  visible loading; native visibility and delivery remain separate checks.

## December14 UI code reservation

- Root qualified physical PRG111's tail against the complete current joint
  music producer/readers on a9d81864. Preserve its music pool
  `$A000..<$BE1A` and vector suffix `$BFFA..<$C000`.
- `$BE1A..<$BEFA` (224 bytes) belongs to the lives-portrait bridge.
- `$BEFA..<$BFBA` (192 bytes) belongs to canonical-name auxiliary helpers.
- `$BFBA..<$BFFA` (64 bytes) belongs to the lives-portrait CHR-loan tail,
  explicitly assigned by root after the224-byte main helper was full.
  Canonical-name helpers retain their complete192-byte range.
- These are A-window addresses (raw PRG tag `$EF`); their physical E-window
  offsets alias `$FE1A..<$FFFA`. The grant does not authorize C/E-window
  execution or relaxing helper/native verification. See
  `docs/qa/ui-prg111-grant-1214.json` for the exact current reader closure.
- Root additionally granted a nested34-byte shared lives/BGM preview worker
  at PRG111 `$BF98..<$BFBA`, after the canonical auxiliary's final RTS.
  Keep live canonical code `$BEFA..<$BF98` literal and retain the parent
  192-byte names envelope. Compose names before this nested worker and invert
  the worker before the frozen names transform; no commutation is implied.
  The shared worker may omit its first argument store only under the actual
  FarCall entry invariant `A == SafecallA`: the omitted store writes the same
  value already present. A direct same-bank JSR must establish that equality.
  Other argument omissions require public A-dead and transport dead-temporary
  proofs. See `docs/qa/bgm-ui-grants-1214.json`.
- Root granted only physical PRG127 `$E4D7..<$E508` (49 bytes), the retired
  authored CharacterNames table, for BGM UI helpers under the current expanded
  canonical normal-producer contract. Root assigned `$E4F0..<$E4FF` (15 bytes)
  to the busy-CHR guard for initialized character-select mode2 and BGM mode8,
  superseding the proposed first11-byte guard. Preserve carry/overflow and
  non-menu behavior. On December15 the unshipped E-window name-copy lease was
  superseded by the qualified C-window loan. Root assigned `$E4D7..<$E4E0`
  (9 bytes) to the BGM deferred-detail queue-empty gate and `$E4E1..<$E4F0`
  (15 bytes) to the character-select deferred-name R3-preserving leaf.
  Root also assigned `$E4FF..<$E506` (7 bytes) to a Mode2-only Changed-path
  pending-marker reset; `$E4E0..<$E4E1` and `$E506..<$E508` stay unassigned.
  These new leaves
  are source-only grants until their typed producers, actual Main continuations,
  queue-empty admission, pending-state lifetimes and IRQ/NMI paths qualify.
  Deferred text must never append to an unconsumed first-phase packet. Prove each
  helper executes with physical E127 mapped. Imported E-bank copies and
  adjacent bytes are not included. Non-BGM behavior and public flags/registers
  must be retained. See `docs/qa/bgm-ui-grants-1214.json`.
- The December15 source-only Mode2 deferred-name proposal may use retired
  HandlePalette11 `$BB30..<$BB50` (32 bytes) only after its actual entry/data
  reader closure passes. Its pending bit is hidden OAM X `$02FB` bit7, shared
  temporally with Mode8 Delta. Clear on fresh BuildScreen and each actual
  Mode2 Changed ingress, never inside Mode8's private Mini producer. Preserve
  the ordinary Selected0 immediate name path. All101 producers, fast retained
  Mini navigation, multiple Main updates before NMI, actual Main/NMI scratch
  lifetimes and joint Delta composition must qualify before installation.

## Reserved Contra Force resources (December 14)

- December15 Rogue status funding: PRG121 `$BC99..<$BCD3` remains a live
  public status API through row138. Only the proved duplicate authentication
  and foreign branch may be removed under its exact guarded raw2/RdVariant1
  ingress. The exact29-byte replacement preserves all messages and the A0
  seven-glyph writer, releasing `$BCB6..<$BCD3` (29 bytes) for a late lives
  palette helper. This is not a full58-byte retirement. Preserve the preceding
  full16-glyph name and following `$BCD3` entry. Root reviewed65536 ABI cases,
  actual callers and82 IRQ/82 NMI cuts with selector restoration. A new helper
  still needs its own runtime and native qualification; see the JSON grant.

- December15 source-only lives funding: after canonical Names, the exact16B
  ProtoStatusName replacement at PRG66 `$A2C8..<$A2D8` releases84 bytes
  `$A2D8..<$A32C` for remaining lives palette/Thomas/ready-publication fixes.
  Root reviewed32704 public leaf cases and1010 real text calls proving the
  retired R0 index is overwritten before any read. Preserve canonical
  `$A32C..<$A3BF` entirely. Invert the child before Names; the grant alone
  does not qualify its runtime or delivery. See the scoped JSON grant above.
- After refreshed1010 text and101 menu/Select alias checks, root also granted
  the nine EA bytes at PRG66 `$A3B6..<$A3BF` for an optional late lives helper.
  Preserve all live canonical code `$A32C..<$A3B6`; its last instruction is
  RTS at `$A3B5`. Restore the child before the frozen Names inverse. Unused
  bytes remain reserved; no neighboring allocation follows from this grant.

- Root's menu walking-preview grant releases physical PRG66
  `$ABEC..<$AC7D` (145 bytes) only after the exact42-byte compact hint writer
  replaces `$ABC2..<$ABEC`. All101 normal initialized producers retain final
  queue/OAM/CHR/prefs and actual return behavior, including CF's live20-blank
  fallback. Preserve the validator, initial legend/gate, Sonic query guard
  `$AC7D..<$ACA5` and text `$ACA5..<$ACB9`. This is not a claim that all hints
  are dead. The idle hook and interrupt behavior still require qualification.
  See `docs/qa/bgm-ui-grants-1214.json`.
  December15 rescope: the145-byte tail now belongs to all101 menu foot
  alignment; the private two-owner walking worker is held and cannot be
  composed concurrently. With the same42-byte replacement, root also
  releases `$ACA5..<$ACB9` (20 bytes) for a maximum16-byte alignment exception
  leaf; four bytes stay reserved. The original NotReady hook `$A564` stays
  `A9 00 60`. All13 actual text readers were in the replaced writer; the
  protected Sonic guard jumps beyond it and75 canonical name spans exclude
  it. Runtime alias-read and normal-caller/ISR proof remain required.
  Root additionally releases physical66 `$BCB2..<$BCCA` (24 bytes) only as a
  data child of the corrected126-byte palette DROP at`$BC33..<$BCB1`.
  All101 actualMain-busy menu cases read/execute none of the27-byte padding.
  Preserve its leading one/trailing two bytes. Budget composes first and
  alignment second; undo in reverse. Parent source14e90c8f and exactEA
  preimage bind the grant. This does not qualify the child at runtime.

- Physical CHR **935–949** holds the compressed CF code and its 512-byte
  temporary decoder prefix. The current archive uses 14,975 bytes; its
  remaining 385 bytes are reserved, not free artwork space.
- Physical CHR **950–957** is the live eight-page CF body atlas; **958** is
  the projectile atlas. Include all 156 body poses and 123 projectile frames
  in publisher-domain audits. Code-only cold-loader domains are insufficient.
- **959–961** remain live DK Jr. resources and **962–968** remain live Mini
  Mario resources. Never restore the historical CF atlas over those pages.
- Page **925** must remain all FF for BT and Bowser. Bowser's PRG36 `$B599`
  alias now reads 925 instead of 943. Restore the old CF carrier before
  reversing that alias; 943 now contains compressed CF data.
- CF's existing WRAM banks 1–3 retain their owners. The decoder temporarily
  occupies RAM2 `$C000..<$C500` through the A window while the cache is invalid;
  resident code restores and verifies all 1,280 FF bytes before publication.
  Audio WRAM banks 4–7 are unchanged. The external CF cookie is version 07.
- Resident mount spans PRG78 `$CE93..<$CEEC` and `$CF67..<$CF86`; the original
  admission, failure, native publication restore and full-header commit remain.
  Use `tools/audit/compose_cf_chr_repair_1214.py` for composition/inversion and
  `docs/qa/cf-chr-repair-1214.json` for the bound source/native/delivery evidence.

The user has twice had to intervene over excessive generated files. Storage is
a hard requirement, not a reason to create more archives or raise a cap.

- Keep the entire workspace below 70 GB decimal.
- Keep `build/` below **5 GB decimal and 20,000 files**, including archives.
- One task's temporary outputs must stay below **256 MB and 1,000 files**.
- Emulator captures: at most **128 MB, 64 files and four PNGs per run**. No
  videos, image sequences, per-frame PPU/state dumps or lossless capture forests
  unless the user explicitly requests that new capture and approves its size.
- Run the shared storage preflight before creating build outputs. If a limit
  would be exceeded, prune the task's superseded generated outputs first. Stop
  if useful work cannot fit; never increase these limits automatically.
- Every source test, extractor, compiler recipe or other artifact producer must
  run through `python tools/audit/run_bounded_build_v1.py --output build/TASK
  -- COMMAND...`, with its exact new output root. The wrapper monitors growth
  during execution, kills only its owned process tree on violation and removes
  that invocation's disposable partial outputs. Read-only inspections need no
  wrapper. Emulator runs also retain their capture watchdog.
- To continue the same unfinished task, the bounded runner accepts `--resume`.
  Use it only for your own unqualified output directory. It refuses a root
  containing a completed `source-stage.json` or `binding.json`. On a resumed
  job's limit violation, preexisting files are retained; prune your partial
  outputs before retrying. This avoids making another full build per retry.
- Storage inventories and explicitly scoped cleanup can run directly so they
  can repair an already exceeded cap; this exception does not authorize builds.
- Keep one active output per component. Do not copy whole source/reference
  trees, carry previous builds into successors, or retain every debug/object
  revision. Reuse read-only inputs. Preserve unique source in Git or an existing
  compact checkpoint, then remove disposable generated copies.
- Keep test fixtures in memory and aggregate results into a small receipt.
  Never create a directory or JSON file per test case, frame or permutation.
- Do not recursively rehydrate historical proof/dependency graphs. Restore only
  the exact inputs required by the current compiler/linker recipe, on demand.
- The legacy source recovery archive is indexed and deduplicated. Do not extract
  the whole archive. Frozen source/native packets in `docs/qa/checkpoints/` and
  the installed ROM in Downloads are retained.
- Root owns the single Mesen queue and cleanup. Agents must budget outputs and
  report their active paths. Do not let several workers create independent
  copies of the same large debug, source or asset trees.
- The user authorized a separate emulator instance alongside an interactive
  session. For isolated `--testRunner` validation, the packet helper may opt
  into `allow_interactive=True`: only a plain executable-plus-ROM process is
  exempted from the queue check. Automated runs in this workspace still block.
  Leave every existing user and other-project Mesen process untouched.

Before resuming after the October 31 storage incident, read
`docs/qa/workspace-cleanup-2026-10-31/result.json` and the current continuation
note. Older receipts describe historical runs; cleanup may have removed their
disposable expanded outputs. Do not silently claim those paths are still live.

## December26 installed Madeline and jukebox layout

- Predecessor2800D2C9 is a64-byte wall-art child of76 below. Its receipt
  is `docs/qa/madeline-wall-delivery-1226.json`. OnlyCHR740 cells40/42 are
  mirrored; allPRG and primary742 remainliteral. Exact2800→76 in-memory
  inverse is supported by `compose_madeline_jukebox_1226.source_parent`.
  Do not make a backup. The current on-demand child is described below.
- Downloads76CEA6C8 is qualified by `docs/qa/madeline-jukebox-delivery-1226.json`.
  Its exact E27 inverse is in `docs/qa/madeline-composition-1226.json`; use
  `compose_madeline_jukebox_1226.source_parent` in memory. Do not make a ROM
  backup or replay older whole-host composers over these children.
- PRG98's former big Celeste records are live jukebox/actor code:
  BAA2..<BB6E, BBDA..<BBFC, BC30..<BCFC, BD68..<BD8A. Its selector prefix
  B913..<B9D5 also contains live actor leaves. Primary art usesCHR742;
  Madeline uses740. Page741 stays reserved.
- PRG81 B840..<BB10 contains46 packed names/gateways and the171-byte actor
  worker atBA53..<BAFE. The remaining18 bytes stay reserved. Raw NamePage
  B803 stays live. PRG99 A4CD..<A4D8 is the packed-name gateway; runtime bank
  tags are atAB94. Use `compact_madeline_names_1226` representation-aware
  readers; the historical Python `bank_tags()` atA4CD is obsolete.
- Existing CheatStartLevel7FFC bit7 retains Madeline. Preserve its original
  level semantics and the128-byte PRG63 A000..<A080 input rewrite. FmAlts,
  FmGroups and5FE0 have live owners and are not spare alternate carriers.
- BGM row1 is Madeline;99:A391 isFF. PRG14 A2EC..<A34B is the95-byte route
  including row1→tag6, retaining its argument store and Game/Load entries.
- Jukebox borrows7383..<738B only inMode8 withHpValid0. FooterDone clears
  Delta/HpSupport on every return. Portrait pointers73BA upward remain live.
  Playback waits for both empty queue fields and nonnegative02FB after the
  stopped hero change; skipping this reproduces the E109 detail-gate jam.
- Celeste music has14 source tracks. Former instrument arenaD079..<D709
  contains score data; unused tail stays reserved. DCCA..<DCFF is the53-byte
  selector. Retain the hardware-qualified pulse transport/current packet.
- The original on-demand study's precise preproducer/remount scope
  is `docs/qa/allocations/deferred-music-first-use-1226.json`. Prefix-only
  reset required Sunny/Zelda foreground ensures, accurate group validity,
  fault/interrupt closure and native no-blink first-use tests. These gates
  are closed by the final composition below; isolated studies remain unsafe.

## December26 installed on-demand music and menu IRQ layout

- Downloads is now `0293B56C`, qualified by
  `docs/qa/deferred-music-final-qualification-1226.json` and delivered by
  `docs/qa/deferred-music-delivery-1226.json`. Its exact sparse inverse is
  `docs/qa/deferred-music-composition-1226.json`. Recover2800 in memory with
  `compose_deferred_music_1226.source_parent`, then use the older inverse
  chain if needed. Do not replay an older whole-host composer or create a
  ROM backup. Madeline's wall-art correction and the jukebox are retained.
- Reset still copies and independently verifies the complete1KiB music
  prefix. It now publishes prefix-only header `00/59/0B/80`, not ready
  Sunny/Zelda outputs. Title and first visible picture arrive at39 frames;
  this short boot has no separate loading splash. PRG62 `A154..<A275` is
  fully occupied; its historical45-byte child is not spare space.
- Current header `DFF3` is `80 | SunnyBaseBit | ZeldaBit`; `DFF0` identifies
  current music banks5/6. Public tags16/17 are typed Zelda/Sunny ensures:
  callers enter withC1, and only complete readiness returnsC0. Preserve
  all legacy0..15 ABI behavior. Sunny additionally requires tag53. Foreign
  Sunny refresh0/17 rebuilds all its outputs and invalidates Zelda before
  replacing RAM7. The retired partial tag0 restore must not return.
- Preserve persistent validator `D922` and native FarCall helper
  `D9C2..<D9D2`; generic EXT must not overwrite them. Existing archive,
  WRAM, remount, Zelda-score and reader boundaries remain owned. No new
  ROM/RAM range follows from this composition.
- PRG14 Browser remains within `A2EC..<A34B` (93/95 bytes), and Game uses
  its existing154-byte envelope. CV3 rows10/11/12 require tags3/4/5 for
  both Music and SFX; skipping Kind1 preload executes unprepared BF50.
  Sunny Music is loaded only by the stopped A99 typed17 guard. A99 Input
  uses355/356 bytes, AD09 uses8/11, and the B56F veneer uses6/6. All
  argument stores, RestoreVariant and the B-exit LDA1 remain literal.
- The seven212-byte NMI replicas in physical43/109/110/119/120/125/127 use
  stable menu7307, not borrowed OperMode, to suppress the menu8 lag IRQ.
  Gimmick temporarily sets OperMode1 inside its audio driver. Actual IRQ
  `126:8000..<8044` stays literal. Regular saved AudioUpdate return is now
  E400, lag E37B; only the existing six CMP operands in63:B600 and82:DDBE
  were retargeted. Do not restore E3FC/E377 authentication. The held68-byte
  IRQ-body experiment changed gameplay pixels and is never installed.
- Public-loader interrupt proof uses genuine native D4/C8 outer frames,
  complete page1/SMC state and real mapper tuples. The obsolete standalone
  direct-private-request qualifier is not delivery evidence. The current
  public, lag-NMI, CV3, consumer and native receipts are listed by the
  final qualification manifest. Simultaneous2P is not implemented; see
  `docs/qa/two-player-engine-plan-1226.md` before attempting a context switch.
