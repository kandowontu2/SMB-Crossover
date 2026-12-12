"""Invert and trap current DW-bank50 holes before conditional TMNT reuse.

Only an aggregate receipt is written. All original/current/poisoned images and
CPU fixtures stay in memory. This does not execute a newly installed TMNT host.
"""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import json
import traceback
from unittest.mock import patch

import audit_dw_music_space_1212 as Space
import check_scrooge_dw_1212 as DwProof
import check_pit_shared_1212 as Shared
import check_scrooge_space_1212 as OldSpace
import check_pit_ingress_menu_1212 as Menu
import run_wwf_continuous_1212 as Latest

ROOT, H, off = Space.ROOT, Space.H, Space.off
T, N, D, Fast = Shared.T, Shared.N, DwProof.D, DwProof.Fast
OUT = ROOT / 'build/tmnt-dw-retire-1212/receipt.json'
PIN = Latest.PIN
SLOTS = ((0xc000,0xc118,'TN_TAIL'), (0xccb0,0xccf4,'TN_HEAD'),
         (0xcf20,0xda92,'TN_CORE'), (0xda92,0xdf7a,'TN_HELPERS'),
         (0xc3da,0xc76f,'extra_host_helpers'))
LIMITS = tuple((lo-0xc000,hi-0xc000) for lo,hi,_ in SLOTS)
FOREIGN = ('SCROOGE MCDUCK','FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF',
           'OCTOPUS','TWINBEE','PENTAROU','SMB2 MARIO','SMB3 MARIO','KIRBY',
           'PIT','GB PIT','VIC VIPER','CHIP','DALE','SMB3 LUIGI','RYGAR',
           'SAMUS ARAN','ROGUE DAWN','HULK HOGAN')


