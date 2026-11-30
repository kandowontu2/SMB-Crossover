"""Current-byte C1 frame/cold/foreign/ISR comparisons; fixtures stay in memory."""
from collections import Counter
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import re
import sys

import compose_shared_c1_frame_unroll_1130 as C
import check_shinobi_shared_epoch_1130 as E
import profile_current_cpu_pages_1130 as Profile
from compose_shared_metasprite_loop_1129 import Memory

N,W,B,Shared=E.N,E.W,E.B,E.Shared
OWNERS=('SONIC','SHINOBI','PRINCE PERSIA','DONKEY KONG JR','BUB','EXCITEBIKE')
CONTROLS=('MARIO','BASS','MINI MARIO','BURNS','HULK HOGAN','FF FIGHTER')
EXPECTED={'SONIC':14,'SHINOBI':8,'PRINCE PERSIA':8,'DONKEY KONG JR':9,'BUB':7,'EXCITEBIKE':11}
CURRENT_PARENT='f74de388801d1f29021dfac1b99780ea2569e1eb20683ea70cc1d6bca2dfec17'


def current_parent(path):
    """Read exact study input, undoing only the separately owned Mike repair.

    This never changes the file. A complete image hash authenticates the
    recovered input; the byte position alone does not authorize another ROM.
    """
    raw=Path(path).read_bytes()
    if C.H(raw)==CURRENT_PARENT:return raw
    assert raw[805498]==0x24,'Not the current study input or Mike repair'
    original=bytearray(raw);original[805498]=0x26
    assert C.H(original)==CURRENT_PARENT,'Mike repair reversal did not recover exact f74'
    return bytes(original)


def flat_blocks(parent,image):
    counts=Counter();hist=Counter()
    for flags in range(256):
        for value in range(256):
            outs=[]
            for raw,new in((parent,False),(image,True)):
                m=Memory(65536);m[0x80C2:0x80C9]=C.MAP_C
                m[0x9000:0x9006]=bytes.fromhex('20c280eaeaea'if new else'8da17d8d1651')
                c=N.NesMPU(memory=m,pc=0x9000);c.a,c.x,c.y,c.p,c.sp=value,flags^255,value^85,flags,224
                m.watch=True;m.writes=[];finish(c,(0x9003 if new else 0x9006,224))
                outs.append(((c.a,c.x,c.y,c.p,c.sp),[(a,v)for a,v in m.writes if not 0x100<=a<0x200],c.processorCycles))
            assert outs[0][:2]==outs[1][:2]and outs[1][2]-outs[0][2]==12,(flags,value,'fixed MapC')
            counts['all_A_all_P_MapC']+=1
    for sp in(20,57,127,128,180,206,224,243):
        for flags in range(256):
            for values in((0,127,128),(1,254,255),(128,255,0),(255,0,127)):
                saves=[];restores=[]
                for raw,new in((parent,False),(image,True)):
                    m=Memory(65536);m[0xA000:0xC000]=raw[C.off(0xA000):C.off(0xA000)+8192]
                    m[0x100:0x200]=bytes(range(256));m[0x7da1]=3
                    for i,at in enumerate(C.SMC):m[at]=(flags+31*i)&255
                    c=N.NesMPU(memory=m,pc=C.HOT_START);c.a,c.x,c.y,c.p,c.sp=*values,flags,sp
                    m.watch=True;m.writes=[];finish(c,(0xA743,(sp-10)&255))
                    saves.append((c.a,c.p&0x7C,c.sp,bytes(m[0x100:0x200]),tuple(m.writes)))
                    assert c.x==(values[1]if new else 5)and c.y==(values[2]if new else 0x79)
                    m[0x100:0x200]=bytes(range(256));m.writes=[]
                    payload=bytes((17,29,37,53,71,3,values[2],values[1],values[0],flags,0xFF,0x5A))
                    for i,v in enumerate(payload,1):m[0x100+((sp+i)&255)]=v
                    c.pc,c.sp,c.a,c.x,c.y,c.p=(0xAB4F if new else 0xAB58),sp,91,73,39,flags
                    start=c.processorCycles;finish(c,(0x5B00,(sp+12)&255))
                    restores.append(((c.a,c.x,c.y,c.p,c.sp),[(a,v)for a,v in m.writes if not 0x100<=a<0x200],
                        bytes(m[0x101+c.sp:0x200]),c.processorCycles-start))
                assert saves[0]==saves[1],(sp,flags,values,'save bytes/order/live VID')
                assert restores[0][:3]==restores[1][:3],(sp,flags,values,'restore full AXYP/frame/order')
                hist[restores[0][3]-restores[1][3]]+=1;counts['all_P_eight_SP_four_AXY_stack_blocks']+=1
    return dict(passed=True,cases=dict(counts),all_saved_SMC_stack_slot_values_and_write_order_exact=True,
        fixed_MapC_full_AXYP_SP_and_port_order_exact=True,save_only_dead_X_Y_NZC_differ=True,
        restore_full_AXYP_SP_exact=True,restore_saved_cycles=dict(hist))


