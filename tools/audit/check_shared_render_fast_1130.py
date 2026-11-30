"""In-memory qualification of the funded, carry-clipped shared renderer."""
import json
import random
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import compose_shared_render_fast_1130 as C
import check_shinobi_shared_epoch_1130 as E

R,N,W,B=E.R,E.N,E.W,E.B
SEEDS={}


def generic(parent,image):
    counts=Counter();savings=Counter()
    def pair(group,**kw):
        a,b=[C.Positive.Base.fixture(q,**kw) for q in (parent,image)]
        for field in ('regs','OAM','scratch','cursor','writes'):
            assert a[field]==b[field],(group,kw,field,a[field],b[field])
        counts[group]+=1;savings[group,a['cycles']-b['cycles']]+=1
    for high in (False,True):
        for origin in range(256):
            for delta in range(256):
                pair('all_X_carries' if not high else 'all_Y_carries',
                     x=origin if not high else 120,y=origin if high else 180,
                     dx=delta if not high else 0,dy=delta if high else 0,
                     flags=(origin+delta)&255,active=(delta&1),rotation=(origin*7)&255)
        print('RENDER_CHECK',json.dumps(dict(stage='Y' if high else 'X',counts=dict(counts))),flush=True)
    for local in range(256):
        for flags in range(256):
            pair('all_local_attributes_P',local_attr=local,flags=flags,active=flags&1,rotation=flags)
    for header in (0,1,2,3,4,8,12,124,128,132,248,252,255):
        for cursor in range(256):
            for active in (0,1):
                pair('header_capacity_and_rotation',header=header,cursor=cursor,active=active,
                     rotation=(cursor*13)&255,count=max(1,header//4),flags=cursor)
    rng=random.Random(1130)
    for i in range(4096):
        pair('arbitrary_high_Atr_and_cells',x=rng.randrange(256),xh=rng.randrange(256),
             y=rng.randrange(256),yh=rng.randrange(256),dx=rng.randrange(256),dy=rng.randrange(256),
             attr=rng.randrange(256),local_attr=rng.randrange(256),flags=rng.randrange(256),
             count=rng.choice((1,2,3,12,31,63)),active=rng.randrange(2),rotation=rng.randrange(256))
    for count in (2,3,4,7,12,24,31,63):
        for i in range(64):
            record=bytes((count*4,))+bytes(rng.randrange(256) for _ in range(count*4))
            class Packet(C.Positive.Base.Memory):
                def __setitem__(self,key,value):
                    if isinstance(key,slice) and key.start==0x8000:value=record+value[len(record):]
                    return super().__setitem__(key,value)
            with patch.object(C.Positive.Base,'Memory',Packet):
                pair('mixed_records_firstclip_handoff',count=count,x=rng.randrange(256),y=rng.randrange(256),
                     flags=rng.randrange(256),active=i&1,rotation=rng.randrange(256))
    return dict(passed=True,cases=dict(counts),total=sum(counts.values()),
        exact_AXYP_SP_scratch_cursor_and_all_ordered_writes=True,
        saved_cycles={name:dict(sorted((d,n)for(g,d),n in savings.items()if g==name))for name in counts})


def prefix_gate(parent,image):
    memory=[0]*65536;memory[0xA000:0xC000]=image[C.off(4,0xA000):C.off(4,0xA000)+8192]
    old=list(memory);old[0xA000:0xC000]=parent[C.off(4,0xA000):C.off(4,0xA000)+8192]
    cpus=[MPU(memory=m)for m in(old,memory)];cases=0
    for owner in range(256):
        for flags in range(256):
            expected=0xA09E if owner==41 else 0xA3F1
            x=(0x67,0x68,0x69,0xFC)[flags&3];y=(owner+flags)%24
            for c,pc in zip(cpus,(expected,C.GATE)):
                m=c.memory;m[0x6002]=owner;m[0x53E+y]=(owner^flags)&255;m[0x587+y]=flags
                c.pc,c.a,c.x,c.y,c.p,c.sp=pc,(flags*17+3)&255,x,y,flags,224
                for _ in range(24):
                    # The original first consumers kill A/C/N/Z. Gate CMP
                    # preserves V/D/I and never changes X/Y/SP or memory.
                    if c.pc in (0xA3F5,0xA0AD):break
                    c.step()
                else:raise AssertionError(('gate bound',owner,flags,hex(c.pc)))
            a,b=cpus
            assert (a.pc,a.a,a.x,a.y,a.p,a.sp)==(b.pc,b.a,b.x,b.y,b.p,b.sp),(owner,flags,'prefix')
            cases+=1
    return dict(passed=True,owners=256,statuses=256,cases=cases,actual_first_consumer_AXYP_SP_exact=True,
                Mini41_only_native_prefix=True,no_new_ordinary_owner_admission=True)


def loop_domain(parent,image):
    def run(raw,mini,phase,frame,mode,p):
        mem=[0]*65536;mem[0xA000:0xC000]=raw[C.off(4,0xA000):C.off(4,0xA000)+8192]
        mem[0x6002]=41 if mini else 9;mem[0x6E0]=phase;mem[14]=frame
        for i in range(1,24):mem[0x6E1+i]=0 if mode==0 else 0xFC if mode==1 else i if mode==2 else 0x67 if i%3==0 else 0
        c=MPU(memory=mem,pc=0xA038 if mini and raw is parent else 0xA155)
        c.a,c.x,c.y,c.p,c.sp=83,7,91,p,224;events=[]
        for _ in range(3000):
            if c.pc==0xA1BD:
                return (c.a,c.x,c.y,c.p,c.sp,mem[0x6E0],mem[11],tuple(events))
            if c.pc in (0xA09E,0xA3F1):
                expected=0xA09E if mini else 0xA3F1;assert c.pc==expected
                events.append((c.pc,c.x,c.y,c.p&0x4C))
                c.a,c.x,c.y,c.p=(phase+7)&255,71,109,(p^0x5B)&255
                c.pc=(c.stPopWord()+1)&65535
            elif c.pc==0xA261:
                events.append(('world',));c.a,c.x,c.y,c.p=85,103,201,p^0x31;c.pc=(c.stPopWord()+1)&65535
            else:c.step()
        raise AssertionError(('loop bound',hex(c.pc)))
    cases=0
    for mini in (False,True):
        for phase in range(256):
            for frame in (0,1):
                for mode in range(4):
                    for p in (0,1,4,8,0x40,0x61,0x80,255):
                        a,b=[run(raw,mini,phase,frame,mode,p)for raw in(parent,image)]
                        assert a==b,(mini,phase,frame,mode,p,a,b);cases+=1
    return dict(passed=True,cases=cases,all256_phases=True,both_orders=True,all_slots_and_firebars=True,
                final_AXYP_SP_phase_loopcount_and_actor_order_exact=True,
                first_consumer_gate_proof='prefix_gate separately proves input A/C/N/Z dead before use')


COHORTS={'BASS':(9,0),'SAMUS ARAN':(2,0),'ROGUE DAWN':(2,1),'MEGA MAN':(1,0),
    'PROTO MAN':(1,1),'MINI MARIO':(0,8),'FF FIGHTER':(21,0),'HULK HOGAN':(28,0),
    'SHINOBI':(10,1),'PRINCE PERSIA':(29,1),'DONKEY KONG':(27,0),'RASH':(23,0)}


def main_profiles(parent,image,bundle):
    original=B.main_step;rows=[]
    def startup(m,pad,trace=None):return original(m,pad,trace or E.Cold())
    with patch.object(B,'main_step',startup),patch.dict(R.ROSTER,COHORTS):
        for name in COHORTS:
            models=[R.start(raw,bundle,name)for raw in(parent,image)]
            E.equal(*models,(name,'cold'))
            cycles=[0,0]
            for pad in (0,0,1,1,129,1,64,0):
                for j,m in enumerate(models):E.Shared.clear(m);cycles[j]+=original(m,pad,E.Cold())[0]
                E.equal(*models,(name,pad,'Main'))
            row=dict(name=name,updates=8,cycles=cycles,saved=cycles[0]-cycles[1]);rows.append(row)
            SEEDS[name]=N.fork(models[0])
            print('RENDER_MAIN',json.dumps(row),flush=True)
    return dict(passed=True,rows=rows,whole_native_SMC_WRAM_CHR_mapping_ordered_PPU_exact=True)


def ownership(parent,image):
    import prince_cold_header_compact_1130 as Header
    low,high=0xA038,0xA09E
    q=parent[C.off(4,0xA000):C.off(4,0xA000)+8192]
    near=[];relative=[];fars=[];publics=[];rda=[];chunk_fars=[]
    for i in range(8190):
        pc=0xA000+i;target=q[i+1]|q[i+2]<<8
        if q[i]in(0x20,0x4C) and low<=target<high and not low<=pc<high:near.append((pc,target))
        if q[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            target=pc+2+int.from_bytes(q[i+1:i+2],'little',signed=True)
            if low<=target<high and not low<=pc<high:relative.append((pc,target))
    assert near==relative==[]
    public=parent[C.off(79,0xA000):C.off(79,0xA000)+8192]
    for row in range(144):
        ix=public[0x1975+row];tag=public[0x1A33+ix];pc=public[0x18E5+row]|public[0x1A05+ix]<<8
        if tag==132 and low<=pc<high:publics.append((row,pc))
    assert not publics
    chunks=Header.extract(parent)[0]
    for bank,data in enumerate([parent[16+i*8192:16+(i+1)*8192]for i in range(128)]+list(chunks)):
        for i in range(len(data)-17):
            if data[i]==data[i+5]==data[i+10]==0xA9 and data[i+2:i+5]==bytes.fromhex('8d6c01') and data[i+7:i+10]==bytes.fromhex('8d6d01') and data[i+11]==132:
                target=data[i+1]|data[i+6]<<8
                if low<=target<high:
                    row=(bank,0xA000+i,target,data[i+12:i+18].hex())
                    (fars if bank<128 else chunk_fars).append(row)
    assert fars==[(20,0xBDE4,0xA038,'4c5a01ea20ce')] and not chunk_fars,(fars,chunk_fars)
    for count,bo,ho in ((192,0x7DBB7,0x7DC77),(32,0x7DE4F,0x7DE6F)):
        for i in range(count):
            if parent[bo+i]&127==4:rda.append((i,parent[ho+i]))
    assert not rda
    # The only fall-through predecessor is an unconditional bypass. The
    # existing clear consists solely of absolute STA instructions and RTS.
    assert q[0x30:0x38]==bytes.fromhex('a9f8202ca34cf2a0')
    clear=b''.join(bytes((0x8D,4*i,2))for i in range(64))+b'\x60'
    assert q[0x32C:0x3ED]==clear
    assert parent[C.off(20,0xBDE1):C.off(20,0xBDF4)]==bytes.fromhex('20c280a9388d6c01a9a08d6d01a9844c5a01ea')
    assert image[C.off(20,0xBDE1):C.off(20,0xBDF4)]==bytes.fromhex('20c280a9558d6c01a9a18d6d01a9844c5a01ea')
    allowed={i for at,old,new in C.edits()for i in range(at,at+len(old))}
    assert C.inverse(image)==parent
    assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(parent,image)))
    return dict(passed=True,native4_near=near,relative=relative,all144_public=publics,
        sole_literal_far=fars,retarget='14:BDE4 A038 toA155; actual Miniowner41',
        source_ancestry='measure_mini_only_goomba_1108_v4.SOURCE and measure_mini_typed_goomba_1109_v3',
        source_ancestry_SHA256={p:C.H(Path(p).read_bytes())for p in (
            'tools/audit/measure_mini_only_goomba_1108_v4.py','tools/audit/measure_mini_typed_goomba_1109_v3.py')},
        decoded_chunks_SHA256=[C.H(c)for c in chunks],decoded_literal_far=chunk_fars,
        all224_RDA_pages_exclude_bank4=True,unrolled_clear_exact=True,
        all_unowned_native_CHR_assets_cookies_exact=True,
        boundary='Admitted current source/native dispatch graph; not arbitrary corrupted indirect pointers')


def finish(c,stop,cuts=None,visits=None):
    m=c.memory
    for _ in range(800000):
        if(c.pc,c.sp)==stop:return
        tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
        if cuts is not None and tag==132 and (C.START<=c.pc<0xA09E or 0xA155<=c.pc<0xA1BD or c.pc==0xBF28):
            key=c.pc,c.p&4
            if key not in cuts or c.sp<cuts[key][0].sp:cuts[key]=(E.Shared.clone(c),stop)
        if visits is not None and tag==132 and c.pc in(0xA09E,0xA3F1):visits.append((c.pc,c.x,c.y))
        assert m[c.pc],('draw BRK',hex(c.pc),tag);c.step()
    raise AssertionError(('draw bound',hex(c.pc)))


def occupied(parent,image,bundle,cuts):
    rows=[];counts=Counter()
    for name in COHORTS:
        seed=SEEDS[name];costs=Counter()
        for scene in ('zero','one','full','invalid','flash_flip','mixed','helper','firebar'):
            for frame in (40,41):
                for cursor in (0,252):
                    outcomes=[];events=[]
                    for new,raw in ((False,parent),(True,image)):
                        c=N.NesMPU(memory=N.fork(seed),pc=0xA155);c=E.Shared.clone(c,raw);m=c.memory
                        m.raw_page(1,132);N.put(m,CurrentBank=132,CurrentOAMOffset=cursor,SpriteShuffleOffset=7,
                            FrameCounter=frame,GuestOamRotationActive=1,RgOamRotation=248)
                        meta=W.address(bundle,'ObjectMetasprite');m[meta:meta+24]=bytes(24)
                        n=0 if scene in('zero','helper','firebar') else 1 if scene=='one' else 23
                        for i in range(1,n+1):
                            m[meta+i]=0xFC if scene=='invalid' else 0x37 if scene=='mixed' and i%2 else 0x67+(i&1)
                            for field,val in (('PlayerFacingDir',1+(i&1)),('SprObject_X_Position',(245+i*3)&255),
                                ('SprObject_PageLoc',0),('SprObject_Y_Position',184 if i&1 else 247),
                                ('SprObject_Y_HighPos',1),('SprObject_SprAttrib',8 if scene=='flash_flip' else 0),
                                ('ObjectVerticalFlip',128 if scene=='flash_flip' and i%3==0 else 0)):
                                m[W.address(bundle,field)+i]=val
                        if scene in('helper','firebar'):
                            N.put(m,AreaPointer=0x62,WorldNumber=1,ObjectOffset=0)
                            for field,val in (('Enemy_ID',0x1B if scene=='firebar' else 0x2B),('Enemy_Flag',1),
                                ('Enemy_State',0),('Enemy_X_Position',110),('Enemy_PageLoc',0),
                                ('Enemy_Y_Position',112),('Enemy_Y_HighPos',1)):
                                m[W.address(bundle,field)]=val
                            N.invoke(m,'InitEnemyObject',x=0)
                            if scene=='firebar':N.invoke(m,'ProcFirebar',x=0)
                            m.raw_page(1,132);N.put(m,CurrentBank=132)
                        mini=m[0x6002]==41
                        c.pc=0xA038 if mini and not new else 0xA155
                        c.a,c.x,c.y,c.p,c.sp=83,7,91,0x20,224;c.stPushWord(0x5AFF);E.Shared.clear(m)
                        event=[];finish(c,(0x5B00,224),cuts if new and name in('BASS','MINI MARIO')and cursor==0 else None,event)
                        outcomes.append(c);events.append(event)
                    a,b=outcomes
                    assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(name,scene,frame,cursor,'regs')
                    E.equal(a.memory,b.memory,(name,scene,frame,cursor,'occupied'))
                    for lo,hi in((0x200,0x304),(0x5115,0x5117)):
                        assert[(at,v)for at,v in a.memory.writes if lo<=at<hi]==[(at,v)for at,v in b.memory.writes if lo<=at<hi],(name,scene,'ordered stores')
                    assert events[0]==events[1],(name,scene,events)
                    costs[a.processorCycles-b.processorCycles]+=1;counts[scene]+=1
        row=dict(name=name,cases=sum(costs.values()),saved_cycle_histogram=dict(costs));rows.append(row)
        print('RENDER_OCCUPIED',json.dumps(row),flush=True)
    # A real retained Bass pose exercises the fast loop's live flags,
    # firstclip handoff and return inside actual busy-NMI/IRQ peripheral state.
    for x,y in ((120,176),(250,176),(0,176),(120,250)):
        c=N.NesMPU(memory=N.fork(SEEDS['BASS']),pc=0xA5BA);c=E.Shared.clone(c,image);m=c.memory
        m.raw_page(1,132);N.put(m,CurrentBank=132,CurrentOAMOffset=0,GuestOamRotationActive=1,RgOamRotation=248)
        ptr=m[W.address(bundle,'HpNativeDrawLo')]|m[W.address(bundle,'HpNativeDrawHi')]<<8
        assert 0xC000<=ptr<0xD000 and m[ptr]>=8
        m[3:11]=bytes((ptr&255,ptr>>8,91,0,x,0,y,1))
        c.a,c.x,c.y,c.p,c.sp=83,71,109,0x20,224;c.stPushWord(0x5AFF)
        finish(c,(0x5B00,224),cuts)
    return dict(passed=True,rows=rows,counts=dict(counts),cuts=len(cuts),
                actual_actor_and_firebar_order_full_state_and_ordered_OAM_exact=True)


def interrupts(parent,cuts):
    vectors=Counter();effects=Counter();minimum=255
    def view(c):
        m=c.memory
        return ((c.pc,c.a,c.x,c.y,c.p,c.sp),bytes(m[0x101+c.sp:0x200]),
                bytes(m[3:13]),bytes(m[0x15A:0x17B]),tuple(m.rawtags))
    def until(c,stop):
        nonlocal minimum
        for _ in range(300000):
            if(c.pc,c.sp)==stop:return
            minimum=min(minimum,c.sp);assert c.memory[c.pc],('ISR BRK',hex(c.pc));c.step()
        raise AssertionError(('ISR bound',hex(c.pc)))
    for original,stop in cuts.values():
        for kind in ('nmi','irq'):
            if kind=='irq' and original.p&4:continue
            c=E.Shared.clone(original);old=E.Shared.clone(original,parent);reference=E.Shared.clone(original)
            for z in(c,old,reference):N.put(z.memory,NmiDisable=255);E.Shared.clear(z.memory)
            point=c.pc,c.sp;before=view(c)
            for z in(c,old):getattr(z,kind)();until(z,point)
            assert view(c)==view(old)==before,(kind,hex(original.pc),'foreground',
                [(i,a,b)for i,(a,b)in enumerate(zip(before,view(c)))if a!=b])
            E.equal(c.memory,old.memory,(kind,hex(original.pc),'parent ISR'))
            assert c.memory.writes==old.memory.writes and c.memory.ram_writes==old.memory.ram_writes
            # Only parent-identical ISR-owned writes may alter the no-IRQ
            # continuation reference. Never normalize a foreground mismatch.
            for at,val in old.memory.writes:
                assert not (3<=at<13 or 0x15A<=at<0x17B or 0x200<=at<0x304),(kind,hex(at),'foreground write')
            for at in (*range(0x17B),*range(0x200,0x800),*range(0x5C00,0x8000)):
                if c.memory[at]!=reference.memory[at]:reference.memory[at]=c.memory[at];effects[kind,at]+=1
            for bank,offset,val in old.memory.ram_writes:
                reference.memory.ram[bank][offset]=val;effects[kind,0x10000+8192*bank+offset]+=1
            reference.memory.ppuctrl=c.memory.ppuctrl
            E.Shared.clear(c.memory);E.Shared.clear(reference.memory)
            finish(c,stop);finish(reference,stop)
            assert(c.pc,c.a,c.x,c.y,c.p,c.sp)==(reference.pc,reference.a,reference.x,reference.y,reference.p,reference.sp),(kind,'continuation regs')
            E.equal(c.memory,reference.memory,(kind,hex(original.pc),'full continuation'))
            vectors[kind]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(vectors),minimum_SP=minimum,
                foreground_and_complete_draw_continuation_exact=True,
                parent_identical_ISR_effects=[(kind,hex(at),n)for(kind,at),n in sorted(effects.items())])


