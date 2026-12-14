# Lag reduction, December 14

Goal active. Profile shared work first, then every playable identity and
alternate during idle, walking and ability use. Keep music active. Preserve
gameplay and sound. Deliver only tested improvements.

Installed baseline is 39cd6be4. Raw observations are in
build/global-lag-1214/baseline.json. The controller chooses different sample
lengths by character. Mario and Mini Mario each ran 48 idle and 16 walking
updates. Prince ran 48 idle and 48 walking updates. Compare per-update costs,
not the raw totals across these different windows.

| Character | Idle mean cycles | Walking mean cycles | Reported lag NMIs |
|---|---:|---:|---:|
| Mario | 15,682 | 15,444 | 0 |
| Mini Mario | 13,663 | 14,336 | 0 |
| Prince Persia | 31,951 | 32,185 | 96 |

Prince peak was 42,259 cycles. Inclusive costs contain interrupts. Separate
music, rendering, bank dispatch and actor work before choosing an optimization.
No ROM changes have shipped under this goal yet. Existing character-specific
controller lengths must remain explicit when broadening the roster sample.

The shared far-call profile is build/global-lag-1214/dispatch.json. It matches
return address, physical mapping and stack depth. Costs are inclusive and
nested, so they must not be summed. Shared target BF:AD21 averages about
6,366 cycles for Mario, 5,796 for Mini Mario and 16,582 for Prince. Prince
also calls 03:DF1E 724 times over 96 updates. Inspect these routines and
their caller AB3B before selecting the first shared optimization.

Three Sol 6.1 xhigh agents are auditing dispatch, render/collision, and audio.
The callback no-op investigation is provisional. A logical far-call bank is
not necessarily the physical bank at the target PC. Bind actual native
mapping before treating static DF1E disassembly as the executed routine.
Prior source references are bub_native_noops_1113.py and
compose_shared_c1_frame_unroll_1130.py. Root retains the emulator queue.

The native target probe confirmed 724 DF1E executions for Prince, owner $26.
Address conversion reports bank index 2, but the authenticated loaded packet
establishes this is WRAM metadata. Literal cartridge bank 2 is unrelated.
The render agent decoded the current metadata and confirmed DF1E starts
PHA / LDA $0179 / SEC / SBC #$18. Evaluate the loaded role dispatch path
and exact caller flag dependencies for any early return optimization.

Current roles-and-audio observations are appended to dispatch.json. Prince
WRAM2 roles over96updates: $00=96, $03=96, $06=48, $1B=96, $1E=96,
$24=96, $27=96, $2A=4, $66=96. Emulated memory type49 confirms WRAM.
Audio entry F05D observed96calls,246628inclusive cycles,5305maximum.
This is about2569cycles/update for Prince. The live-span filter observed
zero audio calls for Mario/Mini, so those zero counts are not audio-cost
measurements. Qualify shared carry-only scalar leaves before larger changes.

Reproducible current profiling script is tools/audit/profile_global_lag_1214.py.
Run through the bounded runner with --resume and output build/global-lag-1214.
Added Samus Aran and Bass48idle/16walking samples. Inclusive mean cycles:
Samus18517idle/18995walk, Bass21780idle/22123walk. No installed changes yet.
Current role3 publishes real graphics descriptor state and is excluded from
the early-return candidate. The dispatch agent owns roles27/69 qualification.

The scalar shortcut needs more local code space and is a small Prince-only
benefit, so it is secondary. Rendering audit found an existing uninstalled
global prototype in compose_shared_empty_world_draw_v2_1204.py. Current
PRG4 A038 retains the old shuffle loop. Rebase and qualify the prototype's
empty-descriptor admission, including firebars and live-object transitions.
It remains explicitly unqualified and must not be installed from historic
receipts alone. The render agent owns this investigation.

Prince audio read-adapter finite comparisons passed58048cases at13cycles
saved/read. This is a small secondary optimization, not a solution to current
Prince lag. Its original-score oracle was still running when noted here.

Current v4 renderer trial passed three native opening runs. Exact OLD_A/B
preimages matched before replacing the two iterator envelopes in memory.
Idle totals: Mario729277/48, Mini632209/48, Prince1522460/48. Savings versus
baseline are approximately489,492,233cycles/update respectively. Prince
still reports96lag NMIs. Trial rows are in dispatch.json empty_draw_v4_trial.
Unqualified: occupied objects, firebars, projectiles and full flag/state
equivalence still require current validation. Downloads remains unchanged.