def ownership(parent,image):
    C.guards(parent);C.guards(image);assert C.inverse(image)==parent
    page=parent[C.off(0xA000):C.off(0xA000)+8192];near=[];coldnear=[];far=[];public=[];relative=[]
    for i in range(8190):
        pc=0xA000+i;dest=page[i+1]|page[i+2]<<8
        if page[i]in(0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0):
            target=pc+2+int.from_bytes(page[i+1:i+2],'little',signed=True)
            if C.HOT_START<=target<C.HOT_END and not C.HOT_START<=pc<C.HOT_END:relative.append((pc,target))
            if C.COLD_START<target<C.COLD_END and not C.COLD_START<=pc<C.COLD_END:relative.append((pc,target))
        if page[i]not in(0x20,0x4C):continue
        if C.HOT_START<=dest<C.HOT_END and not C.HOT_START<=pc<C.HOT_END:near.append((pc,dest))
        if C.COLD_START<dest<C.COLD_END and not C.COLD_START<=pc<C.COLD_END:coldnear.append((pc,dest))
    expected=[(0xA740,0xAAF7),(0xA78D,0xAB12),(0xA791,0xAB4F),(0xA87B,0xAB58)]
    expected.extend((pc,0xAAF7)for pc in range(0xAA88,0xAAF7,3)
                    if page[pc&8191:(pc&8191)+3]==bytes.fromhex('4cf7aa'))
    expected.append((0xB05D,0xAB4F));assert near==sorted(expected),(near,expected)
    assert coldnear==[(0xA72A,0xA90E),(0xAF9A,0xAA4B)],coldnear
    # Primary source explicitly publishes this exact Jay status-size cookie
    # at three physical locations. A72A is inside its16 data bytes.
    assert page[0x710:0x721]==bytes.fromhex('ad0260c910d008ad0b73691f0a0a601860')
    cookie_source=Path('tools/audit/compose_jay_status_size_publication_00bb_1116.py')
    source=cookie_source.read_text();literal=re.search(r"(?m)^COOKIE=bytes.fromhex\('([0-9a-f]+)'\)",source).group(1)
    assert bytes.fromhex(literal)==C.JAY_COOKIE and C.off(0xA728)==534328
    assert 'for at in(534328,774911,1429421)'in source
    for at in(534328,774911,1429421):assert parent[at:at+16]==image[at:at+16]==C.JAY_COOKIE
    # ABBB's apparent BCS AB68 is the Prince/Getsu cookie high-plane
    # pair B0/AB. The original eight-entry plane is still consumed by the
    # actual absolute-indexed AF15 reader; AB72's veneer tail jumps away
    # before the data island. No relative instruction enters either span.
    assert relative==[(0xABBB,0xAB68)],relative
    cookie_planes=bytes.fromhex('da9feac50381d878afabafa7b0ab88aa')
    assert page[0xBAF:0xBBF]==cookie_planes
    assert image[C.off(0xABAF):C.off(0xABBF)]==cookie_planes
    assert page[0xB72:0xB81]==bytes.fromhex('a9ba8d6c01a9b18d6d01a9db4c5a01')
    assert page[0xF15:0xF23]==bytes.fromhex('bdafab8508bdb7ab850938601860')
    plane_source=Path('tools/audit/check_sonic_seventh_cold_owner_1110.py')
    source=plane_source.read_text()
    assert 'extra = (far_tail + getsu_cookie + planes(desc) + old_cookie + planes(cookies)'in source
    assert 'cookies = (0xafda, 0xab9f, 0xafea, 0xa7c5, 0xb003, 0xab81, cookie_pc, 0xaa78)'in source
    for bank in range(128):
        data=parent[16+bank*8192:16+(bank+1)*8192]
        for i in range(8174):
            if data[i]==data[i+5]==data[i+10]==0xA9 and data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==193:
                dest=data[i+1]|data[i+6]<<8
                if C.COLD_START<dest<C.COLD_END or C.HOT_START<dest<C.HOT_END:far.append((bank,i,dest))
    assert not far,far
    hu=parent[C.off(0xA000,79):C.off(0xA000,79)+8192]
    for row in range(144):
        ix=hu[0x1975+row];dest=hu[0x18E5+row]|hu[0x1A05+ix]<<8
        if hu[0x1A33+ix]==193 and(C.COLD_START<dest<C.COLD_END or C.HOT_START<dest<C.HOT_END):public.append((row,dest))
    assert not public,public
    owned={at+j for at,old,new in C.edits()for j in range(len(old))}
    assert all(a==b or i in owned for i,(a,b)in enumerate(zip(parent,image)))
    newhot=C.hot()[0];transport=C.OLD_HOT[0xAB1D-C.HOT_START:0xAB49-C.HOT_START]
    assert newhot[0xAB23-C.HOT_START:0xAB4F-C.HOT_START]==transport
    return dict(passed=True,hot_direct_ingress=near,cold_raw_aliases=coldnear,
        preserved_Jay_cookie_false_JSR_A72A=True,Jay_cookie_primary_source=cookie_source.as_posix(),
        Jay_cookie_source_SHA256=C.H(cookie_source.read_bytes()),
        raw_relative_aliases=relative,preserved_cookie_high_plane_false_BCS_ABBB=True,
        cookie_plane_primary_source=plane_source.as_posix(),cookie_plane_source_SHA256=C.H(plane_source.read_bytes()),
        only_external_cold_code_jump_AF9A_retargeted=True,
        literal_far_private_interior=far,Hu144_private_interior=public,
        saved_SMC_index_table_and_carriers_cookies_exact=True,
        delivered44B_argument_result_operations_exact=True,
        foreign_X5_terminator_retained_by_scoped_shim=True,
        all_unowned_native_and_CHR_bytes_exact=True)