def specialized(parent,image):
    import compose_shared_metasprite_ingress_1129 as Ingress
    counts=Counter();paths=set()
    for ptr in(0xB329,0xB33A,0xADAE,0xADEC,0xAF2F,0xAF38,0xAF41,0xAF4A):
        for x in(0,120,247,248,255):
            for y in(0,184,247,248,255):
                for active in(0,1,128):
                    for cursor in(0,1,240,248,252):
                        a,b=[Ingress.fixture(raw,ptr=ptr,x=x,y=y,active=active,
                             cursor=cursor,rotation=252,flags=(x+y+cursor)&255)for raw in(parent,image)]
                        for field in('regs','OAM','scratch','cursor','writes','path'):
                            assert a[field]==b[field],(ptr,x,y,active,cursor,field)
                        paths.update(a['path']);counts['specialized']+=1
    assert set(Ingress.TAIL_JUMPS)<=paths
    return dict(passed=True,cases=dict(counts),all3_original_tail_ingresses=True,
                ordered_writes_full_AXYP_SP_scratch_exact=True)


def qualify(parent):
    assert C.H(parent)==C.PARENT
    image=C.compose(parent);assert C.inverse(image)==parent
    proof=dict(passed=True,source_CPU_only=True,Mesen=False,parent_SHA256=C.H(parent),candidate_SHA256=C.H(image),
               worker=C.worker()[2],ownership=ownership(parent,image))
    proof['prefix_gate']=prefix_gate(parent,image)
    proof['loops']=loop_domain(parent,image)
    proof['generic']=generic(parent,image)
    proof['specialized']=specialized(parent,image)
    bundle=W.Symbols.bundle();proof['Main']=main_profiles(parent,image,bundle)
    cuts={};proof['occupied']=occupied(parent,image,bundle,cuts)
    proof['interrupts']=interrupts(parent,cuts)
    proof['bindings']={str(p):C.H(Path(p).read_bytes())for p in(__file__,C.__file__,
        'tools/audit/compose_shared_metasprite_positive_1129.py',
        'tools/audit/check_shinobi_shared_epoch_1130.py')}
    proof['patches']=[dict(offset=at,before=old.hex(),after=new.hex())for at,old,new in C.edits()]
    proof['inverse_exact']=C.inverse(image)==parent
    return image,proof


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt',type=Path)
    args=p.parse_args()
    parent=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    if C.H(parent)!=C.PARENT:
        import compose_shared_nmi_admission_1130 as Audio
        import compose_shared_naked_tail_1130 as Tail
        assert C.H(parent)==Tail.PARENT,'Expected exact0b731 or61357'
        parent=Audio.compose(Tail.compose(parent))
    image,proof=qualify(parent)
    if args.receipt:
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        args.receipt.write_text(json.dumps(proof,indent=2)+'\n')
    print('RENDER_FINAL',json.dumps({k:v for k,v in proof.items()if k in(
        'passed','parent_SHA256','candidate_SHA256','prefix_gate','loops','specialized','Main','occupied','interrupts','inverse_exact')}),flush=True)