Baseline now covers15identities. Added Mega Man, Bill Rizer, Link, Simon,
Pit, Rygar, Kirby, Donkey Kong, White Mage and SMB3 Mario. White Mage's
48idleupdates total1522839cycles (~31726/update), comparable to Prince.
Use White Mage as an additional heavy shared-path control. Preserve the
actual measured frame counts; opening tests do not cover ability use yet.

Prince audio-only candidate cb02d712 passed the current native opening and
inverse round trip. Idle1531051/48 versus1533625 (~54cycles saved/update),
walking1543861/48 versus1544872 (~21saved/update). Lag remains96. Timing
includes interrupts and this single opening is not full audio qualification.
Receipt is dispatch.json prince_audio_trial. Hold as a secondary improvement.

V4 trial now includes White Mage, Bass and Samus. White Mage idle1511674/48,
walking504857/16, unchanged64lag. Bass idle1021981/48, walk346158/16,0lag.
Samus idle865347/48, walk296101/16,0lag. Baseline/candidate rows remain
bound to39cd6be4 and6b7810a1 respectively. Source finite test stopped in
an obsolete cold-NMI model before invoking renderer code; no source proof
credited. Render agent is replacing this fixture using current code.

Current renderer component matrix now passes1756paired callbacks with
AXYP, SMC, native state, WRAM mappings and ordered OAM exact under its
declared API fixtures. Native occupied/interrupt gates remain outstanding.
The later baseline batch hit180seconds at Sonic. Its process was killed
by the bounded runner; no Mesen process remained. Root restored idle Lua
and verified target/install hashes match39cd6be4. Earlier Celeste/Sunny/
Arthur/Ryu console observations from this unfinished batch were not saved
by the old running script and need fresh runs. The profiler now saves each
completed row before starting the next. Treat Sonic as unmeasured.

Visibility-only81541ff9 native openings passMario/Mini/Prince/WhiteMage/
Leonardo/LittleMac. Savings perupdate35forMario/Prince/WhiteMage,37forMac,
0forMini/Leonardo. Leonardo's retained baseline has1lagNMI in64updates;
candidate matches exactly. Mac0lagunchanged. Native trial receipt is
dispatch.json visible_trial. Changed-cut interrupt checks are outstanding.
FF echo-only candidate also passed four-class openings; all retained64lag
NMIs. WhiteMage idle1514775/48 vs1522839/48 (~168cycles saved/update).
Neither candidate is installed.

Fresh baseline batch successfully saved Celeste, Sunny, Arthur, Ryu,
MikeJones and the remaining threeFFclasses. Aggregate now25identities.
All fourFF idle savings in echo trial: Fighter168,WhiteMage168,BlackMage163,
Thief173cycles/update. Lag remains64/64. Retain both measured CPU saving
and unchanged cadence in reporting. Visibility candidate first delivery is
pending a targeted current ISR/stack consumer check from dispatch agent.

Baseline now33identities after Luigi/Toad/Peach/Supermaaa/Kamikaze/Tank/
MegaGiant/ProtoMan. Renderer current324reachedIRQ executions pass; normal
busyNMI publication timing cannot use a moved-interrupt oracle. FF source
Fighter/White/Black64pairedNMI each pass62active*223cycle savings and2paused
unchanged. White additionally passes20actualIRQ vectors. Thief/rawP pending.
These are partial qualification results; no nightly delivery yet.

First delivery82ae8f9f is now installed and public. It combines visibility
and FF echo optimizations only. Eight candidate openings and three installed
Downloads openings passed. Public download bytes match exactly. Native
heavy-character lag is unchanged. Renderer and Prince reader remain private.
Authoritative delivery evidence is docs/qa/global-lag-first-1214.json.

Baseline collection continues on82ae8f9f. profile_global_lag_1214.py keeps
the prior33rows under previous_builds keyed by full ROM hash. Eight more
identities now measured: RogueDawn,Lance,ZeldaIILink,Grant,Sypha,Alucard,
GetsuFuma,GBPit. Total41unique identities. Character/ability sweep remains
incomplete. Three agents now target larger movement/collision and drawing
costs in Prince/FF/Arthur; small delivered savings did not fix their lag.

Baseline now49identities. New batch Karnov/Scrooge/Darkwing/Roll/QuickMan/
Shinobi/Thomas/Sophia completed on82ae. Karnov idle1585472/48 (~33031/update),
QuickMan1475523/48 (~30740/update) are additional heavy idle cases.
FF larger targets under audit: accepted-key forwarding (~715/update proposal)
and side-query transport that eventually invokes nativeBlockBufferColli_Side.
No admission or authentication checks may be removed without equivalence.

