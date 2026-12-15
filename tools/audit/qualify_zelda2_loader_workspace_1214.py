"""Actual current cold constructors and warm music workspace lifetime checks."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,traceback,inspect
import compose_zelda2_loader_workspace_1214 as C
import audit_zelda2_bgm_current_1214 as UI
import study_cf_main_hot_lag_1214 as Hot
import compose_sunny_events_hurry_area_1212 as Hurry
import compose_lazy_music_boot_1214 as Constructor
import qualify_empty_actor_music_m0_1214 as CurrentFixture
import check_sunny_cold_public_1212 as SunnyPublic
import component_sunny_native_1212 as SunnyNative

T,N=Hot.Main.T,Hot.Main.T.N
H=lambda b:sha256(b).hexdigest()
LEASE=lambda at:C.MAIN<=at<0xDC00 or C.AUX<=at<0xD780

def chunks(m,z):
    result=[]
    for c in z['chunks']:
        actual=bytes(m.ram[c['physical_bank']][c['origin']&8191:(c['origin']&8191)+len(c['data'])])
        result.append(dict(name=c['name'],bytes=len(actual),SHA256=H(actual),exact=actual==c['data']))
    assert all(v['exact']for v in result),result
    return result

def direct(raw,image,p,z):
    rows=[];initial=Hot.boot_banks(raw)[0]
    def make(data,obj):
        m=C.Routes.S.D.Bus(data,data[1048592+743*1024:1048592+756*1024])
        for i,b in enumerate(initial,4):m.ram[i][:]=b
        list.__setitem__(m,slice(C.Routes.S.START,C.Routes.S.END),obj['images']['HOOK'])
        return m
    old,new=make(raw,p['old']),make(image,p['new'])
    for target in (*range(1,16),0,12,0,7,0):
        pair=[]
        for m,obj in((old,p['old']),(new,p['new'])):
            m.ppu_reads=0;m.ppu_pages.clear()
            c=C.Routes.S.D.NesMPU(memory=m,pc=obj['symbols']['Route']);c.a=target;c.sp=0xd7;c.p=0x75;c.stPushWord(0x7aff)
            minimum=c.sp
            for steps in range(3000000):
                if(c.pc,c.sp)==(0x7b00,0xd7):break
                minimum=min(minimum,c.sp);assert m[c.pc],('GenericloadBRK',target,hex(c.pc))
                try:c.step()
                except BaseException:
                    print('DIRECT_FAILURE',target,'new'if obj is p['new']else'old',hex(c.pc),c.a,c.x,c.y,m.low,m.a,m.c,bytes(m[0:4]).hex(),flush=True);raise
            else:raise AssertionError(('Genericloadbound',target,hex(c.pc)))
            assert m.low==0 and m.c==4
            pair.append(dict(cycles=c.processorCycles,minimum_SP=minimum,reads=m.ppu_reads,
                pages=sorted(m.ppu_pages),cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
                bank5_6=[H(b)for b in m.ram[5:7]],bank7=H(m.ram[7])))
        assert pair[0]['bank5_6']==pair[1]['bank5_6']and pair[0]['bank7']==pair[1]['bank7']
        assert pair[0]['cookie']==pair[1]['cookie']and pair[0]['minimum_SP']==pair[1]['minimum_SP']
        rows.append(dict(target=target,before=pair[0],after=pair[1],all_Zelda_chunks=chunks(new,z)))
        print('ZELDA_ALL_GENERIC',target,pair[1]['cycles']-pair[0]['cycles'],flush=True)
    return dict(passed=True,rows=rows,all16_cache_tags_includingSunny=True,all_output_bytes_exact=True)

class WatchBus(Hot.Bus64):
    def __getitem__(self,at):
        if getattr(self,'lease_watch',False)and isinstance(at,int)and at>=0x8000:
            tag=self.rawtags[(at-0x8000)//8192]
            if tag==4 and LEASE(0xC000+(at&8191)):
                self.lease_reads[(getattr(self,'lease_pc',None),0xC000+(at&8191))]+=1
        return super().__getitem__(at)

class WatchCPU(CurrentFixture.CurrentAuditCPU):
    def step(self):
        self.memory.lease_pc=T.point(self)
        return super().step()

def menu(image,p,z):
    rows=list(UI.PackedMenu.read_rows(image));names=list(map(UI.label,rows));choices=C.Routes.C.choices(p['old'])
    owners={}
    for i,r in enumerate(rows):
        value=choices('Browser',{0x7308:128,0x73c9:i,0x73ca:0})
        if value is not None:owners.setdefault(value,[]).append((i,names[i]))
    assert set(owners)==set(range(16)),owners
    result=[]
    f=T.Q.P.O.UI.F;space=dict(vars(f));text=inspect.getsource(f.invoke)
    assert text.count('range(500000)')==1
    exec(compile(text.replace('range(500000)','range(3000000)'),__file__+'::actualMenuColdBound','exec'),space)
    with T.context(),patch.object(T.W,'ControllerBus',WatchBus),patch.object(N,'Bus',WatchBus),patch.object(N,'NesMPU',WatchCPU),patch.object(f,'NesMPU',WatchCPU),patch.object(f,'invoke',space['invoke']):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image),0)
        N.invoke(m,'SoundTestEnter');N.invoke(m,'SoundTestBuildPage');N.put(m,CrossoverMenuState=8)
        def press(button):T.Q.P.O.UI.key(m,button);T.Q.P.O.UI.key(m,0)
        def go(index):
            for _ in range(len(rows)):
                if N.get(m,'SoundTestHero')==index:return
                press(4)
            raise AssertionError(('BGMnavigation',index,N.get(m,'SoundTestHero')))
        def play(index,cue=0,watch=False):
            go(index)
            for _ in range(cue):press(1)
            m.lease_reads=Counter();m.lease_watch=watch;press(128)
            for _ in range(4):Hot.normal_nmi(m)
            m.lease_watch=False
            reads=list(m.lease_reads)
            press(16)
            assert not reads,('WarmSunny/Zelda accessed cold workspace',names[index],cue,reads[:15])
            return dict(name=names[index],cue=cue,all_Zelda_chunks=chunks(m,z),warm_lease_reads=len(reads))
        for tag,aliases in owners.items():
            if tag==0:continue
            i,name=aliases[0];chain=[]
            chain.append(play(i))
            chain.append(play(names.index('ZELDA II LINK'),2,True))
            # Changing owner resets the selected cue. Move throughSunny before
            # asecondgenuineZelda selection so Castle is exactly cue3.
            chain.append(play(names.index('SUNNY'),0,True))
            chain.append(play(names.index('ZELDA II LINK'),3,True))
            chain.append(play(names.index('SUNNY'),13,True))
            chain.append(play(i))
            result.append(dict(tag=tag,all_owner_rows=aliases,chain=chain))
            print('ZELDA_UI_CHAIN',tag,name,'PASS',flush=True)
        # All14 UI requests on each warm private owner, beyond the two damaged
        # Zelda themes. A direct selectedcue reset uses only theactualDpad.
        for name in('ZELDA II LINK','SUNNY'):
            other=names.index('MARIO')
            for cue in range(14):
                go(other);go(names.index(name));play(names.index(name),cue,True)
        return dict(passed=True,actual_outer_menu_sequences=result,all_generic_owner_rows=owners,
            warm_Zelda_and_Sunny_requests=28,normal_NMI_per_request=4,
            all_five_Zelda_chunks_exact_after_every_request=True,
            no_warm_Zelda_Sunny_reads_of_retired_directory_or_gap=True),m

def cold_reentry(raw,image,m):
    prefix=image[1048592+743*1024:1048592+744*1024]
    rows=[]
    # Fullcookie11 is theonlywarmstate; eachindividualheaderbyte failure
    # follows theactual existingconstructor, not a new fallbackpredicate.
    for cookie in (bytes.fromhex('53590b03'),bytes.fromhex('00590b03'),bytes.fromhex('53000b03'),bytes.fromhex('53590003'),bytes.fromhex('53590b00')):
        with patch.object(Hot,'boot_banks',lambda unused:(tuple(bytes(b)for b in m.ram[4:8]),{})):
            q=WatchBus(dict(T.W.Symbols.bundle(),raw=image))
        q.raw_page(1,0xbe);q.raw_page(2,0xce);q[0x145]=0xbe;q[0x7da1]=0xce
        for at,value in((0x6002,4),(0x779,0xa0),(0x77a,0),(0x146,0),(0,0x37),(1,0x49)):q[at]=value
        q.ram[4][0x1ff0:0x1ff4]=cookie
        c=Hot.Boot.NesMPU(memory=q,pc=Constructor.START);c.a=0x85;c.x=0x39;c.y=0x67;c.p=0x75;c.sp=0xd7;c.stPushWord(0x5aff)
        entries=0;exact=False
        for steps in range(8000000):
            if(c.pc,c.sp)==(0x5b00,0xd7):break
            if T.point(c)==(4,0xd900):
                assert bytes(q.ram[4][0x1800:0x1c00])==prefix,'Cold kernel entered before full prefix rehydration'
                entries+=1;exact=True
            assert q[c.pc],('ReentryBRK',T.point(c));c.step()
        else:raise AssertionError('ActualA62reentrybound')
        assert entries==(cookie!=bytes.fromhex('53590b03'))
        assert bytes(q.ram[4][0x1ff0:0x1ff4])==bytes.fromhex('53590b03')
        rows.append(dict(input_cookie=cookie.hex(),fullcold_entries=entries,full1KiBprefix_exact_before_D900=exact,
            cycles=c.processorCycles,all_Zelda_chunks=chunks(q,UI.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2')))))
        print('ZELDA_REENTRY',cookie.hex(),entries,flush=True)
    return dict(passed=True,rows=rows,normal_forcedblank_constructor=True)

def static_lifetime(raw,image,p,z):
    bank=Hot.boot_banks(raw)[0][0];sun=SunnyPublic.component();host=Hurry.host_component();bound=[]
    for name,data in sun['images'].items():
        at=sun['slots'][name][0];assert bank[at&8191:(at&8191)+len(data)]==data,name
        assert not any(LEASE(i)for i in range(at,at+len(data))),name
        bound.append(dict(name=name,CPU=[at,at+len(data)],SHA256=H(data)))
    assert sun['slots']['SY_CORE'][0]+len(sun['images']['SY_CORE'])==C.AUX
    assert sun['slots']['SY_PUBLIC'][0]==0xD780
    assert len(host['image'])==302 and bank[0x43d:0x56b]==host['image']
    # Full source CFG, not a playback-prefix disassembly. All encoded
    # branches/JSRs and absolute readers were emitted by thiscurrentcomponent.
    indexed=[];direct=[];indirect=[]
    for row in sun['instructions']:
        mode=row['mode'];v=row.get('operand');op=row['op']
        if mode in('inx','iny','ind'):indirect.append((row['pc'],op,mode,v))
        if isinstance(v,int)and mode in('abs','abx','aby')and op not in('JSR','JMP'):
            domain=range(v,v+(256 if mode in('abx','aby')else 1))
            if any(LEASE(a)for a in domain):indexed.append((row['pc'],op,mode,v))
        if op in('JSR','JMP')and mode=='abs'and isinstance(v,int)and LEASE(v):direct.append(row)
    assert not indexed and not direct,('Sunny current full emitted readers/edges',indexed,direct)
    source,closure,code,path,digest=SunnyNative.inputs()
    assert not closure['code_closure']['unresolved_edges']
    expanded=closure['complete_song_data']['expanded_data_ranges_by_physical_bank']
    assert all(0x8000<=int(r['start'],16)<=int(r['end'],16)<0xA000 for spans in expanded.values()for r in spans)
    # Every indirect music-data pointer remains in the real selected score
    # Awindow, or SyReadCore's copied676-byte fixed raw table. Neither can
    # select physicalRAM4D767 or DA2C. The sole public indirect call uses the
    # explicit4 Init/PlaySong/Update/Stop targets emitted by theboundhost.
    api=dict(sun['APIs']);assert set(api)=={'Init','PlaySong','Update','Stop'}
    assert all(not LEASE(v)for v in api.values())
    constructor=Constructor.program()['before'];at=Constructor.AT
    assert raw[at:at+len(constructor)]==constructor
    text=Constructor.Old.SOURCE.replace('cmp #6\nbne SyCold','cmp #11\nbne SyCold').replace('cmp #1\nbne SyCold','cmp #3\nbne SyCold')
    assert text.index('SyCopyPage:')<text.index('SyVerifyPage:')<text.index('jsr $d900')
    # The secondarycold kernel publishesversion11 only aftereveryoriginal
    # andZelda output is finished. DB00 is copiedfresh before its sole jump.
    archive=UI.Zelda.Common.ROOT/'tools/audit/component_music_archive_1213.py'
    from component_music_archive_1213 import BOOT,LOADER
    assert BOOT.index('sta $db00,x')<BOOT.index('jmp $db00')
    assert LOADER.index('jsr $d800')<LOADER.index('Done:')<LOADER.index('sta $dff2')
    assert 'lda #11\n sta $dff2' in LOADER
    # Zelda's entire original CFG is closed; split score pointers are mapped
    # into exactly the two source chunks. All57privatebytes are outsideRAM4.
    nsf,original,payload=UI.Zelda.Common.sources();cfg=UI.Zelda.Common.cfg(payload)
    assert len(cfg)==1238 and z['score_chunks']==((0xA000,0xA5CE,0xA56B),(0xA5CE,0xA936,0xBC00))
    assert all(not LEASE(0xC000+(c['origin']&8191)+i)for c in z['chunks']if c['physical_bank']==4 for i in range(len(c['data'])))
    actual_reader=bytes(bank[0x19e1:0x1a26]);assert len(actual_reader)==69
    return dict(passed=True,current_Sunny_images=bound,current_Sunny_host_SHA256=H(host['image']),
        original_Sunny_complete_CFG_instructions=len(code),current_Sunny_emitted_instructions=len(sun['instructions']),
        direct_or_256indexed_reader_intersections=[],direct_code_edge_intersections=[],
        Sunny_indirect_contract=dict(sites=indirect,score_domains=expanded,public_call_targets=api,
            fixed_raw_table=[0xC000,0xC2A4],source_closure_receipt=str(path.relative_to(C.ROOT)),source_closure_SHA256=digest),
        Zelda_original_CFG_instructions=len(cfg),Zelda_score_map=z['score_chunks'],
        full_A62_constructor_SHA256=H(constructor),full_1024B_prefix_SHA256=H(raw[1048592+743*1024:1048592+744*1024]),
        unchanged_live_69B_stream_reader_SHA256=H(actual_reader),preserved_live_reader_state=[0xDA26,0xDA2C],
        order='A62copy1024→verify1024→D900 originalrows→copy256 freshsecondaryDB00→allZelda rows→cookie11commit. Allgeneric loads recopy491B before Dispatch. SunnyRestore usesonlyD800,D9E1 and DA26..DA2B.',
        partial_cookie_contract='Version11 readiness is first published afterallcompleteoutputs. A62performsfull4bytecheck, invalidheaders underforcedblank recopybeforeD900. Genericexistingbytes1/2predicate is unchanged; no new partialready producer.',
        gap_ownership='Exact compiledSY_CORE endsD767; exact publicwrapper beginsD780. No direct/indexed reader reachesgap. Warmtypedindirect inputs are confined to complete score/staticraw domains.',
        cold_failure_contract='Existing visible-mask refusal/copy-readback/header guards remainbyteexact. No fabricatedPPUerror or arbitrarycorruptedtuple acceptance isclaimed.',
        ROM_changed_offsets=[dict(offset=at,bytes=len(old),before_SHA256=H(old),after_SHA256=H(new))for at,old,new in p['records']],
        source_bindings={str(Path(s).resolve().relative_to(C.ROOT)):H(Path(s).read_bytes())for s in(__file__,C.__file__,SunnyNative.__file__,SunnyPublic.__file__,Hurry.__file__,Constructor.__file__,archive)})

def run(output):
    raw=T.ROM.read_bytes();p=C.program(raw);image=C.transform(raw,grant=True)
    assert C.transform(image,True,grant=True)==raw
    z=UI.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,installed=False,allocation_granted=False,
        current_SHA256=H(raw),candidate_SHA256=H(image),inverse_exact=True,
        composer_SHA256=H(Path(C.__file__).read_bytes()),source_SHA256=H(Path(__file__).read_bytes()))
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes());prior=aggregate.get('ZeldaII_workspace_qualification_1214',{})
    aggregate['ZeldaII_workspace_qualification_1214']=q
    def save():path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    save()
    try:
        if prior.get('candidate_SHA256')==H(image)and prior.get('all_generic_loads',{}).get('passed'):
            q['all_generic_loads']=prior['all_generic_loads']
        else:q['all_generic_loads']=direct(raw,image,p,z)
        save()
        if prior.get('candidate_SHA256')==H(image)and prior.get('actual_UI_returns',{}).get('passed')and prior.get('actual_cold_reentry',{}).get('passed'):
            q['actual_UI_returns']=prior['actual_UI_returns'];q['actual_cold_reentry']=prior['actual_cold_reentry']
        else:
            q['actual_UI_returns'],m=menu(image,p,z);save()
            q['actual_cold_reentry']=cold_reentry(raw,image,m);save()
        h=Hurry.host_component();bank=Hot.boot_banks(raw)[0][0]
        assert bank[0x43d:0x43d+len(h['image'])]==h['image']
        q['current_Sunny_host_finite']=Hurry.finite(h)
        q['source_lifetime_binding']=static_lifetime(raw,image,p,z);save()
        q['original_note_and_APU_comparison']=UI.run(image,96,'MR GIMMICK',True)
        assert q['original_note_and_APU_comparison']['passed']
        assert C.transform(image,grant=True)==image and C.transform(raw,True,grant=True)==raw
        q['passed']=True
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:save();print('ZELDA_WORKSPACE_QUALIFICATION',q['passed'],flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);run(ap.parse_args().output)