def point(c):
    return (c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1,c.pc)


def equal(a,b,name):
    E.equal(a,b,name)
    ports=lambda m:[(at,v)for at,v in m.writes if 0x4000<=at<=0x4017]
    assert ports(a)==ports(b),(name,'ordered APU/controller writes')


class Trace(E.Cold):
    def __init__(self,*,snapshots=None,cuts=None,cold=False):
        self.snapshots=snapshots;self.cuts=cuts;self.cold=cold
        self.count=Counter();self.maps=Counter();self.frames=[];self.minimum=255
        self.minimum_map_call_SP=255;self.minimum_map_callee_SP=255
    def run(self,c,stop):
        calls={C.cold()[1](pc)for pc in C.MAP_STORES}
        for _ in range(3000000):
            if(c.pc,c.sp)==stop:return
            m=c.memory;tag,pc=point(c);owner=m[0x6002]
            while self.frames and(c.pc,c.sp)==self.frames[-1]:self.frames.pop()
            if(tag,pc)==(193,C.HOT_START):
                self.count['frames']+=1
                frame=((m[0x101+c.sp]|m[0x102+c.sp]<<8)+1,c.sp+2)
                self.frames.append(frame)
                if self.snapshots is not None:
                    self.snapshots.setdefault((owner,m[0x16d],m[0x16c]),Shared.clone(c))
            if tag==193 and pc in calls:
                self.maps[pc]+=1;self.minimum_map_call_SP=min(self.minimum_map_call_SP,c.sp)
            if(tag,pc)==(254,0x80C2):self.minimum_map_callee_SP=min(self.minimum_map_callee_SP,c.sp)
            if(tag,pc)==(193,C.cold()[1](0xAA10))and m[pc]==0xD0 and not c.p&2:
                self.count['invalidator_page_cross']+=1
            if self.cuts is not None:
                hot=tag==193 and(C.HOT_START<=pc<C.HOT_END or 0xAA52<=pc<0xAA61)
                fixed=tag==254 and 0x80C2<=pc<0x80C9
                capture=hot or(self.cold and(tag==193 and pc in calls or fixed))or(fixed and self.frames)
                if capture:
                    if self.cold and fixed:
                        endpoint=((m[0x101+c.sp]|m[0x102+c.sp]<<8)+1,c.sp+2)
                    elif self.cold and tag==193 and pc in calls:endpoint=(pc+3,c.sp)
                    else:endpoint=self.frames[-1]if self.frames else stop
                    key=(owner,tag,pc,c.p&4,m[5]if self.cold else-1,
                         m[0x7da1]if fixed else-1,m.rawtags[2]if fixed else-1)
                    if key not in self.cuts or c.sp<self.cuts[key][0].sp:
                        assert len(self.cuts)<1400,len(self.cuts)
                        self.cuts[key]=(Shared.clone(c),endpoint)
            self.minimum=min(self.minimum,c.sp)
            assert c.sp>=0x7B,('Live stack overlaps resident SFC/SMC page1',point(c),c.sp)
            assert m[pc],('Actual C1 BRK',tag,hex(pc));c.step()
        raise AssertionError(('Actual C1 bound',point(c),stop))


def invoke(m,target,*,flags=0x31,a=83,x=71,y=109,cuts=None,cold=False):
    Shared.clear(m);m[0x16a]=a;m[0x16c:0x16e]=target.to_bytes(2,'little')
    c=N.NesMPU(memory=m,pc=0x15A);c.a,c.x,c.y,c.p,c.sp=193,x,y,flags,224
    c.stPushWord(0x5AFF);t=Trace(cuts=cuts,cold=cold);t.run(c,(0x5B00,224))
    return c,t


def cpu_pair(a,b,name):
    assert(a.a,a.x,a.y,a.p,a.sp,a.pc)==(b.a,b.x,b.y,b.p,b.sp,b.pc),(name,'AXYP/SP/PC')
    assert bytes(a.memory[0x101+a.sp:0x200])==bytes(b.memory[0x101+b.sp:0x200]),(name,'live stack')
    equal(a.memory,b.memory,name)


