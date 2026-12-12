"""Exact source-only Pit legacy routes and finite joint-ingress contract.

The resident-only image stops at A102 BE60: its Pit lifecycle body belongs to
root and is deliberately not qualified here. All full NMIs use the pinned
unmodified ae2ea6ef legacy Pit path. Later cue fields are explicit audio APIs.
"""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_pit_ingress_1212 as C
import check_mario_native_music_1211 as Flat
import check_parodius_retire_1212 as Ownership
from verify_native_relocation import NesMPU

ROOT,H,off,T=C.ROOT,C.H,C.off,Flat.T
OUT=ROOT/'build/pit-ingress-1212/receipt.json'
POINTS={(0xfe,0x915b):'ExpandedAudioUpdate',(0xa6,0xdfe8):'VgResident',
    (0xfe,0x99fe):'LmGate',(0xa6,0xc854):'ActualExpandedTick',
    (0xa6,0xc9c6):'FirstFamilyLoad',(0xa6,0xca74):'FirstFamilyDecision',
    (0xa6,0xcbc5):'LaterFamily',(0xa6,0xcbc8):'SharedFamily',
    (0xfe,0x916c):'ExpandedReturn',(0x85,0xb7b4):'SoundTestAudioTick'}
NAMES=('PIT','GB PIT')


class Bus(list):
    def __init__(self,raw):super().__init__([0]*65536);self.raw=raw;self.A=0xd7;self.io=[]
    def __getitem__(self,at):
        if isinstance(at,int):
            if 0xc000<=at<0xe000:return self.raw[off(38,at)]
            if 0xa000<=at<0xc000:return self.raw[off(self.A&127,at)]
            if 0x8000<=at<0xa000:return self.raw[off(126,at)]
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        if at==0x5115:self.A=value;self.io.append((at,value))
        return list.__setitem__(self,at,value)


def resident(raw):
    image=C.compose(raw);assert C.inverse(image)==raw
    at=off(38,0xdfe8);assert raw[:at]==image[:at]and raw[at+23:]==image[at+23:]
    models=[Bus(code)for code in(raw,image)];hist=Counter();counts=Counter()
    for who in range(256):
        for flags in range(256):
            cpus=[]
            for m in models:
                m.A=0xd7;m.io=[];list.__setitem__(m,0x6002,who);list.__setitem__(m,0x145,0xb2)
                for i in range(0x15a,0x17b):list.__setitem__(m,i,(i*37+flags)&255)
                c=NesMPU(memory=m,pc=0xdfe8);c.a,c.x,c.y,c.p,c.sp=0xa5,37,91,flags,224;c.stPushWord(0x5aff)
                saved=bytes(m[0x15a:0x17b]);live=bytes(m[0x1df:0x200])
                for _ in range(20):
                    if c.pc in(0x99fe,0xbe60):break
                    c.step()
                else:raise AssertionError(('Resident bound',who,flags,c.pc))
                assert m[0x145]==0xb2 and bytes(m[0x15a:0x17b])==saved and bytes(m[0x1df:0x200])==live
                cpus.append(c)
            a,b=cpus
            assert(a.x,a.y,a.sp)==(b.x,b.y,b.sp)
            if who==6:
                assert(a.pc,b.pc,a.a,b.a)==(0x99fe,0xbe60,6,0xe6)
                assert b.p==a.p|1 and models[0].io==[]and models[1].io==[(0x5115,0xe6)]
                assert(models[0].A,models[1].A)==(0xd7,0xe6)
                assert(b.processorCycles,a.processorCycles)==(18,12),(b.processorCycles,a.processorCycles)
                counts['new_raw6']+=1
            else:
                assert(a.pc,a.a,a.p,models[0].A,models[0].io)==(b.pc,b.a,b.p,models[1].A,models[1].io)
                assert b.processorCycles-a.processorCycles==4
                counts['retained_raw18'if who==18 else'other_raw_exact']+=1
            hist[b.processorCycles-a.processorCycles]+=1
    return dict(passed=True,cases=65536,all256_raw_and_all256_P=True,counts=dict(counts),cycle_delta_histogram=dict(hist),
        raw6_native_entry=[102,0xbe60],raw6_cycles=18,raw6_old_cycles_to_99FE=12,
        raw6_entry_A=0xe6,raw6_entry_C=1,retained_full_AXYP_SP_maps_live_stack_SMC33_exact=True,
        logical_A_shadow_0145_still_original=True,only_resident23_replaced=True,
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),resident_only_SHA256=H(image),inverse_exact=True,
        C38_family_C854_C9C6_CA74_CBC5_C0EE_and_all_other_bytes_literal=True,
        full_host_Pit_execution_qualified=False)


class Trace:
    def __init__(self):self.points=Counter();self.family=Counter();self.pending=None;self.samples=[]
    def watch(self,c):
        m=c.memory;here=T.point(c)
        if here in POINTS:self.points[POINTS[here]]+=1
        if self.pending and(c.pc,c.sp)==self.pending:
            self.family[c.a]+=1;self.pending=None
        if here in((0xa6,0xc9c6),(0xa6,0xcbc5)):
            assert self.pending is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8;self.pending=((ret+1)&65535,c.sp+2)
        if here==(0xa6,0xc854):
            self.samples.append([T.N.get(m,n)for n in('SelectedCharacter','PitVariant','AreaMusicQueue','EventMusicQueue','XgAudioCharacter')])
    def row(self):
        assert self.pending is None
        return dict(points=dict(self.points),family_return_A=dict(self.family),expanded_entry_fields=self.samples)


