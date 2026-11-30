"""Source CPU checks for lossless native pointer-table funding; no ROM output."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import json
import random

import compose_shared_pointer_delta_1130 as C
import compose_shared_metasprite_loop_1129 as Render
import check_shinobi_shared_epoch_1130 as E
R,N,W,B=E.R,E.N,E.W,E.B
SEEDS={}


def flat(raw,entry,*,pose=0x67,face=1,flags=0x31,slot=1,x=120,xh=0,y=184,yh=1,
         flip=0,attr=0,cursor=0,rotation=248,active=1,owner=0,stop=None):
    m=Render.Memory(65536);m[0xA000:0xC000]=raw[C.off(0xA000):C.off(0xA000)+8192]
    m[0x200:0x304]=bytes((i*17+31)&255 for i in range(260))
    m[0x6002]=owner;m[0x53E+slot]=face;m[0x75+slot]=x;m[0x5C+slot]=xh
    m[0xBD+slot]=y;m[0xA4+slot]=yh;m[0x587+slot]=attr;m[0x6FA+slot]=flip
    m[0x6DE]=cursor;m[0x6C08]=rotation;m[0x6C0B]=active
    c=Render.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=83,pose,slot,flags,224
    c.stPushWord(0x5AFF);m.watch=True;m.writes=[]
    target=0x5B00 if stop is None else stop
    for _ in range(20000):
        if c.pc==target:break
        assert m[c.pc],('flat BRK',hex(c.pc),pose,face,slot);c.step()
    else:raise AssertionError(('flat bound',hex(c.pc)))
    return c,dict(regs=(c.a,c.x,c.y,c.p,c.sp),scratch=bytes(m[3:13]),
        cursor=m[0x6DE],OAM=bytes(m[0x200:0x304]),
        writes=[(at,v)for at,v in m.writes if not 0x100<=at<0x200],cycles=c.processorCycles)


def pointer_prefix(parent,image):
    cases=0;hist=Counter();moved=C.draw()[1]
    for pose in range(252):
        for face in range(256):
            options=dict(pose=pose,face=face,flags=(pose*17+face)&255,slot=(pose+face)%24)
            old,a=flat(parent,C.START,stop=0xA438,**options)
            new,b=flat(image,C.START,stop=moved(0xA438),**options)
            for field in('regs','scratch','cursor','OAM','writes'):
                assert a[field]==b[field],(pose,face,field,a[field],b[field])
            hist[a['cycles']-b['cycles']]+=1;cases+=1
    for flags in range(256):
        for pose in(0,1,0x5C,0x64,0x67,0x68,0xE9,0xFB):
            for face in(0,1,2,255):
                options=dict(pose=pose,face=face,flags=flags,slot=1)
                _,a=flat(parent,C.START,stop=0xA438,**options)
                _,b=flat(image,C.START,stop=moved(0xA438),**options)
                assert all(a[k]==b[k]for k in('regs','scratch','cursor','OAM','writes')),(pose,face,flags,'P')
                cases+=1
    return dict(passed=True,cases=cases,all252_indices_all256_directions=True,
        all256_P_samples=True,first_live_XY_setup_AXYP_SP_scratch_and_ordered_writes_exact=True,
        saved_cycle_histogram=dict(hist))


def whole_draw(parent,image):
    cases=0;hist=Counter()
    for pose in range(252):
        for face in(1,2):
            for flip in(0,1,31,32,63,128,129,255):
                for x,y,cursor in((0,0,0),(120,184,0),(248,247,248),(255,255,252)):
                    kw=dict(pose=pose,face=face,flip=flip,x=x,y=y,cursor=cursor,
                            flags=(pose*13+flip+cursor)&255,slot=1)
                    _,a=flat(parent,C.START,**kw);_,b=flat(image,C.START,**kw)
                    for field in('regs','scratch','cursor','OAM','writes'):
                        assert a[field]==b[field],('draw',kw,field,a[field],b[field])
                    hist[a['cycles']-b['cycles']]+=1;cases+=1
    return dict(passed=True,cases=cases,all252_indices=True,eight_flip_offsets=True,
                full_AXYP_SP_scratch_cursor_ordered_native_writes_exact=True,saved_cycle_histogram=dict(hist))


def mini(parent,image):
    cases=0;hist=Counter()
    for pose in(0x67,0x68):
        for face in range(256):
            for flags in range(256):
                kw=dict(pose=pose,face=face,flags=flags,slot=1+(flags%6),owner=41,
                    cursor=(0,1,240,248)[flags&3],x=(0,120,248,255)[flags>>2&3],
                    active=flags&1,rotation=flags)
                _,a=flat(parent,0xA09E,**kw);_,b=flat(image,0xA09E,**kw)
                for field in('regs','scratch','cursor','OAM','writes'):
                    assert a[field]==b[field],('Mini',kw,field,a[field],b[field])
                hist[a['cycles']-b['cycles']]+=1;cases+=1
    return dict(passed=True,cases=cases,indices=[0x67,0x68],left_right=[[0xAF2F,0xAF38],[0xAF41,0xAF4A]],
        all256_directions_all256_P=True,full_AXYP_SP_scratch_ordered_native_writes_exact=True,saved_cycle_histogram=dict(hist))


def floating(parent,image):
    cases=0;hist=Counter()
    for control in range(1,12):
        for flags in range(256):
            for yp in(0,23,24,127,255):
                results=[]
                for raw in(parent,image):
                    m=Render.Memory(65536);m[0xA000:0xC000]=raw[C.off(0xA000):C.off(0xA000)+8192]
                    slot=flags%7;m[0x10D+slot]=control;m[0x11B+slot]=yp;m[0x114+slot]=flags
                    m[0x6DE]=(0,1,240,248)[flags&3];m[0x6C08]=flags;m[0x6C0B]=flags&1
                    c=Render.NesMPU(memory=m,pc=0xA670);c.a,c.x,c.y,c.p,c.sp=83,slot,91,flags,224
                    c.stPushWord(0x5AFF);m.watch=True;m.writes=[]
                    for _ in range(2000):
                        if(c.pc,c.sp)==(0x5B00,224):break
                        c.step()
                    else:raise AssertionError('floating bound')
                    results.append((c,dict(regs=(c.a,c.x,c.y,c.p,c.sp),scratch=bytes(m[3:13]),
                        OAM=bytes(m[0x200:0x304]),cursor=m[0x6DE],
                        writes=[(at,v)for at,v in m.writes if not 0x100<=at<0x200])))
                (a,sa),(b,sb)=results
                assert sa==sb,(control,flags,yp,'floating',sa,sb)
                hist[a.processorCycles-b.processorCycles]+=1;cases+=1
    return dict(passed=True,cases=cases,all11_controls_all256_P=True,full_caller_AXYP_SP_scratch_and_ordered_native_writes_exact=True,
                saved_cycle_histogram=dict(hist))


def typed_boundaries(parent,image):
    counts=Counter();cycles=Counter()
    for name,entry,ids,index_register in(
        ('Float',0xA693,range(0x5C,0x67),'x'),('MegaDeath',0xB957,range(0xE5,0xE9),'y')):
        for index in ids:
            for flags in range(256):
                results=[]
                for raw in(parent,image):
                    m=Render.Memory(65536);m[0xA000:0xC000]=raw[C.off(0xA000):C.off(0xA000)+8192]
                    c=Render.NesMPU(memory=m,pc=entry)
                    c.a,c.x,c.y,c.p,c.sp=flags^83,index if index_register=='x'else flags^71,index if index_register=='y'else flags^109,flags,224
                    m.watch=True;m.writes=[]
                    for _ in range(4):c.step()
                    assert c.pc==entry+10
                    results.append((c,(c.a,c.x,c.y,c.p,c.sp,bytes(m[3:13]),tuple(m.writes))))
                (a,sa),(b,sb)=results;assert sa==sb,(name,index,flags,'typed boundary')
                cycles[name,a.processorCycles-b.processorCycles]+=1;counts[name]+=1
    assert all(delta==0 for name,delta in cycles)
    return dict(passed=True,cases=dict(counts),all256_P=True,complete_lookup_boundary_AXYP_SP_scratch_ordered_writes_and_cycles_exact=True)


COHORTS={'MARIO':(0,0),'BASS':(9,0),'SAMUS ARAN':(2,0),'ROGUE DAWN':(2,1),
    'MEGA MAN':(1,0),'PROTO MAN':(1,1),'MINI MARIO':(0,8),'FF FIGHTER':(21,0),
    'HULK HOGAN':(28,0),'SHINOBI':(10,1),'PRINCE PERSIA':(29,1),'DONKEY KONG':(27,0),'RASH':(23,0),
    'SIMON BELMONT':(5,0),'GRANT':(5,1),'SYPHA':(5,2),'ALUCARD':(5,3)}


def run(c,stop,cuts=None):
    for _ in range(1000000):
        if(c.pc,c.sp)==stop:return
        m=c.memory;tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1
        if cuts is not None and tag==132 and(C.START<=c.pc<C.END or C.CARRIER<=c.pc<C.LEASE or
            0xA5BA<=c.pc<0xA670 or C.FAST_START<=c.pc<C.FAST_START+88 or
            C.COLD_START<=c.pc<C.COLD_START+20 or c.pc in(0xA0DE,0xA0E1,0xA0E3)):
            key=m[0x6002],c.pc,c.p&4
            if key not in cuts or c.sp<cuts[key][0].sp:cuts[key]=(E.Shared.clone(c),stop)
        assert m[c.pc],('source BRK',hex(c.pc),tag);c.step()
    raise AssertionError(('source bound',hex(c.pc)))


def mains(parent,image,bundle):
    original=B.main_step;rows=[]
    def startup(m,pad,trace=None):return original(m,pad,trace or E.Cold())
    with patch.object(B,'main_step',startup),patch.dict(R.ROSTER,COHORTS):
        for name in COHORTS:
            models=[R.start(raw,bundle,name)for raw in(parent,image)];E.equal(*models,(name,'cold'))
            cycles=[0,0]
            for pad in(0,0,1,1,129,1,64,0):
                for j,m in enumerate(models):E.Shared.clear(m);cycles[j]+=original(m,pad,E.Cold())[0]
                E.equal(*models,(name,pad,'Main'))
                apu=lambda m:[(a,v)for a,v in m.writes if 0x4000<=a<=0x4017]
                assert apu(models[0])==apu(models[1]),(name,pad,'ordered APU/controller writes')
            SEEDS[name]=N.fork(models[0]);row=dict(name=name,updates=8,cycles=cycles,saved=cycles[0]-cycles[1]);rows.append(row)
            print('POINTER_MAIN',json.dumps(row),flush=True)
    return dict(passed=True,rows=rows,whole_native_SMC_WRAM_CHR_mapping_ordered_PPU_exact=True)


def actual_draw(parent,image,bundle,cuts):
    counts=Counter();hist=Counter();death=Counter();cutowners={'BASS','MINI MARIO','SAMUS ARAN','HULK HOGAN'}
    for name in COHORTS:
        seed=SEEDS[name]
        for scene in('zero','one','six','full','flash_flip','mixed','invalid','floating','firebar','helper'):
            for face in(1,2):
                for cursor in(0,248):
                    cpus=[];logs=[]
                    for new,raw in((False,parent),(True,image)):
                        c=N.NesMPU(memory=N.fork(seed),pc=0xA155);c=E.Shared.clone(c,raw);m=c.memory
                        m.raw_page(1,132);N.put(m,CurrentBank=132,CurrentOAMOffset=cursor,SpriteShuffleOffset=7,
                            FrameCounter=40+(cursor==0),GuestOamRotationActive=1,RgOamRotation=248)
                        at=W.address(bundle,'ObjectMetasprite');m[at:at+24]=bytes(24)
                        n=0 if scene in('zero','floating','firebar','helper')else 1 if scene=='one'else 6 if scene=='six'else 23
                        for i in range(1,n+1):
                            m[at+i]=0xFC if scene=='invalid'else 0x37 if scene=='mixed'and i&1 else 0x67+(i&1)
                            for field,val in(('PlayerFacingDir',face),('SprObject_X_Position',100+i%4*32),
                                ('SprObject_PageLoc',0),('SprObject_Y_Position',184),('SprObject_Y_HighPos',1),
                                ('SprObject_SprAttrib',8 if scene=='flash_flip'else 0),
                                ('ObjectVerticalFlip',128 if scene=='flash_flip'and i&1 else 0)):
                                m[W.address(bundle,field)+i]=val
                        if scene=='floating':
                            for i in range(6):
                                m[0x10D+i]=1+i;m[0x11B+i]=80+i*16;m[0x114+i]=80+i*24
                        if scene in('helper','firebar'):
                            N.put(m,AreaPointer=0x62,WorldNumber=1,ObjectOffset=0)
                            for field,val in(('Enemy_ID',0x1B if scene=='firebar'else 0x2B),('Enemy_Flag',1),
                                ('Enemy_State',0),('Enemy_X_Position',110),('Enemy_PageLoc',0),
                                ('Enemy_Y_Position',112),('Enemy_Y_HighPos',1)):
                                m[W.address(bundle,field)]=val
                            N.invoke(m,'InitEnemyObject',x=0)
                            if scene=='firebar':N.invoke(m,'ProcFirebar',x=0)
                            m.raw_page(1,132);N.put(m,CurrentBank=132)
                        c.pc=0xA038 if m[0x6002]==41 else 0xA155
                        c.a,c.x,c.y,c.p,c.sp=83,7,91,0x30,224;c.stPushWord(0x5AFF);E.Shared.clear(m)
                        run(c,(0x5B00,224),cuts if new and name in cutowners and cursor==0 else None)
                        cpus.append(c);logs.append([(at,v)for at,v in m.writes if 0x200<=at<0x304])
                    a,b=cpus
                    assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(name,scene,face,cursor,'regs')
                    E.equal(a.memory,b.memory,(name,scene,face,cursor,'actor'))
                    assert logs[0]==logs[1],(name,scene,'ordered OAM')
                    counts[scene]+=1;hist[scene,a.processorCycles-b.processorCycles]+=1
        print('POINTER_ACTORS',json.dumps(dict(name=name,cases=40)),flush=True)
        if name in('BASS','MEGA MAN','PROTO MAN'):
            for age in(0,2,4,6,16,63,128,168):
                for p in(0x30,0x31,0x70,0xB1):
                    cpus=[]
                    for new,raw in((False,parent),(True,image)):
                        c=N.NesMPU(memory=N.fork(seed),pc=0xB897);c=E.Shared.clone(c,raw);m=c.memory
                        m.raw_page(1,132);N.put(m,CurrentBank=132,MmDeathPit=0,MmDeathAge=age,
                            MmDeathX=120,MmDeathPage=0,MmDeathY=160,MmDeathYHigh=1,
                            CurrentOAMOffset=16,GuestOamRotationActive=1,RgOamRotation=248)
                        c.a,c.x,c.y,c.p,c.sp=83,7,91,p,224;c.stPushWord(0x5AFF);E.Shared.clear(m)
                        run(c,(0x5B00,224),cuts if new and age==16 and p==0x30 else None);cpus.append(c)
                    a,b=cpus
                    assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp),(name,age,p,'death regs')
                    E.equal(a.memory,b.memory,(name,age,p,'real MegaDeath reader'))
                    assert[(at,v)for at,v in a.memory.writes if 0x200<=at<0x304]==[(at,v)for at,v in b.memory.writes if 0x200<=at<0x304]
                    death[name]+=1
    return dict(passed=True,cases=dict(counts),death=dict(death),cuts=len(cuts),
        full_state_AXYP_SP_and_ordered_OAM_exact=True,
        savings={scene:dict(sorted((d,n)for(s,d),n in hist.items()if s==scene))for scene in counts})


def interrupts(parent,cuts):
    vectors=Counter();effects=Counter();minimum=255;owners={};status_saves=Counter()
    def view(c):
        m=c.memory
        # B is a software push annotation, not a physical P register bit.
        # py65 RTI forces it to1; the earlier unmasked probe was exactly
        # P20->P30 with every other foreground field unchanged.
        return ((c.pc,c.a,c.x,c.y,c.p&0xEF,c.sp),bytes(m[0x101+c.sp:0x200]),
                bytes(m[3:13]),bytes(m[0x15A:0x17B]),tuple(m.rawtags),bytes(m[0x200:0x304]))
    def until(c,stop):
        nonlocal minimum
        for _ in range(300000):
            if(c.pc,c.sp)==stop:return
            if c.pc in(0xF069,0xF080):
                allowed=(157,224)if c.pc==0xF069 else(157,)
                assert c.memory.rawtags[1]in allowed,('fixed native4 alias',hex(c.pc),c.memory.rawtags)
            minimum=min(minimum,c.sp);assert c.memory[c.pc],('ISR BRK',hex(c.pc));c.step()
        raise AssertionError(('ISR bound',hex(c.pc)))
    for original,stop in cuts.values():
        owners.setdefault(original.memory[0x6002],original)
        for kind in('nmi','irq'):
            if kind=='irq'and original.p&4:continue
            c=E.Shared.clone(original);old=E.Shared.clone(original,parent);reference=E.Shared.clone(original)
            for z in(c,old,reference):N.put(z.memory,NmiDisable=255);E.Shared.clear(z.memory)
            point=c.pc,c.sp;before=view(c)
            for z in(c,old):getattr(z,kind)();until(z,point)
            assert view(c)==view(old)==before,(kind,hex(original.pc),'foreground',[(i,a,b)for i,(a,b)in enumerate(zip(before,view(c)))if a!=b])
            E.equal(c.memory,old.memory,(kind,hex(original.pc),'parent ISR'))
            assert c.memory.writes==old.memory.writes and c.memory.ram_writes==old.memory.ram_writes
            # Actual NMI temporarily uses R0/SMC and restores them. The exact
            # before/after view above protects their net value, not transient
            # writes. Only parent-identical effects outside that view enter
            # the uninterrupted continuation reference below.
            for at in(*range(0x17B),*range(0x200,0x800),*range(0x5C00,0x8000)):
                if c.memory[at]!=reference.memory[at]:reference.memory[at]=c.memory[at];effects[kind,at]+=1
            for bank,offset,val in old.memory.ram_writes:
                reference.memory.ram[bank][offset]=val;effects[kind,0x10000+8192*bank+offset]+=1
            reference.memory.ppuctrl=c.memory.ppuctrl
            E.Shared.clear(c.memory);E.Shared.clear(reference.memory)
            run(c,stop);run(reference,stop)
            assert(c.pc,c.a,c.x,c.y,c.p,c.sp)==(reference.pc,reference.a,reference.x,reference.y,reference.p,reference.sp),(kind,'continuation regs')
            E.equal(c.memory,reference.memory,(kind,hex(original.pc),'full continuation'))
            vectors[kind]+=1
    # Changed intermediate ALU flags must not influence an interrupt's APU or
    # application effects. This compares actual handlers under all16 NZCV
    # combinations; no state differences are normalized.
    domains=0
    for owner,original in owners.items():
        for kind in('nmi','irq'):
            baseline=None
            for bits in range(16):
                for register in range(4):
                    c=E.Shared.clone(original);N.put(c.memory,NmiDisable=255);E.Shared.clear(c.memory)
                    c.p=0x30|(bits&1)|((bits&2))|((bits&4)<<4)|((bits&8)<<4)
                    if register==1:c.a^=255
                    if register==2:c.x^=255
                    if register==3:c.y^=255
                    point=c.pc,c.sp;getattr(c,kind)();access=[]
                    # WWF's declared audio status-save byte is deliberately
                    # the interrupted P. Bind its exact current producer and
                    # sole consumer, including overwrite-before-read, before
                    # treating that one dead save byte as a flag-domain result.
                    for _ in range(300000):
                        if(c.pc,c.sp)==point:break
                        if bytes(c.memory[c.pc:c.pc+3])in(bytes.fromhex('8dfdbf'),bytes.fromhex('adfdbf'))and c.memory.rawtags[1]==1:
                            access.append((c.pc,c.memory.rawtags[(c.pc-0x8000)//8192],c.memory[c.pc]))
                            if c.pc==0xDE67:
                                assert bytes(c.memory[c.pc:c.pc+12])==bytes.fromhex('8dfdbfa9bf48a9b048a9028d')
                            if c.pc==0xBFB1:
                                assert bytes(c.memory[c.pc:c.pc+12])==bytes.fromhex('adfdbf4828ad77072901d02a')
                        c.step()
                    else:raise AssertionError(('flag-domain ISR bound',kind,hex(c.pc)))
                    if access:assert access==[(0xDE67,3,0x8D),(0xBFB1,1,0xAD)],access
                    if baseline is None:baseline=c
                    else:
                        diffs=[(bank,offset,x,y)for bank,(a,b)in enumerate(zip(baseline.memory.ram,c.memory.ram))
                               for offset,(x,y)in enumerate(zip(a,b))if x!=y]
                        if diffs:
                            assert kind=='nmi'and access==[(0xDE67,3,0x8D),(0xBFB1,1,0xAD)]and len(diffs)==1,diffs
                            bank,offset,x,y=diffs[0]
                            assert(bank,offset)==(1,0x1FFD)and x^y==0x40,diffs
                            # This is only the synthetic all-P independence
                            # view. Actual parent/candidate ISR comparisons
                            # above retain exact physical RAM and write logs.
                            status_saves[owner,kind,bank,offset,x,y]+=1
                            saved=c.memory.ram[bank][offset];c.memory.ram[bank][offset]=x
                            E.equal(baseline.memory,c.memory,(owner,kind,bits,register,'all but proven audio P save'))
                            c.memory.ram[bank][offset]=saved
                        else:E.equal(baseline.memory,c.memory,(owner,kind,bits,register,'register and NZCV independence'))
                        io=lambda m:[(a,v)for a,v in m.writes if 0x2000<=a<0x6000]
                        assert io(baseline.memory)==io(c.memory),(owner,kind,bits,register,'ordered ports')
                    domains+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(vectors),minimum_SP=minimum,
        foreground_and_full_continuation_exact=True,NZCV_effect_independence_cases=domains,
        B_only_ISR_view_explanation='py65 RTI forces softwareB; exact diagnosed20to30, physicalNZCVID preserved',
        WWF_audio_P_save_domain_only=[dict(owner=o,kind=k,bank=b,offset=off,baseline=x,variant=y,cases=n)
            for(o,k,b,off,x,y),n in sorted(status_saves.items())],
        WWF_audio_P_save_lifetime='WRAM1:1FFD is source-declared WfAudioSavedP; exact DE67 store precedes sole BFB1 load/PHA/PLP each admitted NMI. Only its copied V bit differs in synthetic all-P domains; actual paired ISR bytes/writes remain exact.',
        parent_identical_ISR_effects=[(kind,hex(at),n)for(kind,at),n in sorted(effects.items())])


def ownership(parent,image,bundle):
    import prince_cold_header_compact_1130 as Header
    import re
    moved=C.draw()[1];native=parent[C.off(0xA000):C.off(0xA000)+8192]
    near=[];relative=[];far=[];publics=[];readers={0xB5D6:[],0xB6D2:[]}
    # Explicit documented6502 absolute read instructions. Odd byte patterns
    # elsewhere are retained in the raw census and classified separately.
    absolute={0x0D,0x1D,0x19,0x2D,0x3D,0x39,0x4D,0x5D,0x59,0x6D,0x7D,0x79,
              0xAD,0xBD,0xB9,0xAC,0xAE,0xBC,0xBE,0xCD,0xDD,0xD9,0xED,0xFD,0xF9,0x2C}
    rawwords={0xB5D6:[],0xB6D2:[]}
    for bank in range(128):
        data=parent[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            target=data[i+1]|data[i+2]<<8
            if target in readers:
                rawwords[target].append((bank,0xA000+i,data[i]))
                if data[i]in absolute:readers[target].append((bank,0xA000+i,data[i]))
            if bank==4 and data[i]in(0x20,0x4C)and C.START<=target<C.END and not C.START<=0xA000+i<C.END:
                near.append((0xA000+i,target))
            if bank==4 and data[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
                destination=0xA000+i+2+int.from_bytes(data[i+1:i+2],'little',signed=True)
                if C.START<=destination<C.END and not C.START<=0xA000+i<C.END:relative.append((0xA000+i,destination))
    assert near==[(0xA0EE,C.START),(0xA184,C.START),(0xA1B2,C.START),(0xA22F,C.START),
                  (0xA2ED,0xA4CB),(0xA2F0,0xA488),(0xBF77,0xA422)] and not relative,(near,relative)
    assert readers[0xB5D6]==[(4,0xA0DE,0xBD),(4,0xA3F7,0xBD),(4,0xA693,0xBD),
                            (4,0xB957,0xB9),(28,0xA70D,0x19),(28,0xA71B,0x1D)],readers
    assert readers[0xB6D2]==[(4,0xA3FC,0xBD),(4,0xA698,0xBD),(4,0xB95C,0xB9),(110,0xB8BB,0x5D)],readers
    cv=Path('src/audio/roster/castlevania.inc').read_text()
    cvproof=[]
    for name,pc,first in(('Cva4d6',0xA70D,0x19),('Cva4e4',0xA71B,0x1D)):
        assert W.location(bundle,name)==C.off(pc,28)
        labels=[f'Cv{int(name[2:],16)+j:04x}'for j in range(3)]
        for label,value in zip(labels,(first,0xD6,0xB5)):
            assert re.search(r'(?m)^'+label+r':\s*\n\s*\.byte \$'+f'{value:02x}'+r'\s*$',cv)
        assert parent[C.off(pc,28):C.off(pc,28)+3]==bytes((first,0xD6,0xB5))
        cvproof.append(dict(symbol=name,file_offset=W.location(bundle,name),bytes=[first,0xD6,0xB5],kind='explicit CV note data'))
    music=Path('audio/full-roster/full-0a.bin').read_bytes()
    assert parent[16+110*8192:16+111*8192]==music
    chunks=Header.extract(parent)[0]
    streams=[parent[16+i*8192:16+(i+1)*8192]for i in range(128)]+list(chunks)
    for bank,data in enumerate(streams):
        for i in range(len(data)-17):
            if data[i]==data[i+5]==data[i+10]==0xA9 and data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==132:
                target=data[i+1]|data[i+6]<<8
                if C.START<target<C.END or C.CARRIER<=target<C.CARRIER_END:far.append((bank,i,target))
    assert not far
    public=parent[C.off(0xA000,79):C.off(0xA000,79)+8192]
    for row in range(144):
        index=public[0x1975+row];tag=public[0x1A33+index];target=public[0x18E5+row]|public[0x1A05+index]<<8
        if tag==132 and(C.START<target<C.END or C.CARRIER<=target<C.CARRIER_END):publics.append((row,target))
    assert not publics
    rda=[]
    for count,bo,ho in((192,0x7DBB7,0x7DC77),(32,0x7DE4F,0x7DE6F)):
        for i in range(count):
            if parent[bo+i]&127==4:rda.append((i,parent[ho+i]))
    assert not rda
    # Three false fixed near calls straddle immediate operands and opcodes.
    for bank,pc,expected in((126,0x94CB,'38e920a8a575'),(126,0x9CD7,'4c209da41e'),(127,0xE202,'c92060a5bd')):
        value=bytes.fromhex(expected);assert parent[C.off(pc,bank):C.off(pc,bank)+len(value)]==value
    # Real fixed callers explicitly map E0/9D, never native4. The F069 route
    # is the unchanged full AudioUpdate prologue/continuation, previously
    # qualified in the delivered current NMI component.
    assert parent[C.off(0xF05D,127):C.off(0xF069,127)]==bytes.fromhex('ad450148a9e08d15514cb9bc')
    assert parent[C.off(0xF07B,127):C.off(0xF083,127)]==bytes.fromhex('a99d8d15512025a4')
    assert parent[C.off(0xB7CD)]==image[C.off(0xB7CD)]==C.OLD_HIGH[-1]
    typed=[]
    for name,ids,low,high in(('Mini',(0x67,0x68),C.MINI_CACHE,None),
        ('Floatey',tuple(range(0x5C,0x67)),C.FLOAT_LOW,C.FLOAT_HIGH),
        ('MegaDeath',tuple(range(C.PARTICLE_BASE,C.PARTICLE_BASE+4)),C.DEATH_LOW,C.DEATH_HIGH)):
        base=ids[0]
        for i,index in enumerate(ids):
            assert image[C.off(low+i)]==C.OLD_LOW[index]
            assert ((0xD6+index)>255)==(((low-base)&255)+index>255)
            if high is not None:
                assert image[C.off(high+i)]==C.OLD_HIGH[index]
                assert ((0xD2+index)>255)==(((high-base)&255)+index>255)
        typed.append(dict(name=name,indices=ids,all_cached_bytes_and_indexed_pagecross_cycles_exact=True))
    allowed={i for at,old,new in C.edits(parent)for i in range(at,at+len(old))}
    assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(parent,image)))
    assert Header.extract(parent)[0]==Header.extract(image)[0]
    return dict(passed=True,all7_near_entries=near,three_retargeted_interiors=[(a,moved(b))for a,b in near if a in(0xA2ED,0xA2F0,0xBF77)],
        external_relative=relative,all144_public_interior=publics,native_and_decoded_literal_far_interior=far,
        all128_native_base_operand_raw=rawwords,actual_absolute_readers=readers,
        CV_note_data=cvproof,full_music_bank110_SHA256=C.H(music),all224_RDA_pages_exclude_native4=True,
        PlayerBankTable_B7CD_sentinel_preserved=True,typed_cache_contracts=typed,decoded_chunks_SHA256=[C.H(c)for c in chunks],
        all_descriptor_CHR_assets_cookies_unowned_bytes_exact=True,
        actual_draw_source='Current61357 raw238-instruction CFG, not historical symbol allocation',
        source_boundary='Published IDs0..FB; ordinary loop rejectsFC..FF; float controls1..11 are clamped by FloateyNumbersCore; Mini direct IDs67/68; MegaDeath four typed particles')


def busy_mains(parent,image,bundle):
    rows=[];original=B.main_step
    for name in COHORTS:
        for count,face,popup in((1,2,False),(6,2,False),(6,1,False),(6,2,True)):
            models=[]
            for raw in(parent,image):
                c=N.NesMPU(memory=N.fork(SEEDS[name]),pc=0x5B00);c=E.Shared.clone(c,raw);m=c.memory
                for i in range(6):m[W.address(bundle,'Enemy_Flag')+i]=0
                for i in range(count):
                    for field,value in(('Enemy_ID',6),('Enemy_Flag',1),('Enemy_State',0),
                        ('Enemy_X_Position',100+i*24),('Enemy_PageLoc',0),('Enemy_Y_Position',184),
                        ('Enemy_Y_HighPos',1),('Enemy_MovingDir',face)):
                        m[W.address(bundle,field)+i]=value
                    N.put(m,ObjectOffset=i);N.invoke(m,'InitEnemyObject',x=i)
                    m[W.address(bundle,'Enemy_MovingDir')+i]=face
                if popup:
                    m[0x10D]=2;m[0x11B]=96;m[0x114]=180
                    m[W.address(bundle,'FloateyNum_Timer')]=48
                models.append(m)
            E.equal(*models,(name,count,face,popup,'busy seed'))
            cycles=[0,0]
            for pad in(0,0,64,64,0,1):
                for j,m in enumerate(models):E.Shared.clear(m);cycles[j]+=original(m,pad,E.Cold())[0]
                E.equal(*models,(name,count,face,popup,pad,'busy Main'))
                ports=lambda m:[(a,v)for a,v in m.writes if 0x4000<=a<=0x4017]
                assert ports(models[0])==ports(models[1]),(name,'busy ordered APU')
            row=dict(name=name,actors=count,facing=face,popup=popup,updates=6,cycles=cycles,
                     saved=cycles[0]-cycles[1],saved_per_Main=(cycles[0]-cycles[1])/6)
            rows.append(row);print('POINTER_BUSY',json.dumps(row),flush=True)
    natural=[r for r in rows if r['facing']==2]
    return dict(passed=True,rows=rows,natural_left_moving_crowds_net_positive=all(r['saved']>=0 for r in natural),
                reverse_direction_controls=[r for r in rows if r['facing']==1 and r['saved']<0],
                native_initialized_actors_physics_APU_full_state_exact=True,Mesen=False)


def generic_fast(parent,image):
    counts=Counter();hist=Counter();rng=random.Random(1130)
    def pair(group,**kw):
        a,b=[Render.fixture(raw,**kw)for raw in(parent,image)]
        for field in('regs','OAM','scratch','cursor','writes'):
            assert a[field]==b[field],(group,kw,field,a[field],b[field])
        counts[group]+=1;hist[group,a['cycles']-b['cycles']]+=1
    for axis in('X','Y'):
        for origin in range(256):
            for delta in range(256):
                pair('all_'+axis+'_signed_offsets',x=origin if axis=='X'else 120,
                    y=origin if axis=='Y'else 180,dx=delta if axis=='X'else 0,
                    dy=delta if axis=='Y'else 0,flags=(origin+delta)&255,active=delta&1,rotation=origin,count=2)
        print('POINTER_GENERIC',json.dumps(dict(stage=axis,counts=dict(counts))),flush=True)
    for attr in range(256):
        for local in range(256):pair('all_attribute_pairs',attr=attr,local_attr=local,flags=attr^local,count=2)
    for header in(0,1,2,3,4,8,12,124,128,132,248,252,255):
        for cursor in range(256):
            for active in(0,1):pair('header_capacity_rotation',header=header,cursor=cursor,active=active,
                rotation=cursor,count=max(1,header//4),flags=cursor)
    for i in range(4096):
        pair('all_other_high_pages_and_P',x=rng.randrange(256),xh=rng.randrange(256),y=rng.randrange(256),
             yh=rng.randrange(256),dx=rng.randrange(256),dy=rng.randrange(256),attr=rng.randrange(256),
             local_attr=rng.randrange(256),flags=rng.randrange(256),count=rng.choice((1,2,3,12,31,63)),
             rotation=rng.randrange(256),active=rng.randrange(2))
    for count in(2,3,4,7,12,24,31,63):
        for i in range(64):
            record=bytes((count*4,))+bytes(rng.randrange(256)for _ in range(count*4))
            class Packet(Render.Memory):
                def __setitem__(self,key,value):
                    if isinstance(key,slice)and key.start==0x8000:value=record+value[len(record):]
                    return super().__setitem__(key,value)
            with patch.object(Render,'Memory',Packet):pair('mixed_firstclip_handoff',count=count,x=rng.randrange(256),
                y=rng.randrange(256),flags=rng.randrange(256),active=i&1,rotation=rng.randrange(256))
    return dict(passed=True,cases=dict(counts),total=sum(counts.values()),
        exact_full_AXYP_SP_scratch_cursor_and_all_ordered_writes=True,
        savings={group:dict(sorted((d,n)for(g,d),n in hist.items()if g==group))for group in counts})


def specialized(parent,image):
    import compose_shared_metasprite_ingress_1129 as Ingress
    paths=set();cases=0
    for ptr in(0xB329,0xB33A,0xADAE,0xADEC,0xAF2F,0xAF38,0xAF41,0xAF4A):
        for x in(0,120,247,248,255):
            for y in(0,184,247,248,255):
                for active in(0,1,128):
                    for cursor in(0,1,240,248,252):
                        a,b=[Ingress.fixture(raw,ptr=ptr,x=x,y=y,active=active,cursor=cursor,
                            rotation=252,flags=(x+y+cursor)&255)for raw in(parent,image)]
                        for field in('regs','OAM','scratch','cursor','writes','path'):
                            assert a[field]==b[field],(ptr,x,y,active,cursor,field)
                        paths.update(a['path']);cases+=1
    assert set(Ingress.TAIL_JUMPS)<=paths
    return dict(passed=True,cases=cases,all3_original_tail_ingresses_and_ordered_writes_exact=True)


def fast_scope(parent,funded,image):
    assert C.inverse(funded)==C.inverse(image)==parent
    assert C.fast_transform(image,True)==funded
    code,labels,proof=C.fast_worker();generic,glabels,cold,gproof=C.fast_generic()
    native=funded[C.off(0xA000):C.off(0xA000)+8192]
    target=C.Existing.worker()[1]['LoopEnded']
    near=[0xA000+i for i in range(8190)if native[i]in(0x20,0x4C)and
          native[i+1]|native[i+2]<<8==target and not 0xA5BA<=0xA000+i<0xA670]
    assert near==list(C.TAIL_JUMPS),near
    oldtail=C.Existing.worker()[0][target-0xA5BA:target-0xA5BA+17]
    newtail=generic[glabels['LoopEnded']-0xA5BA:glabels['LoopEnded']-0xA5BA+17]
    assert oldtail==newtail
    owned=set(range(C.Existing.Base.OFFSET,C.Existing.Base.OFFSET+182))
    owned.update(range(C.off(C.FAST_START),C.off(C.FAST_START)+len(code)))
    if cold:owned.update(range(C.off(C.COLD_START),C.off(C.COLD_START)+len(cold)))
    for pc in C.TAIL_JUMPS:owned.update(range(C.off(pc),C.off(pc)+3))
    assert all(a==b or i in owned for i,(a,b)in enumerate(zip(funded,image)))
    assert C.right_pointers(parent)==C.right_pointers(funded)==C.right_pointers(image)
    return dict(passed=True,worker=proof,worker_SHA256=C.H(code),generic=gproof,
        original_generic_SHA256=C.H(C.Existing.worker()[0]),generic_SHA256=C.H(generic),
        labels=glabels,fast_labels=labels,all3_tail_near_ingresses=near,
        tail17bytes_exact=True,all_unowned_bytes_exact=True,pure_two_stage_inverse_exact=True)


def qualify(parent):
    assert C.H(parent)==C.PARENT
    funded=C.compose(parent);image=C.compose(parent,fast=True);bundle=W.Symbols.bundle()
    proof=dict(passed=True,source_CPU_only=True,Mesen=False,installed=False,outputs=0,
        parent_SHA256=C.H(parent),funding_SHA256=C.H(funded),candidate_SHA256=C.H(image),
        symbol_snapshot_ROM_SHA256=C.H(bundle['raw']),
        symbol_scope='Address hints checked against actual current bytes; current raw CFG is authoritative')
    fund=dict(ownership=ownership(parent,funded,bundle),pointer_prefix=pointer_prefix(parent,funded),
              typed_boundaries=typed_boundaries(parent,funded),full_draw=whole_draw(parent,funded),
              Mini=mini(parent,funded),floating=floating(parent,funded))
    print('POINTER_FUNDING_FINITE',json.dumps({k:{'passed':v['passed']}for k,v in fund.items()}),flush=True)
    fund['Main']=mains(parent,funded,bundle);cuts={}
    fund['actors']=actual_draw(parent,funded,bundle,cuts);fund['ISR']=interrupts(parent,cuts)
    proof['funding']=fund
    combined=dict(scope=fast_scope(parent,funded,image),generic=generic_fast(parent,image),
                  specialized=specialized(parent,image))
    combined['Main']=mains(parent,image,bundle);cuts={}
    combined['actors']=actual_draw(parent,image,bundle,cuts)
    combined['busy']=busy_mains(parent,image,bundle)
    combined['ISR']=interrupts(parent,cuts)
    proof['combined']=combined
    proof['all_scenes_cycle_nonregression']=combined['busy']['natural_left_moving_crowds_net_positive']
    proof['known_busy_cycle_regressions']=[row for row in combined['busy']['rows']if row['saved']<0]
    proof['delivery_scope']='Source CPU equivalence only. Native cadence remains untested. Busy cycle regressions are explicit; no uniform lag/cycle claim.'
    paths=(Path(__file__),Path(C.__file__),Path(Render.__file__),Path(E.__file__),
        Path('tools/audit/compose_shared_metasprite_positive_1129.py'),
        Path('tools/audit/compose_shared_metasprite_ingress_1129.py'),
        Path('src/metasprite_engine.s'),Path('src/metasprite.s'),Path('src/megaman_death.s'),
        Path('src/game.s'),Path('src/audio/roster/castlevania.inc'),Path('src/full_roster_music.inc'))
    paths+= (Path('tools/reference/wwf_roster_native_support_v1.s'),)
    proof['bindings']={str(p).replace('\\','/'):C.H(p.read_bytes())for p in paths}
    proof['old05_study_unchanged']={name:C.H(Path('tools/audit',name).read_bytes())for name in(
        'compose_shared_render_fast_1130.py','check_shared_render_fast_1130.py')}
    assert proof['old05_study_unchanged']=={
        'compose_shared_render_fast_1130.py':'3d88fc5b0c118b6ffe44e460c2a7f48370f84bad37fe202b631ecd81b64f4434',
        'check_shared_render_fast_1130.py':'d661b205844794ebed63230c398b1dba16df935aadcdc883c0ffd0b836614076'}
    proof['inverse_exact']=C.inverse(image)==parent
    return image,proof


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--receipt',type=Path)
    p.add_argument('--admission-parent',action='store_true',help='Recover exact61357 from current A1+D9 descendant in memory')
    args=p.parse_args()
    parent=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    source_input=dict(path='C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes',SHA256=C.H(parent))
    if args.admission_parent:
        import compose_shared_a1_admission_1130 as A1, compose_shared_d9_side_admission_1130 as D9
        parent=A1.inverse(D9.inverse(parent));assert C.H(parent)==C.PARENT
        source_input['recovery']='A1.inverse(D9.inverse(installed)); no file copies'
        source_input['recovery_bindings']={module.__file__:C.H(Path(module.__file__).read_bytes())for module in(A1,D9)}
    image,proof=qualify(parent)
    proof['source_input']=source_input
    if args.receipt:
        import build_storage_guard_v1 as Storage
        # Root reuses its existing two-file native queue. Reserve only this
        # one new aggregate receipt; never raise the workspace cap.
        Storage.preflight(private_root=args.receipt.parent,reserved_files=1,reserved_bytes=262144,fresh=True)
        args.receipt.parent.mkdir(parents=True,exist_ok=True)
        proof['outputs']=1;args.receipt.write_text(json.dumps(proof,indent=2)+'\n')
    print('POINTER_FINAL_JSON '+json.dumps(proof,separators=(',',':')),flush=True)
