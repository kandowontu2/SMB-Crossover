"""Bounded source CPU checks of1332; current native queue remains root-owned."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,copy,json,time,traceback
from verify_native_relocation import NesMPU
import study_options_cursor_and_bgm_flags_1225 as C
import compose_lives_music_candidate_1225 as Joined
import audit_card_music_title_route_1225 as Title
import audit_card_music_y_liveness_1225 as Origin
import music_source_pin_1221 as Pin

ROOT=C.ROOT;H=C.H;KEY='Options_cursor_and_BGM_source_qualification_1225'
SOURCE='043e8ddd2708f216220aa3ba16077898bafa443538fa87b009976b4422dd6e26'
CHILD='133228f726d1ffc5ecb945416305a44f1e8f0f33a4b6c4724ae83cbf27bd26cd'
point=Title.point;regs=Origin.regs


class UnitBus(list):
    def __init__(self,raw,bank):
        super().__init__([0]*65536);self[0xa000:0xc000]=raw[16+bank*8192:16+(bank+1)*8192];self.touched=set()
    def __setitem__(self,i,v):
        if isinstance(i,int)and hasattr(self,'touched'):self.touched.add(i)
        return super().__setitem__(i,v)
    def clear(self):
        for i in self.touched:list.__setitem__(self,i,0)
        self.touched.clear()
    def result(self,c):return dict(regs=regs(c),writes={i:list.__getitem__(self,i)for i in sorted(self.touched)})


def until_call(m,pc,values,flags,stops):
    m.clear()
    for a,v in values.items():m[a]=v
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=91,57,103,flags,224;c.stPushWord(0x5aff)
    for _ in range(300):
        if c.pc in stops:return c,m.result(c)
        assert m[c.pc],('UnitBRK',hex(c.pc));c.step()
    raise AssertionError(('Unit call bound',hex(c.pc)))


def guard(raw,image):
    seal_path=ROOT/'docs/qa/lives-music-nightly-qualification-1225.json';seal=json.loads(seal_path.read_bytes())
    assert seal['qualified']and seal['candidate_SHA256']==H(raw)==C.PIN
    before=bytearray(raw)
    for row in seal['record_spans']:
        at=row['offset'];old,new=bytes.fromhex(row['before_hex']),bytes.fromhex(row['after_hex'])
        assert before[at:at+len(new)]==new;before[at:at+len(old)]=old
    before=bytes(before);assert H(before)==Joined.PIN
    normalized=Pin.normalize(before)
    # Bind exact current local inverse and model labels without changing the
    # operational Pin or replaying a whole joint-host composer.
    with patch.object(Pin,'read',return_value=(normalized,H(raw))):
        assert Joined.inverse(raw)==before
        obj=Joined.F.program()['obj']
    z=obj['symbols'];load=z['LoadIfNeeded'];assert z['Browser']==0xa2ec
    # Joined.inverse independently checks its exact complete authored child,
    # including the linked fixed-hook pieces (not a fictitious HOOK segment).
    a,b=UnitBus(raw,14),UnitBus(image,14);digest=sha256();changed=0;cases=0;kind_rows=Counter();carry_deltas=Counter()
    for hero in range(75):
        for kind in(0,1):
            for pad in range(256):
                for flags in(0x30,0xff):
                    values={0x7308:pad,0x73ca:kind,0x73c9:hero}
                    old,left=until_call(a,z['Browser'],values,flags,{load,0x15a})
                    new,right=until_call(b,z['Browser'],values,flags,{load,0x15a})
                    old_load,new_load=old.pc==load,new.pc==load
                    assert new_load==(old_load and pad==0x80),(hero,kind,pad,old_load,new_load)
                    if pad==0x80:assert left==right,(hero,kind,pad,'Unchanged pureA Browser ABI',left,right)
                    elif not old_load:
                        assert left['writes']==right['writes']
                        assert all(left['regs'][i]==right['regs'][i]for i in(0,1,2,4,5))
                        assert old.p^new.p in(0,1)
                        if old.p!=new.p:carry_deltas[pad,old.p&1,new.p&1]+=1
                    else:
                        changed+=1;assert new.pc==0x15a and(new.a,new.x,new.y,new.sp)==(0xe3,57,103,222)
                        assert b[0x16a]==91 and b[0x16c]+256*b[0x16d]==0xa13e
                        assert new.p&0x7d==((flags&0x7c)|1)
                    if new_load:kind_rows[hero,kind,new.a]+=1
                    digest.update(bytes((hero,kind,pad,flags,old_load,new_load,old.a,new.a,new.p)));cases+=1
    assert cases==76800
    return dict(passed=True,cases=cases,all256_input_bytes=True,all75_rows_and_both_kinds=True,
        changed_mixed_input_preloads=changed,case_SHA256=digest.hexdigest(),unchanged_pureA_exact=True,
        mixed_handoff_C_deltas=[dict(input=p,old_C=a,new_C=b,cases=n)for(p,a,b),n in sorted(carry_deltas.items())],
        mixed_handoff_C_semantics_pending=True,
        actual_child_LoadIfNeeded_PC=load,source_binding=dict(installed=H(raw),local_inverse=H(before),normalized=H(normalized),seal_SHA256=H(seal_path.read_bytes())),
        kind_and_row_routes=[dict(hero=h,kind=k,selector=s,cases=n)for(h,k,s),n in sorted(kind_rows.items())],
        scope='Real current Browser instructions execute only to original Load entry or native FarCall entry. No score decoder, state cache, SFX driver or native NMI executes. No Kind/residency rule changed.')


def nav_units(raw,image):
    a,b=UnitBus(raw,66),UnitBus(image,66);cases=nav=full=0;digest=sha256()
    for focus in range(4):
        for outlines in(0,1):
            for behavior in(0,1):
                for pad in range(256):
                    for flags in(0x20,0x21,0x64,0xff):
                        values={0x7308:pad,0x7eb9:focus,0x7eb8:outlines,0x7fe1:behavior}
                        old,left=until_call(a,0xa6ea,values,flags,{0x15a,0x5b00})
                        new,right=until_call(b,0xa6ea,values,flags,{0x15a,0x5b00})
                        navigation=not(pad&64)and bool(pad&12)
                        assert left['regs']==right['regs'],('Exact FarCall/public flags',focus,pad,flags,left['regs'],right['regs'])
                        if navigation:
                            assert old.pc==new.pc==0x15a and a[0x16c]==0 and b[0x16c]==0x28
                            assert a[0x16d]==b[0x16d]==0xbc and a[0x16a]==b[0x16a]==a[0x104]==b[0x104]==1
                            assert b[0x7eb9]==((focus-1 if pad==8 else focus+1)&3)
                            lw=dict(left['writes']);rw=dict(right['writes']);lw.pop(0x16c);rw.pop(0x16c)
                            assert lw==rw;nav+=1
                        else:
                            assert left==right;full+=1
                        digest.update(bytes((focus,outlines,behavior,pad,flags,new.p,b[0x7eb9])));cases+=1
    assert cases==16384
    return dict(passed=True,cases=cases,navigation=nav,unchanged_other_input_cases=full,case_SHA256=digest.hexdigest(),
        focus_domain=[0,1,2,3],all256_input_bytes=True,outline_and_behavior_variants=4,physical_flag_samples=[0x20,0x21,0x64,0xff],
        exact_AXYP_SP_PC_at_real_FarCall=True,coin_SafecallA_mapper_and_preferences_exact=True,
        only_navigation_target_changes='BC00->BC28; original DownCMP4/UpSBC preservesC, and finalLDA94 preserves identicalNZ/V/D/I.',
        scope='Current66:OptionsInput through actualFRC entry/RTS; normal initializedfocus only. Callback/completeMain/PPU checks follow separately.')


def native(m):
    return {a:m[a]for lo,hi in((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))for a in range(lo,hi)}


class Runner:
    def __init__(self,c,label):
        self.c,self.m,self.label=c,c.memory,label;self.m.actor=self;self.active=False;self.phase='setup';self.proof=None
        self.origins=[];self.pending={};self.retirements=[];self.nmi_data=[];self.mask=[];self.IO=[];self.smc_calls=[];self.navigation=False
    def read(self,a,v):
        if self.active and isinstance(a,int)and a in self.pending:
            raise AssertionError(('Actual scratch read before overwrite',self.label,self.phase,point(self.c),hex(a),self.pending[a]))
    def write(self,a,v):
        if not self.active or not isinstance(a,int):return
        if a in self.pending:
            self.retirements.append(dict(address=a,point=point(self.c),phase=self.phase,previous=self.pending.pop(a)))
        if 0x2000<=a<0x6000:self.IO.append((a,v&255))
        if a==0x2007:self.nmi_data.append((self.m.ppu_addr&0x3fff,v&255))
        if a==0x2001:self.mask.append(dict(point=point(self.c),cycles=self.c.processorCycles,value=v))
    def step(self):
        if self.navigation and point(self.c)==(66,0xa75d)and self.proof is None:
            self.proof=Origin.Provenance();self.proof.active=True;self.proof.x=True
            self.proof.event(self.c,'origin',label='Options cursor-end X at actual MenuIdle continuation')
        if point(self.c)==(-1,0x15a):
            self.smc_calls.append(dict(phase=self.phase,target=self.m[0x16c]+256*self.m[0x16d],argument=self.m[0x16a],tag=self.c.a,P=self.c.p))
        self.active=True
        try:
            if self.proof and self.proof.active:
                self.proof.phase=self.phase;self.proof.step(self.c)
                assert not self.proof.consumer,('X semantic consumer',self.label,self.proof.consumer)
                if self.proof.dead:
                    self.origins.append(dict(events=self.proof.events,complete_overwrite=self.proof.dead));self.proof.active=False
            else:self.c.step()
        finally:self.active=False
    def until(self,predicate,bound=2000000):
        for _ in range(bound):
            if predicate():return
            self.step()
        raise AssertionError(('Actual continuation bound',self.label,self.phase,point(self.c),self.c.sp))
    def idle(self):self.until(lambda:point(self.c)==(126,0x82b2)and self.c.sp==253 and self.m[0x139]==0)
    def nmi(self,pad):
        self.phase='NMI';self.m.controller_pad=pad;self.nmi_data=[];self.mask=[];self.IO=[]
        assert self.m[0x139]==0 and self.m.ppuctrl&128
        Title.wait_vblank(self.c,self.step);entry=regs(self.c);begin=self.c.processorCycles
        if self.proof and self.proof.active:self.proof.interrupt(self.c,'NMI')
        else:self.c.nmi()
        self.until(lambda:(self.c.pc,self.c.sp)==(entry[5],entry[4]))
        assert regs(self.c)==entry
        return dict(cycles=self.c.processorCycles-begin,mask=[dict(x,after_entry=x['cycles']-begin)for x in self.mask],
            data=list(self.nmi_data),IO=list(self.IO))
    def main(self,navigation=False):
        self.phase='Main';self.navigation=navigation
        if not(self.proof and self.proof.active):self.proof=None
        self.smc_calls=[];self.IO=[]
        self.until(lambda:(self.c.pc,self.c.sp)==(0x82be,252))
        return dict(regs=regs(self.c),calls=list(self.smc_calls),IO=list(self.IO))
    def note_differences(self,other,where):
        a,b=native(self.m),native(other.m);diff=[i for i in a if a[i]!=b[i]]
        for i in diff:
            if 0x4af<=i<0x504:
                if self.m[0x4ae]or self.m[0x4af]:continue
            self.pending.setdefault(i,where)
        return diff


def fork(c,raw,label):
    m=copy.deepcopy(c.memory);m.actor=None;m.bundle=dict(m.bundle,raw=raw)
    for slot,tag in enumerate(tuple(m.rawtags)):
        if tag&128:m.raw_page(slot,tag)
    new=Title.CPU(memory=m,pc=c.pc)
    for k in('a','x','y','p','sp','processorCycles'):setattr(new,k,getattr(c,k))
    return Runner(new,label)


def queue(m):
    n=m[0x4ae];assert n<=84 and m[0x4af+n]==0
    data=bytes(m[0x4af+i]for i in range(n+1));out=[];i=0
    while data[i]:
        count=data[i+2];assert not count&0xc0 and count
        out.append((data[i]*256+data[i+1],data[i+3:i+3+count]));i+=3+count
    assert i==n;return data,out


def same_public(a,b):
    assert bytes(a.m.vram)==bytes(b.m.vram),'Complete PPU nametable/palette data'
    fields=('ppu_addr','toggle','buffer','ppuctrl','upper','lastset','low_bank')
    assert all(getattr(a.m,k)==getattr(b.m,k)for k in fields),(fields,[(k,getattr(a.m,k),getattr(b.m,k))for k in fields if getattr(a.m,k)!=getattr(b.m,k)])
    assert tuple(a.m.rawtags)==tuple(b.m.rawtags)and tuple(a.m.chr_latches)==tuple(b.m.chr_latches)
    assert tuple(map(bytes,a.m.ram[1:]))==tuple(map(bytes,b.m.ram[1:]))


def actual(raw,image):
    c,seed=Title.seed(raw);s=Runner(c,'seed');s.idle()
    def frame(r,pad):
        n=r.nmi(pad);v=r.main();r.idle();return n,v
    for _ in range(100):
        if(s.m[0x771],s.m[0x773],s.m[0x7307],s.m[0x775])==(0,3,0,0):break
        frame(s,0)
    else:raise AssertionError('Natural title ready')
    for pad in(4,0,16,0):frame(s,pad)
    for _ in range(32):
        if s.m[0x7307]==4 and s.m[0x775]==0 and s.m[0x4ae]==0:break
        frame(s,0)
    assert s.m[0x7307]==4 and s.m[0x7eb9]==0
    a,b=fork(s.c,raw,'EB8C'),fork(s.c,image,'1332');rows=[]
    actions=[4]*8+[8]*8+[128,128,4,128,128,8,1,2,32,16,128]
    for index,pad in enumerate(actions):
        assert a.m[0x7307]==b.m[0x7307]==4
        same_public(a,b);before_native=native(a.m);before_ppu=bytes(a.m.vram)
        focus=a.m[0x7eb9];navigation=bool(pad&12)
        results=[]
        for r in(a,b):
            r.phase='Idle';r.idle();r.nmi(pad);v=r.main(navigation)
            data,commands=queue(r.m);results.append(dict(public=v,packet=data,commands=commands))
        left,right=results
        lr,rr=left['public']['regs'],right['public']['regs']
        assert all(lr[i]==rr[i]for i in(0,2,3,4,5)),('Main ABI except trackedX',lr,rr)
        if lr[1]!=rr[1]:assert all(r.proof and r.proof.active and r.proof.x for r in(a,b))
        if navigation:
            assert len(left['packet'])==71 and len(right['packet'])==21
            assert left['commands'][2:]==right['commands']and len(right['commands'])==5
            assert [addr for addr,data in left['commands'][:2]]==[0x2165,0x2205]
            for addr,data in left['commands'][:2]:assert before_ppu[addr:addr+len(data)]==data,'Skipped text already exactly published'
        else:assert left['packet']==right['packet']and len(right['packet'])==71
        assert [(x['argument'],x['tag'],x['P'])for x in left['public']['calls']]==[(x['argument'],x['tag'],x['P'])for x in right['public']['calls']]
        diffs=a.note_differences(b,f'Main{index}');b.note_differences(a,f'Main{index}')
        # Live packet differences are intentional; all other native deltas
        # are followed through actual native reads/writes, never masked.
        nmis=[]
        for r in(a,b):r.phase='Idle';r.idle();nmis.append(r.nmi(0))
        if navigation:
            removed=[(addr+i,v)for addr,data in left['commands'][:2]for i,v in enumerate(data)]
            assert nmis[0]['data'][:44]==removed and nmis[0]['data'][44:]==nmis[1]['data']
        else:assert nmis[0]['data']==nmis[1]['data']
        same_public(a,b);a.note_differences(b,f'NMI{index}');b.note_differences(a,f'NMI{index}')
        for r in(a,b):r.main();r.phase='Idle';r.idle()
        same_public(a,b)
        rows.append(dict(index=index,pad=pad,focus_before=focus,focus_after=a.m[0x7eb9],navigation=navigation,
            queue_bytes=[len(left['packet'])-1,len(right['packet'])-1],Main_return=[lr,rr],native_differences_at_Main=diffs,
            source_NMI_cycles=[x['cycles']for x in nmis],render_enable_after_source_entry=[[x['after_entry']for x in n['mask']if x['value']&24]for n in nmis],
            complete_VRAM_palette_CHR_OAM_Wram_maps_exact=True,source_packets_SHA256=[H(left['packet']),H(right['packet'])]))
        print('OPTIONS_ACTUAL_MAIN',index,pad,focus,a.m[0x7eb9],rows[-1]['queue_bytes'],rows[-1]['source_NMI_cycles'],flush=True)
    # Final full-value action overwrites the whole70B storage, then the next
    # empty NMI and realMain retire any remaining native scratch differences.
    for _ in range(2):
        for r in(a,b):frame(r,0)
    same_public(a,b);assert native(a.m)==native(b.m),('Final native convergence',[i for i in native(a.m)if a.m[i]!=b.m[i]])
    assert all(not r.pending and not(r.proof and r.proof.active)for r in(a,b))
    return dict(passed=True,actual_reset=seed,operations=len(rows),rows=rows,
        real_serial_Options_entry=True,same_CPU_and_stack_through_original_Main=True,native_state_repairs=0,
        complete_final_native_state_converges=True,full_palette_attributes_VRAM_CHR_OAM_all8WRAM_and_maps_exact=True,
        X_retirements={r.label:r.origins for r in(a,b)},native_first_overwrites={r.label:r.retirements for r in(a,b)},
        strict_native_read_before_overwrite_consumers=0,
        scope='Normal initializedMode0/Options4; actual reset, real serialDown/Start then27 focus/toggle actions and releases. Existing sourceClockBus models status polling; NMI invoked at genuine waitingIdle. CPUcycles exclude514DMA/raster/DMC; root native gates remain mandatory.')


def run(output,stage):
    start=time.monotonic();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(raw)==C.PIN and H(Path(C.__file__).read_bytes())==SOURCE
    image=C.compose(raw);assert H(image)==CHILD and C.inverse(image)==raw
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.get(KEY,dict(passed=False,stages={},failed_attempts=[]))
    if q.get('source_SHA256')not in(None,H(Path(__file__).read_bytes())):
        assert not q['passed'];q['failed_attempts'].append({k:q[k]for k in('source_SHA256','failure','traceback')if k in q});q['stages']={}
    q.update(source_only=True,Mesen=False,ROM_files=0,installed=False,native_qualified=False,parent_SHA256=C.PIN,candidate_SHA256=CHILD,
        source_SHA256=H(Path(__file__).read_bytes()),component_SHA256=SOURCE,
        dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Joined,Title,Origin)})
    def save():
        with patch.object(C.B.Store,'KEY',KEY):C.B.Store.save(path,q)
    try:
        if stage in('units','all'):
            q['stages']['guard']=guard(raw,image);save();print('PURE_A_256_COMPLETE',q['stages']['guard']['cases'],flush=True)
            q['stages']['navigation']=nav_units(raw,image);save();print('OPTIONS_NAV_UNITS_COMPLETE',q['stages']['navigation']['cases'],flush=True)
        if stage in('actual','all'):q['stages']['actual']=actual(raw,image);save()
        q['passed']=set(q['stages'])=={'guard','navigation','actual'}and all(x['passed']for x in q['stages'].values())
        q['seconds']=round(time.monotonic()-start,3);q.pop('failure',None);q.pop('traceback',None);save()
    except BaseException as e:
        q['failure']=repr(e);q['traceback']=traceback.format_exc()[-6000:];q['passed']=False;save();raise
    assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
    print('OPTIONS_SOURCE_COMPLETE',stage,q['passed'],q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',choices=('units','actual','all'),default='all')
    x=a.parse_args();run(x.output,x.stage)