def finish(c,stop,bound=3000000):
    for _ in range(bound):
        if(c.pc,c.sp)==stop:return
        assert c.memory[c.pc],('C1 continuation BRK',point(c));c.step()
    raise AssertionError(('C1 continuation bound',point(c),stop))


def profiles(parent,image,*,cuts=None,names=None):
    rows=[];seeds={};snapshots={}
    for name in names or OWNERS+CONTROLS:
        models=[Profile.start(raw,name)for raw in(parent,image)];equal(*models,(name,'genuine menu/cold'))
        cycles=[0,0];counts=[Counter(),Counter()]
        for i,pad in enumerate((0,0,1,1,129,64,64,0)):
            for j,m in enumerate(models):
                Shared.clear(m)
                trace=Trace(snapshots=snapshots if j==0 and name in OWNERS else None,
                            cuts=cuts if j==1 and name in OWNERS else None)
                cycles[j]+=B.main_step(m,pad,trace)[0];counts[j].update(trace.count)
            equal(*models,(name,pad,i,'Main'))
        assert counts[0]==counts[1],(name,counts)
        saved=cycles[0]-cycles[1]
        if name in EXPECTED:assert saved==110*counts[0]['frames'],(name,cycles,counts)
        else:assert saved==0,(name,cycles,counts)
        seeds[name]=N.fork(models[0]);row=dict(name=name,updates=8,cycles=cycles,saved=saved,
            full_frames=counts[0]['frames'],saved_per_Main=saved/8)
        rows.append(row);print('C1_MAIN '+json.dumps(row),flush=True)
    return dict(passed=True,rows=rows,full_state_ordered_PPU_APU_exact=True),seeds,snapshots


def dispatch(snapshot,image,alter=lambda m:None,flags=None):
    c=Shared.clone(snapshot,image);m=c.memory;alter(m);Shared.clear(m)
    if flags is not None:c.p=flags
    stop=((m[0x101+c.sp]|m[0x102+c.sp]<<8)+1,c.sp+2)
    finish(c,stop)
    return c


def finite(parent,image,snapshot):
    cases=0;hist=Counter()
    # This inert public movement envelope keeps every selected-owner byte
    # and every status byte in the actual mapper/stack implementation.
    for owner in range(256):
        for flags in range(256):
            def alter(m):
                m[0x6002]=owner;m[0x16c]=0x8F;m[0x16d]=0xB0
                for bank in(2,3):m.ram[bank][0x1fe0:0x1ff0]=bytes(16)
            a=dispatch(snapshot,parent,alter,flags);b=dispatch(snapshot,image,alter,flags)
            cpu_pair(a,b,('all owner/P',owner,flags));hist[a.processorCycles-b.processorCycles]+=1;cases+=1
        if owner%32==31:print('C1_OWNER_DOMAIN '+str(owner+1),flush=True)
    return dict(passed=True,cases=cases,all256_owner_bytes_all256_P=True,
        inert_service_B08F_both_headers_invalid=True,full_AXYP_SP_live_stack_SMC_WRAM_mapping_PPU_APU_exact=True,
        saved_cycle_histogram=dict(hist))


def faults(parent,image,snapshots):
    rows=[]
    for key,snapshot in snapshots.items():
        owner,high,low=key
        if low not in(0x88,0x8C,0x8F,0xB3):continue
        tests=[('valid',lambda m:None),('zero_epoch',lambda m:m.__setitem__(14,0)),
            ('pause',lambda m:m.__setitem__(0x777,1)),('timer',lambda m:m.__setitem__(0x74a,1))]
        for bank in(2,3):
            for at in range(16):
                tests.append((f'header_{bank}_{at}',lambda m,b=bank,a=at:m.ram[b].__setitem__(0x1fe0+a,m.ram[b][0x1fe0+a]^1)))
        for name,alter in tests:
            a=dispatch(snapshot,parent,alter);b=dispatch(snapshot,image,alter)
            cpu_pair(a,b,(key,name));rows.append(dict(owner=owner,high=high,low=low,name=name))
    assert rows
    targets=Counter((r['owner'],r['high'],r['low'])for r in rows)
    return dict(passed=True,cases=len(rows),full_guards_and_public_results_exact=True,
        targets=[dict(owner=o,high=h,low=l,cases=n)for(o,h,l),n in sorted(targets.items())],
        fault_kinds=sorted(set(r['name']for r in rows)))


def foreign(parent,image,seeds,*,cuts=None):
    counts=Counter();hist=Counter()
    for name in CONTROLS:
        for target in(0xB0DA,0xB0E6):
            for flags in range(256):
                cpus=[]
                for j,raw in enumerate((parent,image)):
                    c=Shared.clone(N.NesMPU(memory=N.fork(seeds[name]),pc=0),raw)
                    c,t=invoke(c.memory,target,flags=flags,x=flags,y=flags^255,
                        cuts=cuts if j and flags in(0x30,0x31)else None)
                    cpus.append(c)
                cpu_pair(*cpus,('foreign',name,target,flags));counts[name]+=1
                hist[cpus[0].processorCycles-cpus[1].processorCycles]+=1
        print('C1_FOREIGN '+name,flush=True)
    return dict(passed=True,cases=dict(counts),all256_P_two_actual_UI_rows=True,
        explicit_X5_or_X4_native_forwarding_and_live_stack_exact=True,saved_cycle_histogram=dict(hist))