Baseline now57identities after MetalStorm/MetaKnight/Chip/Dale/DocLouis/
MikeTyson/Jay/Steve. Current Arthur admission probe:800B866calls per64Main,
Y00/01/09/0A/0C/0D/1D/22 each64,Y02=32,Y0E=256. CookieC7B9 reached960times
including other ingress. Source evidence/row in dispatch.json arthur_admission_probe.
Agent render is evaluating repeatedY0E forwarding first. No candidate yet.

Baseline now65identities after SMB3Luigi/Toad/Peach,Raphael/Michelangelo/
Donatello,Popo/Nana. FF accepted-route18-edit candidate4421241e is built
and inverse-checked, with four-class and foreign-control Main/NMI source
comparisons running. It is not installed or native-qualified yet.

Native accepted-route4421241e now passes all4FF openings and Mario/Prince
controls. FF save exactly612cycles/update versus82ae. Lag remains64forFF.
Mario matches. Prince is42cycles/update slower idle and47slower walking,
same96lag. Record as a tradeoff, not a global-free improvement. Agent is
checking whether foreign guard layout can avoid that regression. Receipt
dispatch.json ff_accepted_trial. No installation yet.

Baseline now73identities after Alex/Ryan/Rash/Zitz and all4SMB2 identities.
Arthur next candidate is an unchanged-cookie directC70 verifier bracket
inCF, avoiding an extraA85farcall (~1125cycles/update estimate). Current
CFfunding is unresolved; no code or performance claim yet. Dispatch agent
is shifting from unfundedFFsideguard to heavyQuickMan-specific transport.

Baseline now81identities after Doki4,Bub,Bob,SMB3Bowser,SMB1Bowser. SMB3Bowser idle1734688/48 (~36139/update). FFaccepted source receipt passed; foreign tradeoff remains explicit. Arthur agent authorized normal initialized producer qualification for warmheader plus fullcold verified tail, preserving real invalidation before owner writes. Arbitrary corrupted-tail behavior is outside gameplay acceptance; actual cold/header ownership invariants must be proven.


Delivered4421241e FFaccepted route:612cycles saved/update all4FF;Prince+42/47cycles overhead;lag unchanged. Six candidate openings and three installed checks pass. StableDrive upload bytes verified. New IRQ narrowcheck still in progress as additional coverage; full pairedMain/NMI passed. Recovery compose_ff_accepted_route_lag_1214.inverse restores82ae8f9f.

Baseline91/101identities confirmed from actual compiled roster union. Remaining:VicViper,Octopus,TwinBee,Pentarou,MrGimmick,Sonic,SuperSonic,Iron,Beans,Goku. Light observer completed all6wrestlers; detailed farcall observer timeout was instrumentation overhead. Wrestler samples48idle+48walk; do not compare totalcost against16walking samples. Burns/Smith alsoheavy32-33kidle.


Idle/walk initial baseline101/101identities complete across retained build-hashed groups. FinalSonic/SuperSonic each~35794idlecycles/update; light observer resolved oldtimeout. Ships use16idle+16walk samples, so do not compare rawtotals with48idle identities. Full abilities/populatedscreen/transition sweeps remain. Goal not complete. Quick candidate4ba7e639 source78688cases qualified, pending native; no nightly change.


Quick4ba7e639 native paired opening passes: idle1475523->1427557/48, walk498970->485225/16, lag64->62. ActualB8..39+A48..51 test costsreduce with identicalterminalx68y160frame746, lag64unchanged duringabilities. Receiptquick_trial/ability. No installation; sourceactiveprojectile/IRQ/NMI checks and recovery recipe remain. Arthur realcold/readback/retire plus7otherowner transitions passed initializedproducer proof; finiteIRQ remains.


Ability sweep now8initial identities via profile_roster_abilities_1214.py. ActualB duringticks8..39,A48..51 plusright, nativecontroller; noRAMwrites/captures. Mario/Mini/Mega/Samus/Bill/Pit0lag samples;Link10,Simon5. Shortdeclaredinitialpower opening only, not everyupgrade/maxprojectile stress. Source/ability_samples keyed4ba7hash. Idle101baseline doesnotcompletefullgoal.


Abilitysamples16identitiescomplete at4ba7. Newlag:Rygar3,Scrooge9,Bass41,Ryu7,Sophia29,Kirby16,Chip4,Mac0 in64updates. Sourceinputsinitialpower attacks+jump only; spikesneedseparatepopulation/upgrade coverage. Quickwarmalready4byte andKarnovepochtags alreadyoptimized, so agentdispatch shiftingtoKarnovcontext/routing. NoextraROMchanges.