class CPU(Flat.CurrentCPU):
    def step(self):
        if isinstance(self.memory,T.AuditBus):
            r=getattr(self.memory,'pi_trace',None)
            if r:r.watch(self)
        return super().step()


def state(m):
    return {name:T.N.get(m,name)for name in('SelectedCharacter','PitVariant','OperMode','XgAudioCharacter','RgAudioCharacter',
        'XgAudioSelection','XgAudioStatus','XgAudioEvent','AreaMusicQueue','EventMusicQueue','GuestNativeEnable')}|{'E':m.rawtags[3]}


def nmis(m,n=2):
    r=Trace();m.pi_trace=r;cycles=[]
    try:
        for _ in range(n):T.clear(m);cycles.append(T.normal_nmi(m))
    finally:m.pi_trace=None
    result=r.row();result['normal_NMI_cycles']=cycles
    assert result['points'].get('VgResident')==n and result['points'].get('LmGate')==n
    assert result['points'].get('ActualExpandedTick')==n
    assert set(r.family)<={6}and r.family[6]>=n
    return result


def cold_and_cues(raw,name):
    m=T.Q.P.start(raw,name);cold=state(m)
    assert(cold['SelectedCharacter'],cold['PitVariant'],cold['XgAudioCharacter'],cold['E'])==(6,NAMES.index(name),6,0xff)
    baseline=nmis(m,4);rows=[]
    for field in('AreaMusicQueue','EventMusicQueue'):
        for bit in(1,2,4,8,16,32,64,128):
            T.N.put(m,AreaMusicQueue=0,EventMusicQueue=0)
            T.N.put(m,**{field:bit});row=nmis(m)
            assert T.N.get(m,'XgAudioCharacter')==6 and m.rawtags[3]==0xff
            rows.append(dict(field=0 if field=='AreaMusicQueue'else 1,bit=bit,state=state(m),route=row))
    return m,dict(passed=True,name=name,genuine_cold_menu_Start=True,cold=cold,settled_route=baseline,declared_cue_API_rows=rows)


def sound_test(m,variant):
    T.N.invoke(m,'SoundTestEnter');assert T.N.get(m,'CrossoverMenuState')==7
    T.N.put(m,Mirror_PPUMASK=0,SavedJoypad1Bits=0,SavedJoypad2Bits=0)
    T.N.invoke(m,'CrossoverMenuInput');assert T.N.get(m,'CrossoverMenuState')==8
    rows=[]
    for index in range(14):
        T.N.put(m,SoundTestHero=13,SoundTestKind=0,SoundTestIndex=index,SoundTestPlaying=0,
            CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0,PitVariant=variant)
        T.N.invoke(m,'SoundTestInput');assert T.N.get(m,'SoundTestReserved')==6
        r=nmis(m,3)
        assert T.N.get(m,'PitVariant')==variant and T.N.get(m,'SelectedCharacter')==0 and T.N.get(m,'OperMode')==0
        assert T.N.get(m,'XgAudioCharacter')==6
        rows.append(dict(index=index,variant=variant,owner=6,E=m.rawtags[3],route=r))
        T.N.put(m,CrossoverMenuPressed=16,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput');T.normal_nmi(m)
    # A retained foreign common-only effect is deliberately represented byraw6.
    T.N.put(m,SoundTestHero=37,SoundTestKind=1,SoundTestIndex=0,SoundTestPlaying=0,
        CrossoverMenuPressed=128,VRAM_Buffer1_Offset=0,OperMode=0,SelectedCharacter=0,PitVariant=variant)
    T.N.invoke(m,'SoundTestInput');assert T.N.get(m,'SoundTestReserved')==6
    r=nmis(m,3);assert T.N.get(m,'XgAudioCharacter')==6 and T.N.get(m,'XgAudioEvent')==3
    return dict(passed=True,Pit_music_row=13,distinct_GB_music_row=False,PitVariant_untouched_by_row=True,
        variant=variant,music14=rows,foreign_common_SFX_raw6=dict(hero_row=37,kind=1,owner=6,event_state=3,route=r),
        context_restored_each_NMI=True)


def main():
    before=Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,bindings=before,stages={})
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_fixture_failures']=old.get('prior_fixture_failures',[])
        if old.get('failure'):q['prior_fixture_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=old['failure']))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();assert H(raw)==C.PARENT;q['parent_SHA256']=H(raw)
        q['journal']=[dict(bank=r['bank'],PC=r['PC'],before=r['before'].hex(),after=r['after'].hex())for r in C.plan(raw)]
        q['stages']['resident']=resident(raw);save();print('PIT_INGRESS_RESIDENT PASS',flush=True)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            for name in NAMES:
                m,row=cold_and_cues(raw,name);q['stages'][name]=row;save();print('PIT_INGRESS_COLD '+name+' PASS',flush=True)
                q['stages'][name+'_AudioTest']=sound_test(m,NAMES.index(name));save();print('PIT_INGRESS_MENU '+name+' PASS',flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(passed=True,bindings_unchanged_at_end=True)
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('PIT_INGRESS_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