def public_rows(parent,image,identities=None):
    bundle=W.Symbols.bundle();rows=[]
    identities=identities or[(name,None)for name in OWNERS+('MINI MARIO',)]+[(None,42)]
    for name,rawowner in identities:
        if name:seed=Profile.start(parent,name);owner=seed[0x6002]
        else:
            seed=Shared.seed(parent,bundle,rawowner);invoke(seed,0xAE00);owner=rawowner
        cases=0
        for row in range(37):
            target=(0xAA88 if owner==36 else 0xB08C)+3*row
            for view in(2,3):
                for flags in(0x30,0x71):
                    cpus=[]
                    for raw in(parent,image):
                        m=Shared.clone(N.NesMPU(memory=N.fork(seed),pc=0),raw).memory
                        N.put(m,CurrentBankC=view,FamilyMainCommit=1,FrameCounter=7)
                        m.raw_page(2,view);m[0x1f9:0x1fb]=[0x52,0x83]
                        c,_=invoke(m,target,flags=flags,a=0,x=0,y=0);cpus.append(c)
                    cpu_pair(*cpus,('public row',owner,row,view,flags));cases+=1
        rows.append(dict(owner=owner,name=name,public_rows=37,cases=cases))
        print('C1_PUBLIC '+json.dumps(rows[-1]),flush=True)
    return dict(passed=True,rows=rows,cases=sum(r['cases']for r in rows),
        actual_37_rows_two_C_views_two_flags_exact=True,raw42_identity_unasserted=True,
        virtual37_not_conflated_with_real_MenuDone=True)


def cold(parent,image,*,cuts=None):
    bundle=W.Symbols.bundle();rows=[]
    # Genuine source Shinobi load, warm reentry and an early foreign rejection
    # cover admitted and rejected I=0 C-map windows without inventing IRQ cuts.
    for owner in(36,0):
        machines=[Shared.seed(raw,bundle,owner)for raw in(parent,image)]
        for phase in('cold','warm'):
            cpus=[];traces=[]
            for j,m in enumerate(machines):
                c,t=invoke(m,0xA87F,cuts=cuts if j else None,cold=True);cpus.append(c);traces.append(t)
            cpu_pair(*cpus,('Sh source cold',owner,phase))
            maps=sum(traces[1].maps.values());extra=cpus[1].processorCycles-cpus[0].processorCycles
            branch=traces[1].count['invalidator_page_cross']-traces[0].count['invalidator_page_cross']
            assert extra==12*maps+branch,(owner,phase,extra,maps,branch)
            rows.append(dict(owner=owner,phase=phase,map_calls=maps,mapping_extra_cycles=12*maps,
                branch_reflow_extra_cycles=branch,extra_cycles=extra,
                minimum_SP=min(t.minimum for t in traces),
                minimum_new_map_call_SP=traces[1].minimum_map_call_SP,
                minimum_new_map_callee_SP=traces[1].minimum_map_callee_SP))
    assert rows[0]['map_calls']==13 and rows[0]['extra_cycles']==157
    for owner in range(37,44):
        machines=[Shared.seed(raw,bundle,owner)for raw in(parent,image)]
        cpus=[invoke(m,0xAE00)[0]for m in machines]
        cpu_pair(*cpus,('Co37 genuine cold',owner));assert cpus[0].p&1
        rows.append(dict(owner=owner,phase='Co37_cold',cycles=[c.processorCycles for c in cpus]))
    return dict(passed=True,rows=rows,all_actual_decoded_buffers_PPU_staging_headers_exact=True,
        Sh_cold_13_maps_156_mapping_cycles_plus1_branch_cycle=True,rejected_cold_I0_map_windows_captured=cuts is not None)


