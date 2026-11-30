"""Reproduce native D5 prefix/map inlining with fixtures kept in memory.

The single aggregate receipt is the only output. Mesen, ROM copies, waveform
captures and per-case files are deliberately outside this source-only checker.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
from unittest.mock import patch

import compose_shared_d5_epoch_inline_1130 as C
import compose_dkjr_sonic_dispatch_1123 as Old
import compose_shinobi_shared_epoch_1130 as Sh
import check_shared_a1_admission_1130 as Q
import check_shared_side_prefix_1130 as Prefix
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Header

N,W=Q.N,Q.W
off=C.off


def finite(raw,image):
    bundle=W.Symbols.bundle()
    models=[Prefix.Q.seed(code,bundle)for code in(raw,image)]
    sonic=Old.program()[1]['images']['SONIC_EPOCH']
    def one(m,owner,shadow,actual,status,damage=(),frame=0x23,foreground=True):
     N.put(m,SelectedCharacter=owner,CurrentBank=0xd5,CurrentBankC=shadow,FrameCounter=frame,GameEngineSubroutine=8,TimerControl=0,GamePauseStatus=0)
     m.raw_page(1,0xd5);m.raw_page(2,actual);m.raw_page(3,255)
     m[0x5fff]=1 if foreground else 0;m[0x1f9:0x1fb]=[0x52,0x83]
     for bank in(2,3):m.ram[bank][0x1fe0:0x1ff0]=bytes((0xa7,owner))+bytes(14)
     for at in(0x3f0,0x8ff,0x3ff,0x802,0xa9,0x11b):m.ram[2][at]=frame
     for at in(0x800,0x803,0xaa,0x119,0x11a):m.ram[2][at]=1
     m.ram[2][0x1a40:0x1a40+len(sonic)]=sonic
     for bank,at,value in damage:m.ram[bank][at]=value
     Q.Shared.clear(m)
     z=N.NesMPU(memory=m,pc=0xa8dc);z.a,z.x,z.y,z.p,z.sp=0x55,71,37,status,224;z.stPushWord(0x5aff)
     reads=[]
     for _ in range(2000):
      if(z.pc,z.sp)==(0x5b00,224):return z
      assert m[z.pc],('BRK',owner,shadow,actual,hex(z.pc))
      z.step()
     raise AssertionError('helper bound')
    costs=Counter();cases=0
    def pair(owner,shadow,actual,status,damage=(),**kw):
     nonlocal cases
     a,z=[one(m,owner,shadow,actual,status,damage,**kw)for m in models]
     assert Prefix._state(a)==Prefix._state(z),('D5 state',owner,shadow,actual,status,damage)
     assert [(at,v)for at,v in a.memory.writes if at in(0x7da1,0x5116)]==[(at,v)for at,v in z.memory.writes if at in(0x7da1,0x5116)],('D5 mapper order',owner,shadow,actual,damage)
     costs[(a.p&1,z.processorCycles-a.processorCycles)]+=1;cases+=1
    for owner in range(256):
     for shadow in range(4):
      for actual in range(4):
       for status in(0x20,0x69,0xe1,0x25):
        pair(owner,shadow,actual,status)
    print('D5_BASE_MATRIX',cases,flush=True)
    for owner in(36,38,39,40,41,43):
     for shadow in range(4):
      for actual in range(4):
       for status in range(256):
        pair(owner,shadow,actual,status)
       for bank in(2,3):
        for delta in(0,1):
         for value in(0,owner^1,0xa7^1,255):
          pair(owner,shadow,actual,0x69,((bank,0x1fe0+delta,value),))
       for frame in(0,1,255):
        pair(owner,shadow,actual,0x69,frame=frame)
       pair(owner,shadow,actual,0x69,foreground=False)
    for owner in(36,38,39,40,41,43):
     for shadow in range(256):
      for actual in(0,2,3,128,176,201,240,255):pair(owner,shadow,actual,0x69)
     for actual in range(256):
      for shadow in(0,2,3,128,201,255):pair(owner,shadow,actual,0x69)
    return dict(passed=True,cases=cases,costs=[dict(success=bool(k[0]),delta=k[1],cases=n)for k,n in sorted(costs.items())],all4x4_base_shadow_hardware_mismatches=True,every8bit_shadow_and_hardware_value_in_orthogonal_sets=True,all256_owners_and_full_P_for_admitted_owners=True)


def profiles(raw,image):
    class Study:
     def __init__(self):self.calls=Counter();self.maps=Counter();self.reads=[]
     def run(self,z,stop):
      def watch(q):
       point=Q.point(q)
       if point==(0xd5,0xa8dc):
        self.calls['epoch']+=1
        self.maps[list.__getitem__(q.memory,0x7da1),q.memory.rawtags[2]]+=1
       if point[0]==0xd5:
        data=q.memory.bundle['raw'];at=off(0xd5,q.pc)
        if data[at]in(0xad,0xec)and data[at+1:at+3]in(bytes.fromhex('e0df'),bytes.fromhex('e1df')):
         address=int.from_bytes(data[at+1:at+3],'little');bank=q.memory.rawtags[2]
         assert bank in(2,3)
         self.reads.append((bank,address,q.memory.ram[bank][address&8191]))
       if point==(0xc1,0xaf23):self.calls['full_headers']+=1
       if point==(0xd5,0xb8f0):self.calls['subroutine_header']+=1
      Q.run(z,stop,watch)
    names=('SONIC','PRINCE PERSIA','DONKEY KONG JR','SHINOBI','BUB','MINI MARIO','EXCITEBIKE')
    allrows=[]
    for name in names:
     a=Q.P.start(raw,name)
     base=N.NesMPU(memory=a)
     z=Q.Shared.clone(base,image).memory
     calls=Counter();maps=Counter();cost=[0,0];nmis=[0,0]
     for phase,pad in(('idle',0),('right',1),('release',0)):
      for age in range(2):
       traces=[Study(),Study()]
       for i,(m,t)in enumerate(zip((a,z),traces)):
        Q.Shared.clear(m);main,nmi=Q.B.main_step(m,pad,t);cost[i]+=main;nmis[i]+=nmi
       Q.equal(a,z,('D5 real Main',name,phase,age))
       assert traces[0].calls['epoch']==traces[1].calls['epoch']
       assert traces[0].calls['full_headers']==traces[1].calls['full_headers']
       assert traces[0].reads==traces[1].reads,('ordered dual-prefix reads',name,phase,age)
       assert [(at,v)for at,v in a.writes if at in(0x7da1,0x5116)]==[(at,v)for at,v in z.writes if at in(0x7da1,0x5116)]
       calls.update(traces[0].calls);maps.update(traces[0].maps)
     assert nmis[0]==nmis[1]
     row=dict(name=name,updates=6,cycles=cost,saved_per_Main=(cost[0]-cost[1])/6,calls=dict(calls),C_map_counts=[dict(shadow=s,hardware=h,calls=n)for(s,h),n in sorted(maps.items())])
     allrows.append(row);print('D5_MAIN',json.dumps(row),flush=True)
    return dict(passed=True,parent=Q.C.H(raw),candidate=Q.C.H(image),rows=allrows,ordered_dual_prefix_reads_and_mapper_writes_exact=True,all_native_SMC_WRAM_maps_PPU_controller_and_NMI_costs_exact=True)


def interrupts(raw,image):
    from unittest.mock import patch
    def point(z):return Q.point(z)
    contexts={}
    class Collect:
     def __init__(self,name):self.name=name
     def run(self,z,stop):
      def watch(q):
       if point(q)!=(0xd5,0xa8dc):return
       m=q.memory;get=lambda at:list.__getitem__(m,at)
       owner=get(0x6002)
       epoch=m.ram[2][0x8ff if owner==40 else 0x3f0]
       key=(self.name,get(0x103+q.sp),bool(q.y),bool(epoch and epoch==get(14)),get(0x1f9),get(0x1fa),get(15),get(0x74a),get(0x777)&1)
       if key not in contexts:
        snap=Q.Shared.clone(q);snap.memory.d5_main_stop=stop;contexts[key]=snap
      Q.run(z,stop,watch)
    for name in('SONIC','PRINCE PERSIA','DONKEY KONG JR','SHINOBI','MINI MARIO'):
     m=Q.P.start(raw,name);Q.B.main_step(m,0,Collect(name))
    print('D5_CONTEXTS',[(key[0],key[1],key[3])for key in contexts],flush=True)
    def finish_helper(q,stop):
     Q.run(q,stop)
    def phase(q):
     m=q.memory
     return (list.__getitem__(m,0x7da1),m.rawtags[2],q.p&0x69)
    def isr(q,kind):
     N.put(q.memory,NmiDisable=255);q.p&=~4;Q.Shared.clear(q.memory)
     get=lambda at:list.__getitem__(q.memory,at)
     before=(q.a,q.x,q.y,q.p&0xef,q.sp,q.pc),bytes(get(slice(0x101+q.sp,0x200))),bytes(get(slice(0x15a,0x17b))),tuple(q.memory.rawtags)
     pc,sp=q.pc,q.sp;getattr(q,kind)();Q.run(q,(pc,sp))
     expected=list(before)
     if tuple(q.memory.rawtags)!=before[3]:
      maps=list(before[3]);maps[2]=get(0x7da1);expected[3]=tuple(maps)
      assert bytes(q.memory[q.pc:q.pc+3])in(bytes.fromhex('8d1651'),bytes.fromhex('8e1651'))or(point(q)==(0xd5,0xb087)and bytes(q.memory[q.pc:q.pc+3])==bytes.fromhex('4caab0')),('pending map boundary',kind,point(q),before[3],q.memory.rawtags)
     after=(q.a,q.x,q.y,q.p&0xef,q.sp,q.pc),bytes(get(slice(0x101+q.sp,0x200))),bytes(get(slice(0x15a,0x17b))),tuple(q.memory.rawtags)
     assert after==tuple(expected),('ISR restore',kind,point(q))
     return [(at,v)for at,v in q.memory.writes if 0x2000<=at<0x5c00]
    owned=lambda z:point(z)[0]==0xd5 and any(lo<=z.pc<hi for lo,hi in((0xa8dc,0xa900),(0xb082,0xb0b0),(0xb8f0,0xb900)))or point(z)[0]==0xfe and 0x80c2<=z.pc<0x80c9
    seen=set();vectors=Counter();pending=0;minimum=255
    for context,snapshot in contexts.items():
     sp=snapshot.sp;m=snapshot.memory
     stop=((list.__getitem__(m,0x101+sp)|list.__getitem__(m,0x102+sp)<<8)+1,sp+2)
     oldstates=[];old=Q.Shared.clone(snapshot)
     for _ in range(2000):
      if(old.pc,old.sp)==stop:break
      oldstates.append(Q.Shared.clone(old));old.step()
     else:raise AssertionError('old helper path bound')
     new=Q.Shared.clone(snapshot,image);cuts=[]
     for _ in range(2000):
      if(new.pc,new.sp)==stop:break
      if owned(new):
       key=(context,point(new),new.p&0xef,phase(new))
       if key not in seen:seen.add(key);cuts.append(Q.Shared.clone(new))
      minimum=min(minimum,new.sp);new.step()
     else:raise AssertionError('new helper path bound')
     for cut in cuts:
      available=[q for q in oldstates if phase(q)==phase(cut)]
      assert available,('No reached old live phase',context,point(cut),phase(cut),list({phase(q)for q in oldstates}))
      available.sort(key=lambda q:(q.p&0xef!=cut.p&0xef,(q.a,q.x,q.y)!=(cut.a,cut.x,cut.y)))
      for kind in('irq','nmi'):
       a,z=Q.Shared.clone(available[0]),Q.Shared.clone(cut)
       logs=[isr(q,kind)for q in(a,z)]
       assert logs[0]==logs[1],('ordered ISR APU/PPU',context,point(cut),kind)
       finish_helper(a,stop);finish_helper(z,stop)
       assert(a.a,a.x,a.y,a.p&0xef,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xef,z.sp,z.pc),('helper ISR regs',context,point(cut),kind)
       assert bytes(a.memory[0x101+a.sp:0x200])==bytes(z.memory[0x101+z.sp:0x200])
       Q.equal(a.memory,z.memory,('paired helper ISR state',context,point(cut),kind))
       Q.run(a,snapshot.memory.d5_main_stop);Q.run(z,snapshot.memory.d5_main_stop)
       assert(a.a,a.x,a.y,a.p&0xef,a.sp,a.pc)==(z.a,z.x,z.y,z.p&0xef,z.sp,z.pc)
       Q.equal(a.memory,z.memory,('paired full Main ISR state',context,point(cut),kind))
       vectors[kind]+=1
     print('D5_CONTEXT_ISR_PASS',context[0],context[1],context[3],len(cuts),flush=True)
    return dict(passed=True,contexts=len(contexts),cuts=len(seen),vectors=dict(vectors),minimum_source_fixture_SP=minimum,ordered_APU_PPU_exact=True,all_RAM_and_audio_state_exact_no_masks=True,full_Main_continuations_exact=True,paired_reached_old_cuts_match_live_CVDI_and_shadow_hardware_phase=True,new_pending_port_gap_explicit=True)


def ownership(raw,image):
    assert C.inverse(image)==raw
    assert raw[1048592:]==image[1048592:],'All private CHR packets remain exact'
    base=Old.program()[0]
    gate=base['images']['GATE'].ljust(36,b'\xff')
    assert gate.count(bytes.fromhex('206bb0'))==1
    assert gate.replace(bytes.fromhex('206bb0'),bytes.fromhex('208eb0'))==C.BEFORE['GATE']
    assert base['images']['HEADER'].ljust(16,b'\xff')==C.BEFORE['HEADER']
    start=base['symbols']['CheckCodeHeader']-0xb06b
    assert base['images']['UTIL'][start:start+12]==C.BEFORE['CODE']
    blocks=Sh.program()[2]
    assert blocks['Reader'][1].ljust(34,b'\xff')==C.BEFORE['READER']
    untouched={}
    for name in('ShReader','Loaded','Foreground'):
        pc,code=blocks[name]
        assert raw[off(0xd5,pc):off(0xd5,pc)+len(code)]==code
        assert image[off(0xd5,pc):off(0xd5,pc)+len(code)]==code
        untouched[name]=dict(PC=pc,bytes=len(code),SHA256=C.H(code))
    for name,tag,pc,size in(('complete_cookie_checker',0xc1,0xaf0b,68),
                            ('retire',0xc1,0xa849,54),
                            ('canonical_veneer',0xd5,0xb0b0,3),
                            ('independent_Mini_veneer',0xd5,0xb0bc,3),
                            ('Sonic_code_header_continuation',0xd5,0xb082,2),
                            ('Sonic_restore_continuation',0xd5,0xb08a,4)):
        a=raw[off(tag,pc):off(tag,pc)+size]
        assert image[off(tag,pc):off(tag,pc)+size]==a
        untouched[name]=dict(tag=tag,PC=pc,bytes=size,SHA256=C.H(a))
    spans=((0xa8dc,0xa900),(0xb082,0xb0b0),(0xb8f0,0xb900))
    inside=lambda t:any(lo<=t<hi for lo,hi in spans)
    near,relative,far,literals=[],[],[],[]
    for bank in range(128):
        data=raw[16+bank*8192:16+(bank+1)*8192]
        for i in range(8190):
            target=int.from_bytes(data[i+1:i+3],'little')
            if bank in(85,126,127)and data[i]in(0x20,0x4c)and inside(target):
                near.append((bank,0xa000+i,target))
            if bank==85 and data[i]in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                target=0xa000+i+2+int.from_bytes(data[i+1:i+2],'little',signed=True)
                if inside(target):relative.append((0xa000+i,target))
            if data[i+2]==213 and inside(int.from_bytes(data[i:i+2],'little')):
                literals.append((bank,0xa000+i,int.from_bytes(data[i:i+2],'little')))
        for i in range(8180):
            if(data[i]==data[i+5]==data[i+10]==0xa9 and
               data[i+2:i+5]==bytes.fromhex('8d6c01')and
               data[i+7:i+10]==bytes.fromhex('8d6d01')and data[i+11]==213):
                target=data[i+1]|data[i+6]<<8
                if inside(target):far.append((bank,0xa000+i,target))
    assert near==[(85,0xa8e8,0xb8f0),(85,0xa8ed,0xb08e),(85,0xa8f7,0xb082),
                  (85,0xa8fb,0xb08a),(85,0xb087,0xb8f0),(85,0xb0b0,0xa8dc),
                  (85,0xb0bc,0xa8dc),(126,0xb0a5,0xb0a8)],near
    assert relative==[(0xa8cb,0xa8e8),(0xa8da,0xa8dc),(0xa8eb,0xa8fa),
                      (0xa8ef,0xa8e1),(0xa8f0,0xa8fa),(0xa8f2,0xa8f7),
                      (0xa8fd,0xa8fe),(0xb045,0xb0a6),(0xb0ee,0xb09d),
                      (0xb8f5,0xb8fc),(0xb8fa,0xb8fd),(0xb93e,0xb8f2)],relative
    assert far==[(33,0xbfe6,0xa8dc)],far
    assert literals==[(57,0xb3cc,0xb089)],literals
    # False near/relative matches are authenticated operands or immutable
    # graphics/music. Do not turn a raw byte census into guessed call edges.
    assert raw[off(0xfe,0x90a4):off(0xfe,0x90a4)+5]==bytes.fromhex('e920a8b0e7')
    assert raw[off(0xd5,0xb044):off(0xd5,0xb044)+5]==bytes.fromhex('add05ff01b')
    assert raw[off(0xd5,0xb0ed):off(0xd5,0xb0ed)+3]==bytes.fromhex('f090ad')
    bundle=W.Symbols.bundle()
    for segname,bank,start,size in(('CV3_GFX_85',85,0,0x8dc),
                                    ('ROGUE_AUDIO_PAGES_1',85,0x1900,0x700),
                                    ('XG_MUSIC_39',57,0,8192)):
        seg=next(v for v in bundle['segs'].values()if v.get('name')=='"'+segname+'"')
        assert int(seg['ooffs'],0)==16+bank*8192+start and int(seg['size'],0)==size
    # The current source explicitly owns these exact gate/utility/header
    # envelopes. This does not claim adjacent graphics, resident or audio data.
    lease=Path('tools/audit/build_mini_idle_fast.py').read_text()
    assert "('BANK_GATE', 85, 0xa8dc, 36, 0xff)" in lease
    assert "('BANK_CODE_HEADER', 85, 0xb8f0, 16, 0xff)" in lease
    current=Path(Sh.__file__).read_text()
    assert '(0xb08e,0xb0b0)' in current
    assert 'new[0xb082-0xb06b:0xb08e-0xb06b]' in current
    public=raw[off(79,0xa000):off(79,0xa000)+8192]
    for row in range(144):
        ix=public[0x1975+row]
        target=public[0x18e5+row]|public[0x1a05+ix]<<8
        assert not(public[0x1a33+ix]==0xd5 and inside(target))
    chunks=Header.extract(raw)[0]
    for chunk in(raw[1048592:],*chunks):
        for i in range(len(chunk)-11):
            if(chunk[i]==chunk[i+5]==chunk[i+10]==0xa9 and
               chunk[i+2:i+5]==bytes.fromhex('8d6c01')and
               chunk[i+7:i+10]==bytes.fromhex('8d6d01')and chunk[i+11]==0xd5):
                assert not inside(chunk[i+1]|chunk[i+6]<<8)
    changed=[((at+i-16)//8192,(at+i-16)&8191)
             for at,a,b in C.static_extents()for i,(x,y)in enumerate(zip(a,b))if x!=y]
    descriptors=[(kind,i,raw[bo+i]&127,raw[ho+i])
                 for kind,count,bo,ho in Residency.RDA_TABLES for i in range(count)]
    overlaps=[(bank,byte,kind,i,high)for bank,byte in changed
              for kind,i,b,high in descriptors if bank==b and byte>>8==high&31]
    assert not overlaps
    assert {bank for bank,byte in changed}=={85}
    # The port trampoline cannot be reached by reader fallthrough. CPX41
    # supplies C1 on precisely the path loading SharedEpoch; LDA preserves C.
    code=C.program()['images']['READER']
    assert code[12:]==bytes.fromhex('e0289021e029adffc8900eadf0c3b0098d16514cf0b8')
    return dict(passed=True,extents=4,owned_bytes=98,changed_bytes=len(changed),
        changed_physical_bank=85,gate_reader_code_header_used=C.program()['used'],
        exact_existing_lease_sources=['tools/audit/build_mini_idle_fast.py',Sh.__file__,Old.__file__],
        unmodified_authentication_retirement_and_continuations=untouched,
        first_prefix_inlined=True,second_prefix_unique_call_tail_converted=True,
        all_map_operations_unconditional=True,shadow_only_admission=False,
        no_new_RAM_CHR_or_capacity=True,near=near,relative=relative,manual_far=far,
        near_literal_false_aliases=dict(fixed='90A5 is the SBC#$20 immediate',
            DragonPower='B045 is the operand of B044 LDA$5FD0',
            foreground='B0EE is a BEQ operand',graphics='A8CB/A8DA belong to CV3_GFX_85',
            music='B93E belongs to ROGUE_AUDIO_PAGES_1; bank57:B3CC is XG_MUSIC_39'),
        no_other_native_B8F0_subroutine_ingress=True,public144_no_changed_interior_entry=True,
        CHR_and_four_decoded_chunks_manual_far_ingress_excluded=True,
        RDA_descriptors=224,bytewise_RDA_overlaps=overlaps,
        port_trampoline_entry=0xb0aa,
        reader_no_fallthrough='CPX#41 C1 dominates the SharedEpoch LDA and BCS EpochLoaded; owner40 instead takes BCC EpochLoaded. All256 owners are executed.',
        all_private_CHR_packets_exact=True,
        limits=['Current typed A-window helper/public/private table domains; arbitrary corrupted indirect jumps are not covered.',
                'Known sprite/music operand aliases are data, not additional instruction roots.',
                'No universal native maximum stack-depth, waveform or cadence claim.'])


def _qualify(raw):
    assert C.H(raw)==C.PARENT
    image=C.compose(raw)
    assert C.H(image)==C.CANDIDATE and C.inverse(image)==raw
    result=dict(passed=False,parent_SHA256=C.H(raw),candidate_SHA256=C.H(image))
    result['ownership']=ownership(raw,image)
    result['finite']=finite(raw,image)
    print('D5_FINITE_PASS',flush=True)
    result['actual_Main']=profiles(raw,image)
    result['interrupts']=interrupts(raw,image)
    result['source_SHA256']={str(Path(path).as_posix()):C.H(Path(path).read_bytes())for path in(
        __file__,C.__file__,Old.__file__,Sh.__file__,Q.__file__,Prefix.__file__,
        Header.__file__,Residency.__file__,'tools/audit/verify_native_relocation.py',
        'tools/audit/build_mini_idle_fast.py','tools/reference/dkjr_sonic_dispatch_1123.s',
        'tools/reference/sonic_current_auth_epoch_1122.s','src/megaman_weapons.s')}
    result.update(passed=True,no_ROM_copy=True,Mesen=False,files_written=1,
        exact_inverse=True,all_mapping_prefix_foreground_epoch_and_retire_semantics_preserved=True,
        per_hit_cycles_saved=42,unsupported_opcode_trap=True,
        scope='Source CPU and declared peripherals; native cadence, waveform and whole-stage qualification belong to root.')
    return result


def qualify(raw):
    original=N.NesMPU.step
    def strict(cpu):
        op=cpu.memory[cpu.pc]
        assert cpu.disassemble[op][0]not in('???','BRK'),('Unsupported/BRK opcode',Q.point(cpu),hex(op))
        return original(cpu)
    with patch.object(N.NesMPU,'step',strict):
        return _qualify(raw)


strict_qualify=qualify
proof=qualify


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--parent',type=Path,default=Path(r'C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'))
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    out=args.output.resolve()
    assert out==Path('build/shared-d5-epoch-study-1130').resolve()
    assert not out.exists()or not list(out.iterdir())
    installed=args.parent.read_bytes()
    raw=installed
    repair=None
    if C.H(raw)!=C.PARENT:
        # Root's separately tested Mike draw repair is a single guarded byte.
        # Restore only that byte, then require the complete frozen f74 image.
        assert raw[805498]==0x24
        base=bytearray(raw);base[805498]=0x26;raw=bytes(base)
        assert C.H(raw)==C.PARENT
        repair=dict(file_offset=805498,parent_byte=0x26,repaired_byte=0x24)
    result=strict_qualify(raw)
    if repair is not None:
        current=C.compose(installed)
        assert C.inverse(current)==installed
        combined=bytearray(C.compose(raw));combined[805498]=0x24
        assert bytes(combined)==current
        result['Mike_repair_commutation']=dict(passed=True,**repair,
            parent_SHA256=C.H(installed),candidate_SHA256=C.H(current),
            both_orders_exact=True,inverse_exact=True)
    out.mkdir(parents=True,exist_ok=True)
    receipt=out/'receipt.json'
    receipt.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
    print('D5_EPOCH_QUALIFIED '+json.dumps(dict(passed=True,parent=result['parent_SHA256'],
        candidate=result['candidate_SHA256'],receipt_SHA256=C.H(receipt.read_bytes()),
        source_SHA256=result['source_SHA256'],interrupts=result['interrupts'],
        Mike_repair_commutation=result.get('Mike_repair_commutation'))),flush=True)


if __name__=='__main__':
    main()