def protected(m,address):
    if not 0x8000 <= address < 0x10000:
        return False
    tag = m.rawtags[(address-0x8000)//8192]
    return tag == 0xb2 and any(lo <= (address & 8191) < hi for lo,hi in LIMITS)


class Bus(T.AuditBus):
    reads = 0
    def __getitem__(self,address):
        if isinstance(address,int):
            assert not protected(self,address), ('Proposed DW retirement read/fetch',getattr(self,'tmnt_reader',None),hex(address),tuple(self.rawtags))
            if address >= 0x8000:
                type(self).reads += 1
        return super().__getitem__(address)


class CPU(Shared.CPU):
    def step(self):
        m=self.memory
        m.tmnt_reader=T.point(self)
        assert not protected(m,self.pc), ('Proposed DW retirement fetch',T.point(self))
        return super().step()


class Mapped(DwProof.Memory):
    def __getitem__(self,address):
        if isinstance(address,int) and 0xa000 <= address < 0xc000:
            assert not any(lo <= (address & 8191) < hi for lo,hi in LIMITS), ('Mapped DW read/fetch of proposed hole',hex(self.current_pc),hex(address))
        return super().__getitem__(address)


class Original(DwProof.SourceReads):
    def __getitem__(self,address):
        if isinstance(address,int) and 0xa000 <= address < 0xc000:
            assert not any(lo <= (address & 8191) < hi for lo,hi in LIMITS), ('Original DW read/fetch of proposed hole',hex(self.current_pc),hex(address))
        return super().__getitem__(address)


def layout(raw):
    evidence_path=ROOT/'docs/qa/dw-space-1212.json'
    evidence=json.loads(evidence_path.read_bytes())
    assert H(evidence_path.read_bytes())=='536914d50244dbf561c6be8a60c17d4755e1a4263d2f0350742846618f42f309'
    player_path=ROOT/'docs/qa/tmnt-player-1212.json'
    player=json.loads(player_path.read_bytes())
    assert evidence['passed'] and player['passed'] and evidence['current_SHA256']==player['ROM_SHA256']==PIN
    p=Space.Dw.program();native=p['native'];payload=p['old']['source_payload']
    poison=bytearray(raw);rows=[]
    for lo,hi,name in SLOTS:
        a,z=off(50,lo),off(50,hi-1)+1
        before=raw[a:z]
        assert before==payload[lo-0xa000:hi-0xa000], ('Original DW preimage',name)
        assert any(r['bank']==50 and r['C'][0]<=lo<hi<=r['C'][1] for r in evidence['candidate_spans']),name
        if name!='extra_host_helpers':
            r=next(r for r in player['layout'] if r['section']==name)
            assert r['CPU_half_open']==[lo,hi] and r['file_half_open']==[a,z] and H(before)==r['preimage']
        poison[a:z]=bytes(v^255 for v in before)
        rows.append(dict(section=name,bank=50,C=[lo,hi],A=[lo-8192,hi-8192],file=[a,z],bytes=hi-lo,
                         preimage_SHA256=H(before),inverted_SHA256=H(poison[a:z])))
    assert sum(r['bytes'] for r in rows)==5451
    image=bytes(poison)
    assert sum(x!=y for x,y in zip(raw,image))==5451
    host=Space.Current.program()
    for name,blob in host['a']['images'].items():
        pc=Space.Current.Host.SLOTS[name][0]
        assert raw[off(102,pc):off(102,pc)+len(blob)]==blob
    for name,blob in native['images'].items():
        pc=0xc000 if name=='DW_CORE' else native['APIs']['Dispatch']
        assert raw[off(51,pc):off(51,pc)+len(blob)]==blob
    table=host['symbols']['JDwTracks'];requests=list(raw[off(102,table):off(102,table)+12])
    roles=dict(zip(Space.ROLES,[v+1 for v in requests],strict=True))
    assert roles==evidence['current_one_based_roles'] and roles['underground']==10
    proof=json.loads((ROOT/'docs/qa/scrooge-dw-1212.json').read_bytes())
    graph,score=Space.capture_graph(dict(p['old'],role_plan=roles),proof['stages']['native_prefixes'])
    assert graph['score_data_bytes']==4940 and graph['typed_nodes']==4055
    producer=Space.Proven.producer_closure(p['old'])
    direct=set()
    for pc,r in p['old']['original_code'].items():
        if r['mode'] in ('abs','abx','aby') and r['value'] is not None and r['value']>=0x8000 and r['name'] not in ('JMP','JSR','STA'):
            assert r['name'] in Space.READS
            direct.update(range(r['value'],r['value']+(256 if r['mode'] in ('abx','aby') else 1)))
    first,last=producer['instrument_effective_range']
    protected_virtual=score|direct|set(range(first,last+1))
    assert len(protected_virtual)==6950
    for lo,hi,name in SLOTS:
        assert not protected_virtual & set(range(lo-8192,hi-8192)),name
    occupied=[]
    for r in host['sc']['fragments']:
        occupied.append((r['offset'],r['offset']+len(r['data']),'Scrooge'))
    authority=Space.Current.Area.Core.Native.Areas.Classes.Joint.authority()
    stale=[]
    for r in authority['packing']['placements']:
        a,z=r['new_span'];assert raw[a:z]==image[a:z], ('Changed historical payload placement',r['id'],[a,z])
        if H(raw[a:z])!=r['SHA256']:
            stale.append(dict(id=r['id'],file=[a,z],historical_SHA256=r['SHA256'],current_SHA256=H(raw[a:z]),
                              scope='Historical record changed before49c43b0f; current bytes untouched and placement excluded.'))
        occupied.append((a,z,'encoded'+str(r['id'])))
    for r in rows:
        a,z=r['file']
        assert all(z<=lo or hi<=a for lo,hi,_ in occupied),r
    # The only DMC data touched by current shared native owners is elsewhere.
    assert raw[off(43,0xf140):off(43,0xf641)]==image[off(43,0xf140):off(43,0xf641)]
    tail=off(50,0xdf80)
    assert raw[tail:tail+128]==image[tail:tail+128]
    for bank in(49,126):
        assert raw[off(bank,0x8000):off(bank,0x8044)]==image[off(bank,0x8000):off(bank,0x8044)]==native['fixed_irq']
    return image,roles,p,dict(passed=True,slots=rows,total_bytes=5451,actual_DW_roles=roles,
        source_NSF_SHA256=H(p['old']['source_NSF']),score_graph=graph,all256_direct_indexes_and256_instruments=True,
        protected_original_data_bytes=6950,all_named_Scrooge_and54_encoded_payloads_disjoint=True,
        historical_record_hashes_changed_before_this_probe=stale,
        inverted_every_requested_byte=True,physical49_126_IRQ68_literal=True,C50_DF80_tail_literal=True,
        existing_Parodius_DMC1281_literal=True,reader_domain=DwProof.reader_domain())


def native_roles(raw,image,roles,p):
    data=p['old']['source_payload'];rows=[];n=p['native']
    b49,b50=off(49,0xa000),off(50,0xa000)
    native_before=dict(n,raw49=raw[b49:b49+8192],raw50=raw[b50:b50+8064])
    native_after=dict(n,raw49=image[b49:b49+8192],raw50=image[b50:b50+8064])
    for role,song in roles.items():
        source=Original(data,p['old']);a=Mapped(data,native_before,True);z=Mapped(data,native_after,True)
        a[3],a[4]=z[3],z[4]=0xa7,0x59
        stores=0;digest=D.sha256();minimum=255
        for frame in range(257):
            cpus=[]
            for side,m in enumerate((source,a,z)):
                np=p['old'] if not side else native_before if side==1 else native_after
                if side:list.__setitem__(m,np['fields']['GuestMixMask'],(0,8,15,255)[frame&3])
                entry=(0x8003 if frame==0 else 0x8000) if not side else np['APIs']['Init' if frame==0 else 'Play']
                c,low=Fast.call(m,np,entry,song-1 if frame==0 else 0,flags=0x24)
                cpus.append(c);minimum=min(minimum,low)
            ca,cb,cz=cpus
            assert(ca.a,ca.x,ca.y,ca.p&0xcf,ca.sp)==(cz.a,cz.x,cz.y,cz.p&0xcf,cz.sp),('Source CPU',role,frame)
            assert(cb.a,cb.x,cb.y,cb.p,cb.sp,cb.processorCycles)==(cz.a,cz.x,cz.y,cz.p,cz.sp,cz.processorCycles)
            assert D.projection(source)==D.projection(a)==D.projection(z),('Source160',role,frame)
            assert source.events==a.events==z.events and source.mapper==a.mapper==z.mapper,('APU/mapper',role,frame)
            assert bytes(a[:256])==bytes(z[:256]) and bytes(a[0x7400:0x74a4])==bytes(z[0x7400:0x74a4])
            assert (z[3],z[4],z.low_bank,z.bank)==(0xa7,0x59,126,50)
            assert all(not(at==0x4015 and value&16) and not 0x4010<=at<=0x4013 for at,value in source.events),'DW unexpected DMC producer'
            stores+=len(source.events)
            digest.update(bytes(v for at,value in source.events for v in(at&255,value)))
        rows.append(dict(role=role,song=song,Play_calls=256,Init_calls=1,three_way_calls=257,
                         ordered_APU_stores=stores,ordered_APU_SHA256=digest.hexdigest(),minimum_SP=minimum,
                         source160_AXYP_SP_APU_mapper_exact=True,poison_cycles_ZP_private_state_exact=True))
        print('TMNT_DW_NATIVE',role,song,flush=True)
    return dict(passed=True,all12_current_requests=True,rows=rows,three_way_API_cases=3084,
                cave_track10=True,retired_reads_or_fetches=0,DW_DMC_enable_or_descriptor_writes=0)


def tick_pair(pair,label,fields=None,watch=None):
    for m in pair:
        if fields:N.put(m,**fields)
    cpus=[Shared.full(m,watch if i else None) for i,m in enumerate(pair)]
    T.equal(*pair,label,[T.regs(c) for c in cpus])
    assert cpus[0].processorCycles==cpus[1].processorCycles
    return cpus


def dw_world(raw,image,roles,p):
    pair=[T.Q.P.start(code,'DARKWING DUCK') for code in(raw,image)]
    T.equal(*pair,'DW genuine cold/menu/Start',[m.joint_last_Main for m in pair])
    heads={r['pc'] for r in p['native']['instructions']}
    host_heads={r['pc'] for r in Space.Current.program()['a']['instructions']}
    api=p['native']['APIs'];rows=[];cuts=[];minimum=255;vectors=0
    for role,(area,event) in Shared.Flat.ROLES.items():
        fields=dict(AreaMusicQueue=area,EventMusicQueue=event)
        calls=[]
        def record(c):
            if T.point(c)==(0xb3,api['Init']):calls.append(c.a+1)
        for i in range(4):
            seed=N.fork(pair[1]) if i==0 and role in('ground','underground','die','hurry') else None
            cpus=tick_pair(pair,('DW role',role,i),fields if i==0 else None,record)
            minimum=min(minimum,cpus[1].shared_summary['minimum_SP'])
            if seed is not None:
                N.put(seed,**fields);seen=set();masked=0
                def watch(c):
                    nonlocal masked,vectors
                    tag,pc=T.point(c)
                    if not(tag==0xb3 and pc in heads or tag==0xe6 and pc in host_heads):return
                    if c.p&4:
                        if not masked:
                            before=T.regs(c);clock=c.processorCycles;c.irq()
                            assert T.regs(c)==before and c.processorCycles==clock
                        masked+=1;return
                    view=c.memory.rawtags[0]
                    if view in seen:return
                    assert view in(0xfe,0xb1)
                    for pending in(0,128):
                        cycles,_=Shared.IRQ.vector(c,pending,cpus[1]);assert cycles==120;vectors+=1
                    cuts.append(dict(role=role,tag=tag,PC=pc,SP=c.sp,P=c.p,lower=view,pending_vectors=2))
                    seen.add(view)
                replay=Shared.full(seed,watch)
                assert T.regs(replay)==T.regs(cpus[1]) and T.J.state(seed)==T.J.state(pair[1])
        actual_role='normal' if role=='ground' else role
        assert calls and all(song==roles[actual_role] for song in calls),('Actual host request',role,calls,roles[actual_role])
        rows.append(dict(role=actual_role,queue=[area,event],actual_Init_requests=calls,NMI_pairs=4))
    extra=(('pause',dict(GamePauseStatus=1,PauseSoundQueue=1)),('paused_queue',dict(AreaMusicQueue=4,EventMusicQueue=0)),
           ('resume',dict(GamePauseStatus=0,PauseSoundQueue=2)),('effects',dict(Square1SoundQueue=1,Square2SoundQueue=128,NoiseSoundQueue=1)),
           ('Scrooge_handoff',dict(DarkwingVariant=0,AreaMusicQueue=1,EventMusicQueue=0)),
           ('DW_reacquire',dict(DarkwingVariant=1,AreaMusicQueue=1,EventMusicQueue=0)),
           ('foreign_release',dict(SelectedCharacter=0,AreaMusicQueue=1,EventMusicQueue=0)))
    for label,fields in extra:
        for i in range(2):tick_pair(pair,('DW transition',label,i),fields if i==0 else None)
    assert vectors and {r['lower'] for r in cuts}=={0xfe,0xb1}
    return dict(passed=True,cold_starts=2,NMI_pairs=62,current_role_rows=rows,transitions=[x[0] for x in extra],
                IRQ_pending_vectors=vectors,IRQ_cuts=cuts,IRQ_cycles=120,minimum_SP=minimum,
                all_hardware_nonstack_RAM_private_WRAM_maps_SMC33_live_stack_and_cycles_exact=True)


def foreign(raw,image,name):
    pair=[T.Q.P.start(code,name) for code in(raw,image)]
    T.equal(*pair,(name,'actual cold/menu/Start'),[m.joint_last_Main for m in pair])
    phases=(dict(AreaMusicQueue=1,EventMusicQueue=0),dict(AreaMusicQueue=4,EventMusicQueue=0),
            dict(AreaMusicQueue=16,EventMusicQueue=0),dict(AreaMusicQueue=0,EventMusicQueue=1),
            dict(Square1SoundQueue=1,Square2SoundQueue=128,NoiseSoundQueue=1),dict(GamePauseStatus=1,PauseSoundQueue=1),
            dict(GamePauseStatus=0,PauseSoundQueue=2),dict(SelectedCharacter=0,AreaMusicQueue=1,EventMusicQueue=0))
    for i,fields in enumerate(phases):tick_pair(pair,(name,i),fields)
    return dict(passed=True,name=name,cold_starts=2,NMI_pairs=len(phases),all_hardware_RAM_SMC33_live_stack_cycles_exact=True)


def menus(raw,image):
    pair=[T.Q.P.start(code,'MARIO') for code in(raw,image)]
    tables=Space.Current.Host.Pit.Base.Menu.program()['tables']
    dw_rows=[i for i in range(42) if tables['SoundTestHeroIds'][i]==12 and tables['SoundTestVariantValue'][i]==1]
    assert len(dw_rows)==1
    count=0
    for row in range(42):
        for kind in(0,1):
            for m in pair:
                N.put(m,CrossoverMenuState=8,SoundTestHero=row,SoundTestKind=kind,SoundTestIndex=0,SoundTestPlaying=0,
                      CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0)
                N.invoke(m,'SoundTestInput')
            tick_pair(pair,('browser',row,kind,'Play'))
            for m in pair:
                N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);N.invoke(m,'SoundTestInput')
            tick_pair(pair,('browser',row,kind,'Stop'));count+=1
    # Actual DW Audio Test uses the14 cue rows, two of which are silence/fallback.
    for index in range(14):
        for m in pair:
            N.put(m,CrossoverMenuState=8,SoundTestHero=dw_rows[0],SoundTestKind=0,SoundTestIndex=index,SoundTestPlaying=0,
                  CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0)
            N.invoke(m,'SoundTestInput')
        tick_pair(pair,('DW browser',index,'Play'))
        for m in pair:
            N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);N.invoke(m,'SoundTestInput')
        tick_pair(pair,('DW browser',index,'Stop'))
    return dict(passed=True,all42_rows_music_and_SFX_Play_Stop_cases=count,DW_row=dw_rows[0],DW_music_choices=14,NMI_pairs=196)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,Git=False,Downloads_writes=0,input_SHA256=PIN,stages={},foreign=[])
    own=Path(__file__).relative_to(ROOT).as_posix()
    if OUT.exists() and 'bindings' in json.loads(OUT.read_bytes()):
        q=json.loads(OUT.read_bytes());assert q['input_SHA256']==PIN
        assert all(p==own or H((ROOT/p).read_bytes())==v for p,v in q['bindings'].items())
        if q['bindings'].get(own)!=H(Path(__file__).read_bytes()):
            q.setdefault('observer_revisions',[]).append(dict(prior_checker=q['bindings'][own],prior_receipt=H(OUT.read_bytes()),
                prior_failure=q.get('failure'),completed_stages=list(q['stages']),completed_foreign=[r['name'] for r in q['foreign']]))
        q.pop('failure',None);q['passed']=False
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        raw=Latest.C.ROM.read_bytes();assert H(raw)==PIN
        image,roles,p,geometry=layout(raw)
        paths=[Path(__file__),Path(Space.__file__),Path(DwProof.__file__),Path(Shared.__file__),Path(OldSpace.__file__),Path(Menu.__file__),
               Path(Space.Dw.__file__),Path(Space.Current.__file__),Path(Space.Proven.__file__),Path(Fast.__file__),Path(D.__file__),
               ROOT/'docs/qa/dw-space-1212.json',ROOT/'docs/qa/tmnt-player-1212.json',ROOT/'docs/qa/scrooge-dw-1212.json']
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes()) for path in paths}
        q.update(poison_SHA256=H(image),geometry=geometry)
        save();print('TMNT_DW_GEOMETRY_PASS',flush=True)
        if 'native_roles' not in q['stages']:
            q['stages']['native_roles']=native_roles(raw,image,roles,p);save()
        if 'directories' not in q['stages']:
            with patch.object(OldSpace.Retire,'TARGET_BANKS',{50}):
                q['stages']['directories']=OldSpace.Retire.directories(raw,image)
            q['stages']['directories']['scope']='Fresh current public144/RDA224/private4/named ART exclusion of physical50; no synthesized pointer or stale save-state grant.'
            save();print('TMNT_DW_DIRECTORIES_PASS',flush=True)
        q['stages']['fixed_IRQ']=Shared.IRQ.fixed(raw,image)
        with ExitStack() as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.W,'ControllerBus',Bus))
            stack.enter_context(patch.object(N,'NesMPU',CPU));stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi));stack.enter_context(patch.object(Shared,'CPU',CPU))
            if 'DW_world_IRQ' not in q['stages']:
                q['stages']['DW_world_IRQ']=dw_world(raw,image,roles,p);save();print('TMNT_DW_WORLD_IRQ_PASS',flush=True)
            for name in FOREIGN:
                if any(r['name']==name for r in q['foreign']):continue
                q['foreign'].append(foreign(raw,image,name));save();print('TMNT_DW_FOREIGN',name,flush=True)
            if 'menus' not in q['stages']:
                q['stages']['menus']=menus(raw,image);save();print('TMNT_DW_MENUS_PASS',flush=True)
        assert all(H((ROOT/p).read_bytes())==v for p,v in q['bindings'].items())
        q.update(passed=True,retirement_granted_for_registered_initialized_owners=True,retired_bytes=5451,retired_reads_or_fetches=0,
                 observed_ROM_reads=Bus.reads,bindings_unchanged=True,
                 conditions=['Exact49c43b0f preimages and five listed physical50 intervals only; retain C50 DF80..E000 and every other current owner.',
                     'Keep physical49/126 lower IRQ clones, all E vectors, DW C51 core/dispatch and every preserved source score/instrument/direct byte.',
                     'Registered fresh initialized12-role DW/public/RDA/private/ART/control scope; malformed state/pointers or old save states excluded.',
                     'New TMNT execution, bank publication, RAM/SMC loans, DMC lifetime and IRQ/native timing still require their own integration proof.'])
    except BaseException as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());raise
    finally:
        q['writer_stopped']=True;save();print('TMNT_DW_RETIRE_RECEIPT',q['passed'],H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