def interrupts(parent,cuts):
    count=Counter();pending=Counter();windows=Counter();effects=Counter();minimum=255;masked=0
    def protected(c):
        m=c.memory
        return((c.pc,c.a,c.x,c.y,c.p&0xEF,c.sp),bytes(m[0x101+c.sp:0x200]),
               bytes(m[3:13]),bytes(m[0x15A:0x17B]),tuple(m.rawtags))
    def until(c,stop):
        nonlocal minimum
        for _ in range(400000):
            minimum=min(minimum,c.sp)
            assert c.sp>=0x7B,('ISR overlaps SFC/SMC page1',point(c),c.sp)
            if(c.pc,c.sp)==stop:return
            assert c.memory[c.pc],('C1 ISR BRK',point(c));c.step()
        raise AssertionError(('C1 ISR bound',point(c),stop))
    for key,(original,stop)in cuts.items():
        has_window=original.memory.rawtags[2]!=original.memory[0x7da1]
        if has_window:
            assert bytes(original.memory[original.pc:original.pc+3])in(bytes.fromhex('8d1651'),bytes.fromhex('8e1651'))
            if original.p&4:masked+=1
        for kind in('nmi','irq'):
            if kind=='irq'and original.p&4:continue
            windows[kind]+=int(has_window)
            c=Shared.clone(original);old=Shared.clone(original,parent);reference=Shared.clone(original)
            for z in(c,old,reference):N.put(z.memory,NmiDisable=255);Shared.clear(z.memory)
            before=protected(c);origin=c.pc,c.sp
            for z in(c,old):getattr(z,kind)();until(z,origin)
            assert protected(c)==protected(old),(kind,key,'parent ISR protected state')
            equal(c.memory,old.memory,(kind,key,'exact parent ISR application'))
            assert c.memory.writes==old.memory.writes and c.memory.ram_writes==old.memory.ram_writes,(kind,key,'exact parent ISR write order')
            expected=list(before)
            if tuple(c.memory.rawtags)!=before[4]:
                tags=list(before[4]);tags[2]=c.memory[0x7da1];expected[4]=tuple(tags)
                assert bytes(c.memory[c.pc:c.pc+3])in(bytes.fromhex('8d1651'),bytes.fromhex('8e1651')),(kind,key,'unexpected C-map reconciliation')
                pending[kind]+=1
            assert protected(c)==tuple(expected),(kind,key,'foreground regs/live stack/R0/SMC restore')
            # Only exact parent-matched ISR writes are admitted as external
            # audio/clock effects in the otherwise uninterrupted reference.
            for at in set(a for a,v in old.memory.writes):
                if at<0x800 and not 0x100<=at<0x200 or 0x5C00<=at<0x8000:
                    value=old.memory[at]
                    if reference.memory[at]!=value:reference.memory[at]=value;effects[kind,at]+=1
            for bank,offset,value in old.memory.ram_writes:
                reference.memory.ram[bank][offset]=value;effects[kind,0x10000+bank*8192+offset]+=1
            reference.memory.ppuctrl=c.memory.ppuctrl
            Shared.clear(c.memory);Shared.clear(reference.memory)
            finish(c,stop);finish(reference,stop);cpu_pair(c,reference,(kind,key,'complete current-frame/map continuation'))
            count[kind]+=1
    assert windows['nmi']and pending['nmi'],('Missing actual C-shadow/port NMI window',windows,pending)
    return dict(passed=True,cuts=len(cuts),vectors=dict(count),pending_C_port_reconciliations=dict(pending),
        pending_C_port_window_vectors=dict(windows),pending_windows_IRQ_masked_by_real_I=masked,
        IRQ_may_preserve_old_physical_C_until_foreground_port_store=True,
        minimum_injected_handler_SP=minimum,protected_page1_last_byte=0x17A,
        minimum_stack_pointer_bound=0x7B,live_page1_SMC_R0_AXYP_maps_exact=True,
        parent_matched_effects=[(k,hex(a),n)for(k,a),n in sorted(effects.items())],
        only_exact_parent_ISR_writes_carried_into_continuation=True,
        software_B_view='py65 RTI forces software B; all physical status bits remain exact')


def actual_UI_cold(parent,image):
    """Capture the added calls in real menu/Start construction, not a guessed SP."""
    original=N.NesMPU;calls={C.cold()[1](pc)for pc in C.MAP_STORES};cuts={};counts=Counter()
    call_min=255;callee_min=255
    class Observe(original):
        def step(self):
            nonlocal call_min,callee_min
            tag,pc=point(self);m=self.memory
            if tag==193 and pc in calls and bytes(m[pc:pc+3])==bytes.fromhex('20c280'):
                call_min=min(call_min,self.sp);counts[pc]+=1
                key=(36,tag,pc,self.p&4,m[5],m[0x7da1],m.rawtags[2])
                cuts.setdefault(key,(Shared.clone(self),(pc+3,self.sp)))
            if tag==254 and pc in(0x80C2,0x80C5,0x80C8):
                caller=(m[0x101+self.sp]|m[0x102+self.sp]<<8)+1
                if caller in{p+3 for p in calls}:
                    callee_min=min(callee_min,self.sp)
                    key=(36,tag,pc,self.p&4,m[5],m[0x7da1],m.rawtags[2])
                    cuts.setdefault(key,(Shared.clone(self),(caller,self.sp+2)))
            return super().step()
    with patch.object(N,'NesMPU',Observe):model=Profile.start(image,'SHINOBI')
    assert sum(counts.values())==13,(counts,call_min,callee_min)
    assert call_min-callee_min==2,(call_min,callee_min)
    irq=interrupts(parent,cuts)
    return dict(passed=True,actual_menu_Start=True,added_call_sites=dict(counts),added_calls=13,
        minimum_actual_added_call_SP=call_min,minimum_actual_added_callee_SP=callee_min,
        extra_hardware_stack_bytes=2,interrupts=irq)


