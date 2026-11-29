"""Finite, actual-caller and native ISR qualification of shared small math.

All cases remain in memory. A successful --output writes only candidate.nes
and one aggregate receipt, under the required bounded runner.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from unittest.mock import patch

from verify_native_relocation import NesMPU
import compose_shared_small_math_1130 as C
import check_shared_header_pair_1130 as Shared
import check_shinobi_shared_epoch_1130 as Epoch
import profile_roster_empty_draw_1123 as R

N,W,B=R.N,R.W,R.B
H=C.H


def cpu(raw):
    mem=bytearray(65536)
    mem[0x8000:0xa000]=raw[C.off(126,0x8000):C.off(126,0x8000)+8192]
    mem[0xe000:]=raw[C.off(127,0xe000):C.off(127,0xe000)+8192]
    return NesMPU(memory=mem)


def leaf(c,pc,a,x,y,p,carry=None):
    c.pc,c.a,c.x,c.y,c.p,c.sp=pc,a,x,y,p,252;c.processorCycles=0;c.stPushWord(0x5aff)
    for _ in range(150):
        if(c.pc,c.sp)==(0x5b00,252):
            return(c.a,c.x,c.y,c.p,c.sp),bytes(c.memory[:0x800]),c.processorCycles
        if carry is not None and c.pc==0x95b5:
            m=c.memory;col=m[8]>>4;base=m[9]-col
            assert base in(0,0xd0)and not c.p&1,('Actual carry at95B5',col,base,c.p)
            carry[col,base]+=1
        assert c.memory[c.pc],('Leaf BRK',hex(c.pc))
        c.step()
    raise AssertionError(('Leaf bound',hex(c.pc)))


def y_leaves(raw,image):
    cs=[cpu(r)for r in(raw,image)];hist=Counter();cases=0
    def test(hi,lo,x,p):
        nonlocal cases
        out=[]
        for c in cs:
            m=c.memory;m[:256]=bytes((i*17+41)&255 for i in range(256));m[0x100:0x200]=bytes(range(256));m[7:11]=bytes.fromhex('3c7fa584')
            m[(0xa4+x)&255]=hi;m[(0xbd+x)&255]=lo
            out.append(leaf(c,0x8b73,0x81,x,0x5c,p))
        assert out[0][:2]==out[1][:2],('Y leaf',hi,lo,x,p,out[0][0],out[1][0])
        saved=out[0][2]-out[1][2];assert 1<=saved<=4,(hi,lo,x,p,saved)
        hist[saved]+=1;cases+=1
    for hi in range(256):
        for lo in range(256):test(hi,lo,(hi+lo)&255,hi^lo)
    for p in range(256):
        for x in(0,7,28,99,255):
            for hi in(0,1,2,127,128,129,130,255):
                for lo in(0,1,7,8,31,32,223,224,248,249,255):test(hi,lo,x,p)
    return dict(passed=True,cases=cases,all65536_high_low_pairs=True,
        all256_statuses_at_index_and_coordinate_boundaries=True,
        exact_AXYP_SP_full_native_RAM_and_stack=True,saved_cycles_histogram=dict(hist),
        normal_unit1_cycles_saved=3)


def block_leaves(raw,image):
    cs=[cpu(r)for r in(raw,image)];carry=Counter();count=0;entries=Counter()
    pattern=bytes((i*37+71)&255 for i in range(0x800))
    def test(entry,x,y,px,py,page,a,p,tile=0x54):
        nonlocal count
        outs=[]
        for c in cs:
            m=c.memory;m[:0x800]=pattern;m[0x300:0x500]=bytes([tile])*512
            m[(0x75+x)&255]=px;m[(0xbd+x)&255]=py;m[(0x5c+x)&255]=page
            outs.append(leaf(c,entry,a,x,y,p,carry))
        assert outs[0][:2]==outs[1][:2],('Block leaf',entry,x,y,px,py,page,a,p,tile,outs[0][0],outs[1][0])
        assert outs[0][2]-outs[1][2]==2,('Block cycles',entry,x,y,outs[0][2],outs[1][2])
        entries[entry]+=1;count+=1
    for x in range(256):
        for y in range(256):test(0x958f,x,y,(x*13+y)&255,(x+y*7)&255,(x^y)&255,(0,1,255)[y%3],x^y)
    for p in range(256):
        for entry in(0x9586,0x9587,0x958b,0x958d):
            for px in(0,15,16,127,128,239,255):
                for py in(0,16,31,32,127,128,224,255):test(entry,0,(px+py)%86,px,py,(px^py)&255,255,p)
    for tile in range(256):
        for entry in(0x9586,0x9587,0x958b,0x958d,0x958f):
            for y in(0,1,2,6,13,26,85,255):test(entry,0,y,15,176,1,y&1,tile,tile)
    for page in(0,1):
        for col in range(16):test(0x958f,0,0,col*16,176,page,0,0x61)
    assert len(carry)==32,len(carry)
    return dict(passed=True,cases=count,public_entries={f'{k:04X}':v for k,v in entries.items()},
        all256_object_indices_and_probe_indices=True,all256_metatile_values=True,
        all256_statuses_at_geometry_boundaries=True,exact_AXYP_SP_full_native_RAM_and_stack=True,
        cycles_saved_per_query=2,actual_C_clear_observations_at95B5=sum(carry.values()),
        all32_column_page_pairs_observed=True,
        carry_proof='AND1 bounds page index to0/1; R5>>4 is0..15; native pointer bases00/D0 have sums<=DF. Following STA/LDY/LDA preserve C=0 until95B5.')


def native_ingress(raw):
    prg=raw[16:16+128*8192]
    def calls(lo,hi):
        return[(i//8192,(0x8000 if i//8192==126 else 0xe000 if i//8192==127 else 0xa000)+(i%8192),int.from_bytes(prg[i+1:i+3],'little'))
            for i in range(len(prg)-2)if prg[i]in(0x20,0x4c)and lo<=int.from_bytes(prg[i+1:i+3],'little')<hi]
    y=calls(0x8b74,0x8bbd);block=calls(0x9590,0x95d8)
    assert y==[(40,0xa712,0x8b7d),(69,0xad30,0x8bae)],y
    # Exact source music data authenticates the apparent opcode triples.
    data_proofs=[]
    for bank,path in((40,'audio/expanded/playlist-01.bin'),(44,'audio/expanded/playlist-05.bin'),(112,'audio/full-roster/full-0c.bin')):
        data=Path(path).read_bytes();actual=raw[16+bank*8192:16+(bank+1)*8192]
        assert data==actual,(bank,path)
        data_proofs.append(dict(bank=bank,path=path,SHA256=H(data)))
    source=Path('src/rogue_dawn_audio_pages_v3.s').read_text();pages={}
    for match in re.finditer(r'(?m)^RdaPage(\d+):\s*\n([\s\S]*?)(?=^RdaPage\d+:|^\.segment|^\w+:|\Z)',source):
        body=match[2];data=bytes(int(t,16)for line in body.splitlines()if line.strip().startswith('.byte')for t in re.findall(r'\$([\da-fA-F]{2})\b',line))
        if len(data)==256:pages[int(match[1])]=data
    assert pages
    false_block=[]
    for bank,pc,target in block:
        if bank==126:
            assert(pc,target)==(0x95cc,0x95d1)
            continue
        if bank in(44,112):kind='exact incbin music asset'
        else:
            assert bank in(71,87,90,116),(bank,pc,target)
            at=16+bank*8192+(pc&0x1f00);data=raw[at:at+256]
            matches=[n for n,b in pages.items()if b==data]
            assert matches,(bank,hex(pc),'No exact current RdaPage source')
            kind='exact source audio byte page '+','.join(map(str,matches))
        false_block.append(dict(bank=bank,PC=pc,target=target,classification=kind))
    # AD30 is the final operand byte of actual LDA$2007 atAD2E. The apparent
    # target follows in real LDX$5D8B atAD31. Reassemble the whole current loop.
    z=Path('src/zelda2_pause_panel.s').read_text();start=z.index('Cells:\n',z.index('.proc Z2PanelTick'));end=z.index('\nAttr:\n',start)
    body=z[start:end]
    fields=dict(Z2PanelAddress=0xae6b,Z2PanelSetAddress=0xaeaa,PPUDATA=0x2007,
        Z2PanelIndex=0x5d8b,Z2PanelTiles=0x5c40,Z2PanelCol=0x5d8a,Z2PanelRow=0x5d89,Rows=0xad20)
    code,_=C.Asm.assemble(body,0xad25,fields)
    at=16+69*8192+0xd25;assert raw[at:at+len(code)]==code
    assert raw[16+69*8192+0xd2e:16+69*8192+0xd34]==bytes.fromhex('ad0720ae8b5d')
    # Current fixed-bank source scope has no other absolute/fallthrough public
    # entry into either changed interior. Declared head/feet/side prefixes and
    # all full function entries remain at their original addresses.
    fixed=raw[C.off(126,0x8000):C.off(126,0x8000)+8192]
    ext_branches=[]
    for i in range(8191):
        if fixed[i]not in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):continue
        pc=0x8000+i;t=pc+2+(fixed[i+1]if fixed[i+1]<128 else fixed[i+1]-256)
        for lo,hi in((0x8b73,0x8bbd),(0x958f,0x95d8)):
            if lo<t<hi and not lo<=pc<hi:ext_branches.append((pc,t))
    assert ext_branches==[(0x8bc6,0x8b75),(0x8bf2,0x8b79)],ext_branches
    #8BC6 is the retained final10 byte of YBits.8BF2 is immediate50 in
    # actual LDA#$50 at8BF1. Reassemble its entire source setup, not a stale
    # debug-symbol classification.
    common=Path('src/common.s').read_text();collision=Path('src/collision.s').read_text()
    g=common[common.index('ImposeGravityBlock:\n'):common.index('\nImposeGravitySprObj:')]
    gravity,_=C.Asm.assemble(g,0x8bef,dict(R0=3,MaxSpdBlockData=0x8bed))
    assert raw[C.off(126,0x8bef):C.off(126,0x8bef)+len(gravity)]==gravity
    assert 'GetYOffscreenBits::'not in common+collision
    assert collision.count('RetXC')==2 and collision.count('RetYC')==2
    assert raw[C.off(126,0x8bbd):C.off(126,0x8bc7)]==bytes.fromhex('ff000080c0e0f0703010')
    assert raw[C.off(126,0x95d8):C.off(126,0x95dc)]==bytes.fromhex('00d00303')
    # Literal ordinary/prepared SFC publications and the active Hu144 table
    # cannot bypass the existing whole-function entries into these interiors.
    far=[]
    def interior(t):return 0x8b73<t<0x8bbd or 0x958f<t<0x95d8
    for bank in range(128):
        data=prg[bank*8192:(bank+1)*8192]
        for i in range(8192-18):
            if not(data[i]==data[i+5]==data[i+10]==0xa9 and data[i+2:i+5]==bytes.fromhex('8d6c01')and data[i+7:i+10]==bytes.fromhex('8d6d01')):continue
            target=data[i+1]+256*data[i+6]
            ordinary=data[i+12]in(0x20,0x4c)and data[i+13:i+15]==bytes.fromhex('5a01')
            prepared=data[i+12:i+15]==bytes.fromhex('8d6201')and data[i+15]in(0x20,0x4c)and data[i+16:i+18]==bytes.fromhex('5d01')
            if interior(target)and(ordinary or prepared):far.append((bank,0xa000+i,target))
    assert not far,far
    hu=prg[79*8192:80*8192];published=[]
    for row in range(144):
        selector=hu[0x1975+row];target=hu[0x18e5+row]+256*hu[0x1a05+selector]
        if interior(target):published.append((row,target))
    assert not published,published
    return dict(passed=True,actual_native_all_offset_Y_interior_signatures=y,
        Y_aliases=dict(music_bank40_exact=True,bank69_exact_source_loop=True,
            bank69_AD30_is_LDA_operand_not_JSR=True),block_interior_signatures=block,
        block_audio_aliases=false_block,data_sources=data_proofs,
        Rogue_audio_source_SHA256=H(source.encode()),
        source_panel_loop_SHA256=H(code),external_relative_candidates=ext_branches,
        relative_aliases=dict(YBits_final10_is_data=True,gravity_LDA50_operand_exact_source=True),
        literal_ordinary_prepared_SFC_interior_targets=far,Hu144_interior_targets=published,
        fixed_public_entries_unchanged=[0x8b73,0x9586,0x9587,0x958b,0x958d,0x958f],
        Y_tables_fixed=[0x8bbd,0x8bbf],block_pointer_table_fixed=0x95d8,
        native_126_only=True,no_new_state_or_allocation=True)


def swap(c,raw):return Shared.clone(c,raw)


def finish(c,stop,cuts=None,bound=150000):
    minimum=c.sp
    for _ in range(bound):
        minimum=min(minimum,c.sp)
        if(c.pc,c.sp)==stop:return minimum
        tag=c.memory.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
        if cuts is not None and tag==254 and(0x8b73<=c.pc<0x8bbd or 0x958f<=c.pc<0x95d8):
            key=c.pc,c.p&5
            if key not in cuts:cuts[key]=(Shared.clone(c),stop)
        assert c.memory[c.pc],('Actual native math BRK',tag,hex(c.pc))
        c.step()
    raise AssertionError(('Actual math bound',hex(c.pc)))


def actual_leaf(m,raw,pc,*,a=0,x=0,y=0,p=0x31,cuts=None):
    c=N.NesMPU(memory=N.fork(m),pc=pc)
    c=swap(c,raw);c.pc,c.a,c.x,c.y,c.p,c.sp=pc,a,x,y,p,224;c.stPushWord(0x5aff)
    Shared.clear(c.memory);finish(c,(0x5b00,224),cuts)
    return c


def interrupts(raw,image,seed):
    cuts={}
    for x,hi,lo in((0,1,176),(0,0,250),(7,2,30),(28,128,0),(28,129,0),(7,0,225),(0,1,255),(0,0,0),(1,130,128)):
        m=N.fork(seed);m[(0xa4+x)&255]=hi;m[(0xbd+x)&255]=lo
        a=actual_leaf(m,raw,0x8b73,x=x);b=actual_leaf(m,image,0x8b73,x=x,cuts=cuts)
        assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp)
        Epoch.equal(a.memory,b.memory,('actual Y leaf',x,hi,lo))
    for entry,x,y,px,py,page,mode in((0x9586,0,0,0,176,0,0),(0x9587,0,85,255,255,255,0),
        (0x958b,0,6,15,0,1,1),(0x958d,0,26,128,31,1,255),(0x958f,7,255,239,224,0,255)):
        m=N.fork(seed);m[(0x75+x)&255]=px;m[(0xbd+x)&255]=py;m[(0x5c+x)&255]=page
        a=actual_leaf(m,raw,entry,a=mode,x=x,y=y);b=actual_leaf(m,image,entry,a=mode,x=x,y=y,cuts=cuts)
        assert(a.a,a.x,a.y,a.p,a.sp)==(b.a,b.x,b.y,b.p,b.sp)
        Epoch.equal(a.memory,b.memory,('actual block leaf',entry,x,y))
    counts=Counter();effects=Counter();minimum=255
    native_addresses=(*range(0x17b),*range(0x200,0x800),*range(0x5c00,0x8000))
    def view(c):
        m=c.memory
        return((c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),
            bytes(m[0x15a:0x17b]),bytes(m[3:11]),tuple(m.rawtags),tuple(map(bytes,m.ram)))
    for key,(original,stop)in cuts.items():
        for kind in('busy_NMI',)+(('IRQ',)if not original.p&4 else()):
            ref=Shared.clone(original);c=Shared.clone(original);old=swap(original,raw)
            for z in(ref,c,old):N.put(z.memory,NmiDisable=255);Shared.clear(z.memory)
            before=view(c);point=c.pc,c.sp
            for z in(c,old):
                if kind=='busy_NMI':z.nmi()
                else:z.irq()
                minimum=min(minimum,finish(z,point))
            assert view(c)==view(old),('Paired unchanged native ISR',kind,key)
            Epoch.equal(c.memory,old.memory,('Paired native ISR state',kind,key))
            assert bytes(c.memory[0x100:0x17b])==bytes(old.memory[0x100:0x17b]),('Paired live page1 native/SMC',kind,key)
            assert c.memory.writes==old.memory.writes and c.memory.ram_writes==old.memory.ram_writes
            assert view(c)==before,('Foreground math/SMC/mapper preservation',kind,key)
            # Apply only the exact, parent-matched native ISR effects to the
            # uninterrupted reference, then compare every native/WRAM byte.
            for addr in native_addresses:
                if c.memory[addr]!=ref.memory[addr]:
                    effects[kind,addr]+=1;ref.memory[addr]=c.memory[addr]
            Shared.clear(c.memory);Shared.clear(ref.memory)
            finish(c,stop);finish(ref,stop)
            assert(c.a,c.x,c.y,c.p,c.sp,c.pc)==(ref.a,ref.x,ref.y,ref.p,ref.sp,ref.pc),(kind,key,'leaf continuation')
            Epoch.equal(c.memory,ref.memory,(kind,key,'complete leaf continuation'))
            assert bytes(c.memory[0x100:0x17b])==bytes(ref.memory[0x100:0x17b]),('Complete live page1 continuation',kind,key)
            assert bytes(c.memory[0x101+c.sp:0x200])==bytes(ref.memory[0x101+ref.sp:0x200])
            counts[kind]+=1
    return dict(passed=True,cuts=len(cuts),vectors=dict(counts),minimum_ISR_SP=minimum,
        actual_native_vectors=True,AXYP_stack_SMC_foreground_ZP03_0A_WRAM_maps_preserved=True,
        complete_live_page1_native_and_SMC_parent_matched=True,
        full_continuation_endpoints_exact=True,
        exact_parent_matched_native_ISR_effects=[dict(kind=k,address=a,cuts=n)for(k,a),n in sorted(effects.items())])


class MainTrace:
    def __init__(self):self.entries=Counter();self.callers=Counter();self.carry=Counter();self.cost=0
    def run(self,c,stop):
        m=c.memory
        previous=None
        for _ in range(400000):
            if(c.pc,c.sp)==stop:self.cost=c.processorCycles;return
            if c.pc in(0x8b73,0x958f):
                self.entries[c.pc]+=1
                ret=(m[0x101+c.sp]+256*m[0x102+c.sp]+1)&65535
                tag=m.rawtags[(ret-0x8000)//8192]if ret>=0x8000 else-1
                self.callers[c.pc,tag,ret]+=1
            for lo,hi in((0x8b73,0x8bbd),(0x958f,0x95d8)):
                if lo<c.pc<hi:assert previous is not None and lo<=previous<hi,('Actual external interior math ingress',previous,c.pc)
            if c.pc==0x95b5:
                col=m[8]>>4;base=m[9]-col
                assert not c.p&1 and base in(0,0xd0),('Actual Main carry',c.p,col,base)
                self.carry[col,base]+=1
            assert m[c.pc],('Actual Main BRK',hex(c.pc))
            previous=c.pc;c.step()
        raise AssertionError(('Actual Main bound',hex(c.pc)))


def whole(raw,image):
    owners=dict(Epoch.OWNERS,**{'BASS':(9,0),'DONKEY KONG':(27,0),'MARIO':(0,0),'SAMUS ARAN':(2,0)})
    names=('BASS','DONKEY KONG','MINI MARIO','MARIO','SAMUS ARAN','SHINOBI','PRINCE PERSIA')
    rows=[];seeds={};bundle=W.Symbols.bundle();private_aliases=[]
    with patch.dict(R.ROSTER,owners):
        for name in names:
            oldstep=B.main_step
            def startup(m,pad,trace=None):return oldstep(m,pad,trace or Epoch.Cold())
            with patch.object(B,'main_step',startup):models=[R.start(r,bundle,name)for r in(raw,image)]
            Epoch.equal(*models,(name,'actual cold/menu'))
            seed=N.fork(models[0]);seeds[name]=seed;phases={}
            for phase,pad in(('idle',0),('Right',1),('jump',129),('air',1),('release',0)):
                totals=[0,0];queries=[Counter(),Counter()];callers=[Counter(),Counter()];carries=[Counter(),Counter()]
                for _ in range(3 if phase!='jump'else 1):
                    for j,m in enumerate(models):
                        t=MainTrace();totals[j]+=B.main_step(m,pad,t)[0];queries[j].update(t.entries);callers[j].update(t.callers);carries[j].update(t.carry)
                    Epoch.equal(*models,(name,phase))
                phases[phase]=dict(updates=3 if phase!='jump'else 1,cycles=totals,
                    saved_per_Main=(totals[0]-totals[1])/(3 if phase!='jump'else 1),
                    call_counts=[{f'{pc:04X}':v for pc,v in q.items()}for q in queries],
                    actual_callers=[[(pc,tag,ret,n)for(pc,tag,ret),n in q.items()]for q in callers],
                    carry_clear_observations=list(map(lambda q:sum(q.values()),carries)))
                assert totals[1]<=totals[0],(name,phase,totals)
            rows.append(dict(name=name,phases=phases))
            print('SMALL_MATH_MAIN '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,identities=len(rows),rows=rows,
        native_SMC_WRAM_CHR_maps_PPU_full_state_exact=True,normal_menu_and_controller_inputs=True),seeds


def qualify(raw):
    assert H(raw)==C.PIN;image=C.compose(raw);assert C.inverse(image)==raw
    ingress=native_ingress(raw)
    leaves_y=y_leaves(raw,image);print('SMALL_MATH_Y '+json.dumps(leaves_y),flush=True)
    leaves_block=block_leaves(raw,image);print('SMALL_MATH_BLOCK '+json.dumps(leaves_block),flush=True)
    mains,seeds=whole(raw,image)
    vectors=interrupts(raw,image,seeds['BASS']);print('SMALL_MATH_ISR '+json.dumps(vectors),flush=True)
    assert C.inverse(image)==raw
    owned=set()
    for bank,pc,a,b,role in C.changes()[0]:owned.update(range(C.off(bank,pc),C.off(bank,pc)+len(a)))
    changed={i for i,(a,b)in enumerate(zip(raw,image))if a!=b};assert changed<=owned
    assert image[16+128*8192:]==raw[16+128*8192:]
    proof=dict(passed=True,parent_SHA256=C.PIN,candidate_SHA256=H(image),input_guards=C.check_input_guards(raw,image),
        ingress=ingress,Y_leaf_CPU=leaves_y,Block_leaf_CPU=leaves_block,
        actual_Main_CPU=mains,interrupts=vectors,inverse_exact=True,
        exact_scope='Only existing PRG126 GetY body8B73..8BBD and BlockBufferCollision body958F..95D8. Tables, public entries, all CHR/private packets and every other native byte remain exact.',
        changed_bytes=len(changed),no_new_RAM_or_allocation=True,CHR_and_all_unowned_bytes_exact=True,
        source_SHA256=H(Path(__file__).read_bytes()),
        source_dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(C,Shared,Epoch)},
        extents=[dict(bank=b,PC=p,bytes=len(a),preimage_hex=a.hex(),replacement_hex=z.hex(),role=s)
            for b,p,a,z,s in C.changes()[0]],Mesen=False,installed=False,outputs=2)
    return image,proof


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--boundary-recheck',action='store_true');args=ap.parse_args()
    if args.boundary_recheck:
        raw=C.BASE.read_bytes();assert H(raw)==C.PIN
        image=(args.output/'candidate.nes').read_bytes();assert image==C.compose(raw)and C.inverse(image)==raw
        proof=json.loads((args.output/'receipt.json').read_text());assert proof['candidate_SHA256']==H(image)
        proof['ingress']=native_ingress(raw)
        proof['input_guards']=C.check_input_guards(raw,image)
        seed=R.start(raw,W.Symbols.bundle(),'BASS')
        proof['interrupts']=interrupts(raw,image,seed)
        proof['source_SHA256']=H(Path(__file__).read_bytes())
        proof['source_dependencies']={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(C,Shared,Epoch)}
        proof['boundary_recheck_candidate_bytes_unchanged']=True
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
        print('SMALL_MATH_FINAL_BOUNDARIES '+json.dumps(dict(passed=True,candidate_SHA256=H(image),
            interrupts=proof['interrupts'],candidate_bytes_unchanged=True),separators=(',',':')),flush=True)
        raise SystemExit(0)
    image,proof=qualify(C.BASE.read_bytes())
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHARED_SMALL_MATH_CANDIDATE '+json.dumps({k:proof[k]for k in('passed','parent_SHA256',
        'candidate_SHA256','source_SHA256','changed_bytes','outputs','Mesen','installed')},separators=(',',':')),flush=True)