Ability24identitiescomplete:Mike0lag,SMB3Mario5,Leonardo1,all4FF64,Arthur64 inshortopeningattack/jump samples. WWF newcandidate avoids copying/rebuilding19bytehardwareframes3times/update (~1800cycleestimate), preserving deeperliveframe; stackdepth/IRQ proof required. ArthurQuickconstructorroundtrip passed realversion7 coldcode; old4bank sourceNMI fixture fails8bankmusicmodel, no candidateNMIfailure established.


Ability32identitiescomplete. Proto/Lance/ZeldaIILink0lag;Rogue30,Grant4,Sypha3,Alucard7,Getsu1 in64updates. Arthurirqstagepassed on1e1c3adf; oldremaininglistnotcurrentaudit, rootnative/ownershipalreadyobserved andfinalscopebeingreconciled. No install claim until installedbytes test.


Ability40identitiescomplete. Newlag GBPit0,Karnov64,Darkwing28,Roll8,Jay32,Steve43,MetaKnight18,Dale3. Eachshortinitialpower native attack+jump sample; nofullupgrades/populatedclaims. Arthurstageownership+irq-nmi pass flags recorded, qualifiedfalse includes stalegenericlist pendingfinalsourceownerreport.

Delivered1e1c3adf addsArthur1155cycle/update warmheader savings toQuick4ba. InstalledArthur/Quick andstablepublicbytesverified. Normalinitializedproducer scope, fullcoldverification retained. Arthurstill64lag. RecoveryArthur transform(reverse=True) restores4ba. Ability40/101, idle101/101. Goalactive.

Ability48identitiescomplete. Luigi/Toad/Peach/Supermaaa/Kamikaze/Tank/MegaGiant/Celeste all0lag shortinitialpowerinput samples on1e. Prince manager newpotential warm-only pairedheader shortcut savesestimated2600-3300/update across7owners, retaining fullcold+retire. No candidate yet; immutableproducerproof needed. Karnov27cycle/callback resultcopy module beingrebased current1e.


Ability56complete:SMB3Luigi/Toad/Peach each5lag,Raphael/Michelangelo/Donatello1,Popo/Nana0. FreedsupersededFFecho/acceptedbuildreceipts onlyafterexacthash matching docs copies; latestFFaccepted extraIRQ/foreignproof now in docs. Historicalbuildreceiptpaths removed, use docs. Karnov2filetestreservation freed.


Karnov candidateattack/jump exactterminalx55y146frame790,64lagunchanged;337.5cycles/update saved. Sharedpairedheader scopeexpandedJay+7managerowners; mustincludeJayactualconstructor/retirement proof. WWFcurrent1e strictrebaseauthorized andnormalstackframecandidate in progress.


WWFcurrent5de+keepframe layer nativeall6idle48/walk48 passlowercost,96lagunchanged. Trialwwf_current_trial remainsprivate untildeeperstackIRQ proof. Source20pairedMain/NMIeach6 save1752cycles/update,retiredcontextbufferreaders onlydeadreturnleavesafterredirection. FreedKarnovgeneratedcandidateafterexactinstalledhashmatch,receiptpreserved.


Sharedheaderremainingowner nativepairs passed. Excitebike lag64->32, idle1490916->1257027/48 (~4873cycles/update) andwalk499197->421225/16. Shinobisaves696/update, DKJr/SuperSonic348, Bob~2436,MrGimmickunchanged. Scopeidentitycorrected raw36=Shinobi. SeparateJayraw16stacktypedA696path is9thhelperconsumer; watcherAAheader mustbe included, notonlyA7. Jaynativeunchangediscontrol, actualAAproducerproofstillpending. Candidateprivate.


RemainingabilitybatchCF4+ships4complete. CFall64lag;Vic0,Octopus6,TwinBee4,Pentarou6 over32shipupdates. ShipinputA16..19/B8..23 usesactual32updatewindow. SharedhelperincludesbothJayandSteveAAprefix viaA710alt20/40; expandrealconstructordomainaccordingly. Independentmodel8WRAMbankfixassigned todispatchagent. NoROMchange.


AbilitybatchQuickpassed current5de. ShinobiandThomas failpostattackrightwardprogress assertion; Shinobi96updateextendedwindowstillfails. Do notcreditthese aspassed orweakenmovementcheck; collectfailednative terminalstateandtraceactualinputs next. Othersinabortedbatchunrun. WWFactualHulkdeepbusyNMI passes minimumSP9D vsnativeglobalsending017A,sourceagentremainingcasesongoing.