def ISR_dead_inputs(parent,image):
    """Changed X/Y/NZC are dead even if an actual handler interrupts them.

    V/D/I are retained by the rewrite, so each is held fixed within its
    comparison group. No saved-status or private-RAM mismatch is masked.
    """
    rows=[]
    for name in OWNERS:
        model=Profile.start(image,name);snapshots={}
        B.main_step(model,0,Trace(snapshots=snapshots));original=next(iter(snapshots.values()))
        cases=0;lowest=255
        for kind in('nmi','irq'):
            for group in range(8):
                fixed=(group&1)<<6|(group&2)<<2|(group&4)
                if kind=='irq'and fixed&4:continue
                baseline=None
                for nzc in range(8):
                    for x,y in((original.x,original.y),(5,0x79),(255,0),(0,255)):
                        c=Shared.clone(original);m=c.memory;N.put(m,NmiDisable=255);Shared.clear(m)
                        c.p=0x30|fixed|(nzc&1)|(nzc&2)|((nzc&4)<<5);c.x=x;c.y=y
                        point0=c.pc,c.sp;getattr(c,kind)()
                        for _ in range(400000):
                            lowest=min(lowest,c.sp);assert c.sp>=0x7B
                            if(c.pc,c.sp)==point0:break
                            assert m[c.pc],('ISR domain BRK',name,point(c));c.step()
                        else:raise AssertionError('ISR input domain bound')
                        if baseline is None:baseline=c
                        else:
                            equal(baseline.memory,m,(name,kind,group,nzc,x,y,'dead input independence'))
                            io=lambda z:[(a,v)for a,v in z.writes if 0x2000<=a<0x6000]
                            assert io(baseline.memory)==io(m),(name,kind,group,nzc,'ordered ports')
                        cases+=1
        rows.append(dict(name=name,cases=cases,minimum_handler_SP=lowest))
        print('C1_ISR_INPUTS '+json.dumps(rows[-1]),flush=True)
    return dict(passed=True,rows=rows,cases=sum(r['cases']for r in rows),
        all_NZC_and_four_XY_patterns_at_both_V_D_I_values=True,
        no_private_scratch_or_saved_status_normalization=True)


STAGES=('ownership','blocks','finite','foreign','public','raw42','ISR','UIcold','ISRdomain','controls')


def aggregate(parent,completed):
    image=C.compose(parent);assert C.inverse(image)==parent
    assert set(completed)==set(STAGES),(set(completed),STAGES)
    for stage,record in completed.items():
        assert record['passed']and record['source_CPU_only']and not record['Mesen']
        assert(record['parent_SHA256'],record['candidate_SHA256'])==(C.H(parent),C.H(image)),stage
    assert completed['finite']['finite']['cases']==65536
    assert completed['blocks']['blocks']['cases']==dict(all_A_all_P_MapC=65536,all_P_eight_SP_four_AXY_stack_blocks=8192)
    assert sum(completed['foreign']['foreign']['cases'].values())==3072
    assert completed['public']['public']['cases']==1184
    assert completed['raw42']['raw42']['cases']==14
    assert completed['ISR']['faults']['cases']==540
    assert completed['ISR']['interrupts']['passed']and completed['UIcold']['actual_UI_cold']['interrupts']['passed']
    assert completed['ISRdomain']['ISR_dead_inputs']['cases']==2304
    proof=dict(passed=True,source_CPU_only=True,Mesen=False,installed=False,outputs=0,
        parent_SHA256=C.H(parent),candidate_SHA256=C.H(image),layout=C.proof(),
        scope='Native65 cold/frame envelopes and six native65 JMP operands only; all headers/auth operations, saved SMC order,44B argument/result operations, assets, CHR, cookies and unowned bytes retained.',
        completed_stages={stage:{k:v for k,v in record.items()if k not in('layout','parent_SHA256','candidate_SHA256','passed','source_CPU_only','Mesen','outputs')}for stage,record in completed.items()},
        independent_bounded_stages_reused_without_repeating_completed_CPU_matrices=True)
    from inspect import getsourcefile
    paths=(Path(__file__),Path(C.__file__),Path(C.Asm.__file__),Path(E.__file__),Path(Profile.__file__),
        Path(Shared.__file__),Path(getsourcefile(N.NesMPU)),Path(N.__file__),
        Path(W.__file__),Path(B.__file__),Path(E.R.__file__),Path(Profile.O.__file__),Path(Profile.Current.__file__),
        Path(getsourcefile(__import__('py65.devices.mpu6502',fromlist=['MPU']).MPU)),
        Path('tools/audit/arthur_cache_host_controls_v1.py'),Path('tools/audit/check_ff_white_mushroom_current_1110.py'),
        Path('tools/reference/shinobi_resident_loader_1101_v1.inc'),
        Path('tools/reference/excitebike_resident_dispatch_1101_v1.inc'),
        Path('tools/audit/compose_shared_argument_transport_1130.py'),
        Path('tools/audit/check_sonic_seventh_cold_owner_1110.py'),
        Path('tools/audit/compose_jay_status_size_publication_00bb_1116.py'))
    proof['bindings']={str(p.resolve()).replace('\\','/'):C.H(p.read_bytes())for p in paths}
    proof['symbol_snapshot_ROM_SHA256']=C.H(W.Symbols.bundle()['raw'])
    proof['symbols']='Old symbols are address hints; executed physical tags/PCs and exact current byte preimages are authoritative.'
    # The study began on b96. Prove the delivered native4 renderer commutes
    # without writing or recovering a historical ROM file.
    if C.H(parent)=='f74de388801d1f29021dfac1b99780ea2569e1eb20683ea70cc1d6bca2dfec17':
        import compose_shared_pointer_delta_1130 as Pointer
        base=Pointer.inverse(parent);assert C.H(base)==C.PARENT
        base_image=C.compose(base)
        assert Pointer.compose(base_image,fast=True)==image and Pointer.inverse(image)==base_image
        proof['b96_commutation']=dict(parent_SHA256=C.H(base),candidate_SHA256=C.H(base_image),both_orders_and_inverse_exact=True)
        proof['bindings'][str(Path(Pointer.__file__).resolve()).replace('\\','/')]=C.H(Path(Pointer.__file__).read_bytes())
    return image,proof


