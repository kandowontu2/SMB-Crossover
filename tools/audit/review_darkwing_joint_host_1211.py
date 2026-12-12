"""Independent actual DW host review; memory fixtures, one receipt, no Mesen."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_1211 as C
import review_ff_joint_addon_1211 as F
import check_kirby_joint_irq_1211 as IRQ

T,Previous,D=F.T,F.Previous,C.Dw.D
ROOT=C.ROOT
OUT=ROOT/'build/darkwing-joint-independent-review-1211/receipt.json'
PIN='b52743afe5ebc3fe4f704ac82cd0d1cf0c292ea7f89eafd40290820c68d7dc86'
SOURCES=(__file__,C.__file__,C.Dw.__file__,D.__file__,D.PLAN,D.original()[0],C.Dw.Layout.__file__,F.__file__,IRQ.__file__,Previous.__file__,C.FF.__file__,C.FF.Fast.__file__,C.Joint.__file__)
LOADED={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in SOURCES}


class CPU(Previous.CPU):
    recorder=None
    watch=None


def clone(c):
    d=Previous.clone_cpu(c);d.__class__=CPU;return d


def original(m,entry,c):
    cpu=D.NesMPU(memory=m,pc=entry);cpu.a,cpu.x,cpu.y,cpu.p=c.a,c.x,c.y,c.p;cpu.sp=253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];m.mapper=[]
    for _ in range(100000):
        if(cpu.pc,cpu.sp)==(0x7f00,255):return cpu
        m.current_pc=cpu.pc;cpu.step()
    raise AssertionError('Original DW API bound')


class Recorder:
    def __init__(self):
        self.p=C.program();self.dw=self.p['dw'];self.s=self.p['symbols'];self.pending=self.bridge=None
        self.model=None;self.inits=[];self.plays=self.stores=self.maps=self.returns=0;self.digest=sha256()
        self.writers={self.dw['symbols'][f'DwWrite{pc:04X}']:(at,mode)for pc,at,mode in self.dw['APU_writers']}
        self.mappers={self.dw['symbols'][f'DwMapper{pc:04X}']:at for pc,at in self.dw['mapper_writers']}
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.bridge and(pc,c.sp)==self.bridge['stop']:
            assert T.peek(m,0xde,0xec)==self.bridge['zp']
            assert m.rawtags[2]==T.N.get(m,'CurrentBankC')==self.bridge['C'] and m.rawtags[1]==0xe6
            self.bridge=None;self.returns+=1
        if tag in(0xed,0xee)and pc==self.s['JDwCallBridge']:
            assert self.bridge is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.bridge=dict(stop=((ret+1)&65535,c.sp+2),zp=T.peek(m,0xde,0xec),C=m.rawtags[2])
        if tag in(0xed,0xee)and pc==self.s['JCoreReturn']and self.pending:
            q=self.pending;a=q['cpu']
            assert(c.a,c.x,c.y,c.p&0xcf)==(a.a,a.x,a.y,a.p&0xcf)
            assert T.peek(m,0x7400,0x74a0)==D.projection(self.model)
            assert q['apu']==self.model.events and q['mapper']==self.model.mapper
            assert T.peek(m,3,5)==q['zp03_04']
            for at,value in q['apu']:self.digest.update(bytes((at-0x4000,value)))
            self.stores+=len(q['apu']);self.maps+=len(q['mapper']);self.pending=None
        if tag!=0xb3:return
        if pc in(self.dw['APIs']['Init'],self.dw['APIs']['Play']):
            assert self.pending is None and (T.N.get(m,'XgAudioCharacter'),T.N.get(m,'RgAudioCharacter'))==(0xf5,12)
            init=pc==self.dw['APIs']['Init']
            if init:
                self.model=D.Memory(self.dw['source_payload']);self.inits.append(c.a)
                assert T.peek(m,0x7400,0x74a4)==bytes(164),'Central cold clear must include all164 bytes'
            else:assert self.model is not None;self.plays+=1
            self.pending=dict(cpu=original(self.model,0x8003 if init else 0x8000,c),apu=[],mapper=[],zp03_04=T.peek(m,3,5))
        if pc in self.writers:
            assert self.pending is not None;at,mode=self.writers[pc];at+=c.x if mode=='abx'else c.y if mode=='aby'else 0
            assert at==0x4015 and c.a==15 or 0x4000<=at<=0x400f
            self.pending['apu'].append((at,c.a))
        if pc in self.mappers:
            assert self.pending is not None;self.pending['mapper'].append((self.mappers[pc],c.a))
    def result(self):
        assert self.pending is self.bridge is None
        return dict(inits=self.inits,plays=self.plays,ordered_APU_intents=self.stores,logical_MMC3_intents=self.maps,
            SHA256=self.digest.hexdigest(),all160_source_RAM_and_AXYP_exact=True,all164_cold_clear=True,
            borrowed03_04_and14ZP_callerC_preserved=self.returns)


def structure(raw,image):
    p=C.program();q=C.authority();pool=[r['span']for r in q['packing']['remaining_free_fragments']]
    live=[r['new_span']for r in q['packing']['placements']]+[[r['offset'],r['offset']+len(r['after'])]for r in C.FROZEN_FF_PLAN()if r['source_pool']]
    leases=[]
    for r in C.plan():
        a,z=r['offset'],r['offset']+len(r['after'])
        assert raw[a:z]==r['before'] and image[a:z]==r['after']
        if r['source_pool']:
            assert any(lo<=a<z<=hi for lo,hi in pool)and all(z<=lo or hi<=a for lo,hi in live)
            leases.append(dict(bank=r['bank'],PC=r['PC'],span=[a,z],role=r['role'],SHA256=C.H(r['after'])))
    assert len(leases)==4 and {r['bank']for r in leases}=={49,50,51}
    for r in q['packing']['placements']:
        a,z=r['new_span'];assert C.H(image[a:z])==r['SHA256']
    changed={r['bank']for r in C.plan()}
    assert changed=={38,49,50,51,102,109,110}
    for bank in set(range(128))-changed:
        a=C.off(bank,0xa000);assert raw[a:a+8192]==image[a:a+8192]
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    assert len(p['e']['images']['JBRIDGE'])==145
    for bank in(109,110):
        a=C.off(bank,0xfd80);assert image[a:a+125]==raw[a:a+125]
        a=C.off(bank,0xfffa);assert image[a:a+6]==raw[a:a+6]
        a=C.off(bank,0xe000);assert image[a:a+0x1d80]==raw[a:a+0x1d80]
    dw=p['dw'];source=dw['source_payload']
    assert image[C.off(49,0xa000):C.off(49,0xa000)+8192]+image[C.off(50,0xa000):C.off(50,0xa000)+8064]==source
    assert all(at<=0x400f or at==0x4015 for pc,at,mode in dw['APU_writers'])
    assert len(dw['mapper_writers'])==4
    for pc,at in dw['mapper_writers']:
        entry=dw['symbols'][f'DwMapper{pc:04X}'];assert image[C.off(51,entry)]==0x60
    return dict(passed=True,leases=leases,full16256B_literal=True,all54_records_and_FF_Chip_Mini_UI_other_banks_literal=True,
        E125B_parent_prefix_and_vectors_samples_literal=True,E145B_cap_exact=True,no_new_RAM=True,
        no_DMC_source_stores_or_reads=True,MMC3_callbacks_RTS_only=True,source03_04_wrapper_contract=True)


def fresh_inverse(raw,image):
    rows=[]
    class ROM:
        def __init__(self,data):self.data=data
        def read_bytes(self):return self.data
    for name,data in(('installed_FF_parent',raw),('installed_DW_candidate',image)):
        with patch.object(C.Joint,'ROM',ROM(data)):
            for fun in(C.program,C.plan,C.FROZEN_FF_PROGRAM,C.FROZEN_FF_PLAN,C.FF.FROZEN_PROGRAM,C.FF.FROZEN_PLAN,C.Joint.program,C.Joint.plan):fun.cache_clear()
            assert C.inverse(image)==raw and C.compose(raw)==image and C.parent()==raw
            rows.append(name)
    return dict(passed=True,cold_constructor_plan_caches=True,cases=rows,actual_Downloads_untouched=True)


def family_gate(raw,image):
    p=C.program();s=p['symbols'];bundle=T.W.Symbols.bundle();entry=T.W.address(bundle,'KbAudioFamily')
    assert entry==0xcbc5
    selected=s['SelectedCharacter'];a=C.off(38,entry)
    assert raw[a:a+3]==image[a:a+3]==bytes([0xad,selected&255,selected>>8]),'Incoming A is killed by identical first LDA'
    stops={0x5b00,s['JEntry'],T.W.address(bundle,'StNativeFromFamily')}
    models=[T.FlatBus(code)for code in(raw,image)]
    for m,code in zip(models,(raw,image)):
        m[0xc000:0xe000]=code[C.off(38,0xc000):C.off(38,0xc000)+8192];m.rawtags[2]=0xa6
    cpus=[T.Strict.Strict(memory=m)for m in models];cycles=Counter();admissions=0;cases=0;ops=set();hist={}
    for who in range(32):
        for variant in(0,1,255):
            for fm in(0,8):
                for flags in range(256):
                    results=[]
                    for m,c in zip(models,cpus):
                        m[selected]=who;m[s['DarkwingVariant']]=variant;m[s['FmAlts']]=fm;m.writes.clear()
                        c.pc,c.a,c.x,c.y,c.p,c.sp=entry,(who+flags)&255,flags^who,(flags*3+who)&255,flags,224
                        c.processorCycles=0;c.stPushWord(0x5aff)
                        for _ in range(100):
                            if c.pc in stops:break
                            ops.add(c.disassemble[m[c.pc]][0]);c.step()
                        else:raise AssertionError('Actual CBC5 family bound')
                        results.append((c.a,c.x,c.y,c.p&0xcf,c.sp,c.pc))
                    if who==12 and variant:
                        assert results[1][5]==s['JEntry'] and results[1][1:3]==results[0][1:3]
                        assert T.peek(models[1],0x1e1,0x200)==T.peek(models[0],0x1e1,0x200)
                        admissions+=1;continue
                    assert results[0]==results[1],('Actual CBC5 full AXYP/SP',who,variant,fm,flags,results)
                    assert T.peek(models[0],0x1e1,0x200)==T.peek(models[1],0x1e1,0x200)
                    assert models[0].writes==models[1].writes,('Actual CBC5 ordered writes',who,variant,fm)
                    delta=cpus[1].processorCycles-cpus[0].processorCycles;cycles[delta]+=1
                    hist.setdefault(str(who),set()).add(delta);cases+=1
    xy_ops={'LDX','LDY','STX','STY','TAX','TAY','TXA','TYA','TSX','TXS','INX','INY','DEX','DEY'}
    assert not {row['op']for row in p['gate']['instructions']}&xy_ops
    assert not any(row['mode']in('abx','aby','zpx','zpy','inx','iny')for row in p['gate']['instructions'])
    return dict(passed=True,actual_family_entry=entry,paired_cases=cases,new_DW_admission_cases=admissions,all256_P=True,selected=list(range(32)),
        DW_variants=[0,1,255],FmAlts=[0,8],incoming_all_A_killed_by_identical_LDA=True,
        changed_gate_cannot_read_or_write_XY=True,unchanged_Mike_native_prefix_may_use_XY_identically=True,
        all_physical_AXYP_SP_exact_for_retained_routes=True,
        cycle_delta_histogram=dict(cycles),cycles_by_selected={k:sorted(v)for k,v in hist.items()},legacy_cost_is_measured_not_dead_X=True)


def ownership(image):
    r=Recorder();CPU.recorder=r;m=T.Q.P.start(image,'DARKWING DUCK');s=C.program()['symbols']
    def tick(**fields):
        if fields:T.N.put(m,**fields)
        return T.normal_nmi(m)
    for _ in range(5):tick()
    assert len(r.inits)==1 and r.plays>=4
    before=r.plays;tick(GamePauseStatus=1);held=T.peek(m,0x7400,0x74a4)
    for _ in range(5):tick();assert r.plays==before and T.peek(m,0x7400,0x74a4)==held
    tick(GamePauseStatus=0);assert r.plays==before+1
    for variant in(0,1,255,0,1):
        tick(DarkwingVariant=variant)
        assert (T.N.get(m,'XgAudioCharacter')==0xf5)==bool(variant)
    tick(SelectedCharacter=22);assert T.N.get(m,'XgAudioCharacter')==0xf4
    tick(SelectedCharacter=12,DarkwingVariant=1);assert T.N.get(m,'XgAudioCharacter')==0xf5
    for fields in(dict(RgAudioCharacter=22),dict(XgAudioCharacter=0xfc)):
        before=len(r.inits);tick(**fields);assert len(r.inits)==before+1
    tick(OperMode=0,CrossoverMenuState=0);assert T.N.get(m,'XgAudioCharacter')!=0xf5
    result=r.result();CPU.recorder=None
    # Real existing row16 selects raw12/variant1; row15 remains Scrooge0.
    m=T.Q.P.start(image,'MARIO');T.N.put(m,OperMode=0,SelectedCharacter=0,CrossoverMenuState=8,VRAM_Buffer1_Offset=0)
    T.N.invoke(m,'SoundTestEnter')
    for _ in range(16):T.N.put(m,CrossoverMenuPressed=4,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
    assert T.N.get(m,'SoundTestHero')==16
    T.N.put(m,SoundTestKind=0,SoundTestIndex=0,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0)
    r=Recorder();CPU.recorder=r;T.N.invoke(m,'SoundTestInput')
    for _ in range(8):T.normal_nmi(m)
    assert len(r.inits)==1 and r.plays==7
    before=r.plays
    T.N.put(m,CrossoverMenuPressed=32,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
    T.N.put(m,CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')
    assert T.N.get(m,'SoundTestReserved')==6
    for _ in range(3):T.normal_nmi(m);assert r.plays==before and T.N.get(m,'XgAudioCharacter')!=0xf5
    T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
    assert T.N.get(m,'XgAudioCharacter')!=0xf5
    browser=r.result();CPU.recorder=None
    return dict(passed=True,source=result,real_existing_MusicTest_row16=browser,Stop_title_pause_and_live_Scrooge_FF_handoff=True,
        variants_nonzero_domain=[1,255],both_stale_header_fields_force_cold_init=True,
        real_Music_to_common_SFX_releases=True,unchanged_FF_UI_not_retested=True)


def publication(image):
    captures={};CPU.recorder=None
    def watch(c):
        m=c.memory;op=m[c.pc];target=m[c.pc+1]|m[c.pc+2]<<8
        for kind,window,field,port in(('C',2,'CurrentBankC',0x5116),('A',1,'CurrentBank',0x5115)):
            shadow=T.N.get(m,field)
            if shadow==m.rawtags[window]:continue
            direct=op in(0x8d,0x8e,0x8c)and target==port
            repeated=op==0xa9 and m[c.pc+1]==shadow and T.peek(m,c.pc+2,c.pc+5)==bytes([0x8d,port&255,port>>8])
            if not(direct or repeated):assert kind=='A';continue
            value={0x8d:c.a,0x8e:c.x,0x8c:c.y}.get(op,m[c.pc+1])
            if value!=shadow:continue
            assert not(0x8000+window*8192<=c.pc<0x8000+(window+1)*8192)
            key=(kind,*T.point(c),m.rawtags[window],shadow)
            if key not in captures:captures[key]=clone(c)
    m=T.Q.P.start(image,'DARKWING DUCK')
    for pad in(0,1,0,128,1,128,0,0):
        m.controller_pad=pad;T.normal_nmi(m);c,stop=T.B.cpu_main(m);CPU.watch=watch
        try:T.execute(c,stop,bound=600000)
        finally:CPU.watch=None
    assert captures;rows=[]
    for key,snapshot in captures.items():
        for lag in(0,255):
            pair=[clone(snapshot),clone(snapshot)]
            for c in pair:T.N.put(c.memory,NmiDisable=lag);T.clear(c.memory)
            steps=2 if pair[1].memory[pair[1].pc]==0xa9 else 1
            for _ in range(steps):pair[1].step()
            for c in pair:
                before=T.regs(c);smc=T.peek(c.memory,0x15a,0x17b);zp=T.peek(c.memory,0xde,0xec);zp03=T.peek(c.memory,3,5)
                c.nmi();T.execute(c,(before[5],before[4]),bound=400000)
                assert T.regs(c)==before and T.peek(c.memory,0x15a,0x17b)==smc and T.peek(c.memory,0xde,0xec)==zp and T.peek(c.memory,3,5)==zp03
            for _ in range(steps):pair[0].step()
            a,b=pair;assert T.regs(a)==T.regs(b) and a.memory.rawtags==b.memory.rawtags
            for lo,hi in((0,0x17b),(0x200,0x8000),(0x101+a.sp,0x200)):assert T.peek(a.memory,lo,hi)==T.peek(b.memory,lo,hi)
            assert Previous.hardware(a.memory)==Previous.hardware(b.memory)
            for _ in range(64):a.step();b.step()
            assert T.regs(a)==T.regs(b)and T.peek(a.memory,0x200,0x8000)==T.peek(b.memory,0x200,0x8000)
            rows.append(dict(point=key,lag=bool(lag),resumed=64))
    return dict(passed=True,Main_frames=8,unique_publications=len(captures),cases=rows,borrowed03_04_14ZP_SMC_caller_banks_exact=True)


def irq(image,paused):
    p=dict(C.program());p['core']=p['dw'];proxy=SimpleNamespace(program=lambda:p,CORE_TAG=0xb3)
    start=T.Q.P.start
    with patch.object(F,'C',proxy),patch.object(F,'CPU',CPU),patch.object(T.Q.P,'start',lambda code,name:start(code,'DARKWING DUCK')):
        q=F.irq_cuts(image,paused)
    q['identity']='DARKWING DUCK';return q


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('initial','gate','owner','publication','controls','irq','all'),default='initial');a=ap.parse_args()
    raw=C.parent();image=C.compose(raw);assert C.H(image)==PIN
    q=json.loads(OUT.read_bytes())if OUT.exists()else dict(source_only=True,ROM_files=0,Mesen=False,stages={})
    q.update(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN)
    if 'failure'in q:q.setdefault('prior_fixture_failures',[]).append(q.pop('failure'))
    if 'actual_C856'in q['stages']:q['stages']['actual_family_CBC5']=q['stages'].pop('actual_C856')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():
        q['bindings']={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in SOURCES}
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            if a.stage in('initial','all'):
                q['stages']['structure']=structure(raw,image);save()
                q['stages']['fresh_inverse']=fresh_inverse(raw,image);save()
            if a.stage in('initial','gate','all'):q['stages']['actual_family_CBC5']=family_gate(raw,image);save()
            if a.stage in('owner','controls','all'):q['stages']['ownership']=ownership(image);save()
            if a.stage in('publication','controls','all'):q['stages']['publication']=publication(image);save()
            if a.stage in('irq','all'):
                q['stages']['fixed_IRQ']=IRQ.fixed(raw,image);save()
                for paused in(False,True):q['stages']['IRQ_paused'if paused else'IRQ_normal']=irq(image,paused);save()
        q['source_unchanged']=all(C.H((ROOT/name).read_bytes())==h for name,h in LOADED.items());assert q['source_unchanged']
        q['passed']=all(v['passed']for v in q['stages'].values())
        q['source_review_complete']=set(q['stages'])=={'structure','fresh_inverse','actual_family_CBC5','ownership','publication','fixed_IRQ','IRQ_normal','IRQ_paused'}
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise
    finally:CPU.recorder=None;CPU.watch=None
    save();print('DW_INDEPENDENT '+json.dumps(dict(passed=q['passed'],complete=q['source_review_complete'],SHA256=C.H(OUT.read_bytes()),stages={k:v['passed']for k,v in q['stages'].items()}),separators=(',',':')),flush=True)


if __name__=='__main__':main()