Finalabilitybatch8finishing101/101shortinitialpower samples; includesmovefirstShinobi/Thomas cases with earlierfailedsimultaneouscasesretained. Populatedscreens/fullupgrades/longtransitionsremainoutstanding. Sharedpairedconstructorsnow10fixtures/nineprefixesinclShinobi36andJay/Steve16alts20/40 passactualfullcold+readback/commits. LivefooterNMIwritesproofnext.


WWF all6nativeB+A pairedgameplayfields pass. HULK/TED/BAM earlier;Honky/Randy/Andre nowpass. Bamterminalskippedcounter146->145only,notgameplaydifference;explicitcadencefield. Sourceall6IRQ324+6deepbusyNMI+retired21Bzeroread guardpass. Candidate50e6 on5de awaitingcurrentrecipefix andinstalledpathtest. No deliveryyet.


Nativefooterwatch batchpassedShinobi/Jay/Steve/Excite/Prince/Bub before nextownerfailedvalidate (validpairobservation orviolations unresolved). Do notclaimallownerspassed. Nextstepretainrawqm beforevalidate to distinguish nonobservedheader versusactualtailwrite. Completedproofs storedfooter_watch rows.


Footerwatchall10complete zerolivewrites/changes/violations. ValidpairedNMIpositive7cases; MrGimmick/Mini/Sonic0validpairedNMI notcreditedaspairedNMIcoverage. Gimmickseenprefixnone; Mini/Sonicvalidforegroundprefixseen. Strictvalidatefailurewasmissingpairedobservation, notwriteviolation. SourceAAJayStevePrince4typedtransitions+48publicrejections nowpass. WWFcurrenttrialTrue authoritative6families; interruptrefreshinprogresscandidate50e6unchanged.


Sharedpairedheader actualB+A nativecurrent50e6 all4sampled gameplayendpoints pass. Excite64->32lagagain;Bub64->64,Prince99->99,Shinobi32->32;costsreduced. Sourceproofbound5de/onebytelayer, WWFdisjoint. Candidateprivatependingfinalnormalproducerdomain assessment. Currentpair_header_current_ability receiptstored.



December 14 paired-header delivery: d97a43f7, one guarded byte at PRG65 AF30 on 50e6ecde. Constructors retain full payload readback and both full headers. Ten actual constructors, nine distinct prefixes, retirement and typed transitions passed. Native footer monitoring observed no mutations or violations; valid paired NMI observed for seven owners, unobserved for Mini/Sonic. Mr Gimmick is raw26 outside this helper; retained raw42 has no selectable row. Actual Downloads B+A runs for Excitebike and Prince matched tested candidate cycle totals. Excitebike opening lag64 to32; Prince lag unchanged. Same Drive file anonymously byte-verified. No arbitrary corrupted-tail or old-savestate guarantee.


December 14 CF/Metal delivery: 5240e50e, combined disjoint layers on d97a43f7. CF source saves1596 cycles/update, native savings vary with real IRQ phase. All4 CF classes passed opening, B+A and populated approach; all Metal counterparts passed too, with positive native paired-footer NMI coverage and no mutations. All5 actual Downloads B+A costs and complete endpoints match individual candidates. Most native lag counts unchanged; Beans populated missed reads245 to243. Iron measured240th Main endpoint is exact at X256/frame1144, including every phase field. Only the later terminal snapshot at frame1145 differs X256 to257 because another partial/unmeasured update may run before the end-frame callback; retained explicitly, not a measured-window gameplay divergence. All101 empty/short-ability baselines are not a claim of lag-free completion.31 populated samples completed, including Celeste/Mega Giant incomplete due leaving ordinary engine state. Same stable Drive file anonymously byte-verified. No videos or screenshots generated.


December14 renderer delivery0371b08c: attribute-aware carry loop inside existing PRG4 lease.342048 direct comparisons,656 complete world draws including firebars/lifts and72currentIRQ cuts pass. Four names each opening/B+A/populated pairs pass; all4actualDownloads B+A match tested candidates. Native opening savings tiny; Bowser populated saves1934cycles across192moving updates, source dense scenes up560cycles/draw. No measured lag-count change in these controls. MiniMario has zero native skipped-NMI counts and zero missed reads in current opening/B+A and tested first-enemy approach, with music active. This does not qualify every level or powered attack. Same stable public file exactbytes verified.