def qualify(parent,stage='all',completed=None):
    """Return(image,proof); stage calls fit bounded runs, completed binds their in-memory results."""
    if completed is not None:return aggregate(parent,completed)
    if stage=='all':return aggregate(parent,{part:qualify(parent,part)[1]for part in STAGES})
    image=C.compose(parent);assert C.inverse(image)==parent
    result=dict(passed=True,source_CPU_only=True,Mesen=False,outputs=0,
        parent_SHA256=C.H(parent),candidate_SHA256=C.H(image),layout=C.proof())
    if stage=='main':
        result['Main'],_,_=profiles(parent,image)
    elif stage=='controls':result['controls'],_,_=profiles(parent,image,names=CONTROLS)
    elif stage=='cold':result['cold']=cold(parent,image)
    elif stage=='raw42':result['raw42']=E.raw42(parent,image)
    elif stage=='finite':
        # Capture genuine Sonic pre-dispatch frames with their real lower
        # Main stack/root and current physical kernel buffers.
        models=[Profile.start(parent,'SONIC')];snaps={}
        B.main_step(models[0],0,Trace(snapshots=snaps))
        snapshot=next(iter(snaps.values()))
        result['finite']=finite(parent,image,snapshot)
    elif stage=='blocks':result['blocks']=flat_blocks(parent,image)
    elif stage=='ownership':result['ownership']=ownership(parent,image)
    elif stage=='foreign':
        seeds={name:Profile.start(parent,name)for name in CONTROLS}
        result['foreign']=foreign(parent,image,seeds)
    elif stage=='public':result['public']=public_rows(parent,image)
    elif stage=='publicMini':result['public']=public_rows(parent,image,identities=[('MINI MARIO',None)])
    elif stage=='UIcold':result['actual_UI_cold']=actual_UI_cold(parent,image)
    elif stage=='ISRdomain':result['ISR_dead_inputs']=ISR_dead_inputs(parent,image)
    elif stage=='ISR':
        cuts={}
        result['Main'],_,snapshots=profiles(parent,image,cuts=cuts,names=OWNERS)
        result['faults']=faults(parent,image,snapshots)
        result['cold']=cold(parent,image,cuts=cuts)
        print('C1_ISR_BEGIN '+str(len(cuts)),flush=True)
        result['interrupts']=interrupts(parent,cuts)
    else:raise ValueError(stage)
    return image,result


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stage',choices=('all','main','controls','cold','raw42','finite','blocks','ownership','foreign','public','publicMini','UIcold','ISRdomain','ISR'),default='main')
    ap.add_argument('--completed-stdin',action='store_true',help='Aggregate explicit completed stage objects from one JSON stdin line')
    ap.add_argument('--receipt',type=Path,help='Only one final aggregate receipt; never a ROM copy')
    args=ap.parse_args()
    raw=current_parent('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
    _,proof=qualify(raw,args.stage,completed=json.loads(sys.stdin.readline())if args.completed_stdin else None)
    if args.receipt:
        assert args.completed_stdin or args.stage=='all','Only the complete aggregate may be persisted'
        import build_storage_guard_v1 as Storage
        inventory=Storage.preflight(private_root=args.receipt.parent,reserved_files=1,reserved_bytes=131072,fresh=True)
        assert not args.receipt.exists();args.receipt.parent.mkdir(parents=True,exist_ok=True)
        proof['outputs']=1;proof['storage_before_receipt']=inventory
        args.receipt.write_text(json.dumps(proof,indent=2)+'\n')
        print('C1_FINAL_JSON '+json.dumps(dict(passed=True,parent=proof['parent_SHA256'],candidate=proof['candidate_SHA256'],
            receipt=str(args.receipt),receipt_SHA256=C.H(args.receipt.read_bytes()),bindings=proof['bindings'])),flush=True)
    else:print('C1_STAGE_JSON '+json.dumps(proof,separators=(',',':')),flush=True)
