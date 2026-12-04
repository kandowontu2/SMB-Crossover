"""Staged actual6502/data proof for the atomic field0 music builder.

One aggregate only. No CPU snapshots, ROM files, native launch or mounting.
Primitive ABI tests use typed decoder arenas. Complete registered-caller,
interrupt/future-reader and hardware performance gates remain explicit.
"""
import argparse
from collections import Counter
import ctypes
import json
import os
from pathlib import Path
import time

import compose_shared_music_long_match_1204 as C
from verify_native_relocation import NesMPU

ROOT=C.ROOT;OUT=ROOT/'build/music-long-match-source-1204/receipt.json'
H=C.H
STOP=0x5b00
WORK=set(range(0xde,0xec))|{0x6f39,0x5115}
BOUNDARY_DIST=(1,2,3,255,256,257,511,512,1023,1024,1535,1536,2047,2048)
HISTORY=bytes((i*37+(i>>8)*11+19)&255 for i in range(2048))


def regs(c):return[c.a,c.x,c.y,c.p,c.sp,c.pc]


class Memory(list):
    def __init__(self,image):
        super().__init__([0]*65536);self.image=image;self.tag=0x80
        list.__setitem__(self,slice(0xc000,0xe000),image[C.off(38,0xc000):C.off(38,0xc000)+8192])
        self.pages={};self.maps=[];self.reads=[];self.writes=[];self.guard=set();self.bad_reads=[]
    def __getitem__(self,key):
        if isinstance(key,int):
            if key in self.guard:self.bad_reads.append(key)
            if 0xa000<=key<0xc000:
                bank=self.tag&127;inside=key&8191
                self.reads.append(16+bank*8192+inside)
                return self.pages[bank][inside]if bank in self.pages else self.image[16+bank*8192+inside]
        return super().__getitem__(key)
    def __setitem__(self,key,value):
        if isinstance(key,int):
            assert key<0x8000,('CPU ROM write',key,value)
            self.guard.discard(key);self.writes.append((key,value&255))
            if key==0x5115:self.tag=value&255;self.maps.append(value&255)
        return super().__setitem__(key,value)


def call(c,pc,flags=0x31,x=0x75,y=0x9a,sp=0xe7):
    m=c.memory;c.pc,c.sp,c.a,c.x,c.y,c.p=pc,sp,0x59,x,y,flags
    c.stPushWord(STOP-1);before=c.processorCycles
    for _ in range(1500):
        if(c.pc,c.sp)==(STOP,sp):break
        assert 0xc000<=c.pc<0xe000,('Unit external code entry',hex(c.pc))
        c.step()
    else:raise AssertionError(('Unit bound',hex(pc),hex(c.pc)))
    return c.processorCycles-before


def ptr_after(bank,pc,n):
    at=C.off(bank,pc)+n
    return((at-16)//8192,0xa000+((at-16)&8191))


def fetch_expected(bank,pc,n):
    maps=[];addresses=[]
    for _ in range(n):
        addresses.append(C.off(bank,pc));pc+=1
        if pc==0xc000:pc=0xa000;bank+=1;maps.append(bank|128)
    return(bank,pc),addresses,maps


def synthetic(m,bank,pc,data):
    for i,value in enumerate(data):
        b,p=ptr_after(bank,pc,i)
        if b not in m.pages:m.pages[b]=bytearray(8192)
        m.pages[b][p&8191]=value


def seed(m,bank,pc,position=0x7bfe,history=None):
    if history is None:history=HISTORY
    list.__setitem__(m,slice(0x7400,0x7c00),history)
    for address,value in((0xde,pc&255),(0xdf,pc>>8),(0xe0,1),(0xe1,8),(0xe2,0),
        (0xe3,position&255),(0xe4,position>>8),(0xe5,0x61),(0xe6,0x76),
        (0xe7,0x22),(0xe8,3),(0xe9,0x4a),(0xea,0),(0xeb,0),(0x7321,0),
        (0x6f39,bank),(0x145,0xd7)):
        list.__setitem__(m,address,value)
    m.tag=bank|128;m.maps=[];m.reads=[];m.writes=[];m.bad_reads=[]


def counterpart_equal(pair,ignored,label):
    a,z=pair
    keys={i for m in pair for i,v in m.writes}|set(range(0x100,0x17b))|set(range(0x1e8,0x200))
    differing=[(i,list.__getitem__(a,i),list.__getitem__(z,i))for i in keys
               if i not in ignored and list.__getitem__(a,i)!=list.__getitem__(z,i)]
    assert not differing,(label,differing[:12])


def prepare(raw,image):
    old=C.authenticate_current(raw);assert C.H(old)==C.EVIDENCE_PARENT
    assert C.inverse(image)==raw and C.H(image)==C.CANDIDATE
    p=C.program();rows=C.plan();allowed=set()
    for row in rows:
        at=row['offset'];n=len(row['after'])
        assert raw[at:at+n]==old[at:at+n]==row['before']
        assert image[at:at+n]==row['after'];allowed.update(range(at,at+n))
    assert all(i in allowed for i,(a,z)in enumerate(zip(raw,image))if a!=z)
    assert raw[:16]==image[:16]and raw[1048592:]==image[1048592:]
    assert raw[C.off(38,0xcbc4):C.off(39,0xa000)]==image[C.off(38,0xcbc4):C.off(39,0xa000)]
    assert raw[C.off(38,0xc000):C.off(38,0xc0fc)]==image[C.off(38,0xc000):C.off(38,0xc0fc)]
    for bank in(43,119,120,125,127):
        assert raw[C.off(bank,0xe000):C.off(bank,0xe000)+8192]==image[C.off(bank,0xe000):C.off(bank,0xe000)+8192]
    for row in C.Current.parts(old):
        at=row['offset'];n=len(row['after']);assert raw[at:at+n]==image[at:at+n]
    q,v2=C.authority();records=[]
    for r in rows:
        if 'id'not in r:continue
        spec=v2['records'][r['id']];before=C.old_music(*spec['old_file_half_open'])
        src,meta=C.Encoder.V1.Old.parse(before,0,spec['codec'])
        got=C.Encoder.decode(r['after'],len(src.output))
        assert got==src.output and H(got)==spec['decoded_SHA256']
        records.append(dict(id=r['id'],old_root=r['old_root'],new_root=r['new_root'],
            decoded_bytes=len(got),decoded_SHA256=H(got),new_bytes=len(r['after']),
            encoded_SHA256=H(r['after']),terminal=meta['terminal']))
    assert len(records)==66 and sum(r['decoded_bytes']for r in records)==1046729
    assert sum(r['new_bytes']for r in records)==252988
    g=v2['records'][39];a=g['old_file_half_open'][1]
    assert raw[a:a+397]==image[a:a+397]
    pointers=p['macro_pointers_new'];reached=0
    for i,original in enumerate(p['macro_records_old']):
        if i==216:continue
        at=C.off(38,pointers[i]);assert image[at:at+len(original)]==original
        reached+=1
    assert reached==221
    # Independently compare each original instruction after relinking.
    newheads={r['pc']:r for r in C.listing(p['new_code'],0xc854)}
    for r in C.listing(p['old_code'],0xc858):
        if r['pc']==0xcb75:continue
        n=newheads[p['mapping'][r['pc']]]
        assert(r['op'],r['mode'])==(n['op'],n['mode'])
        if r['mode']=='rel':
            target=r['pc']+2+int.from_bytes(r['code'][1:],'little',signed=True)
            actual=n['pc']+2+int.from_bytes(n['code'][1:],'little',signed=True)
            assert actual==p['mapping'][target]
        elif r['op']in('JSR','JMP')and r['mode']=='abs':assert n['operand']==p['mapping'].get(r['operand'],r['operand'])
        else:assert r['operand']==n['operand']
    return dict(passed=True,source_data_and_instruction_checks=True,records=sorted(records,key=lambda r:r['id']),
        all66_decoded_streams_exact=True,unchanged221_reached_macros_exact=True,retired_macro248=True,
        exact_inverse_current_C6=True,exact_old_b060_evidence_recovery=True,
        C6_owned_bytes_freshly_identical_to_old_b060=True,C6_FF_Rogue_deltas_literal=True,
        header_CHR_Parodius_and_all_E_aliases_literal=True,Rygar_aux_residual397_literal=True,
        CBC4_and_CBA4_tail_literal=True,instruction_relocation_map=C.describe(raw)['actual_code_mapping'],
        atomic_patch_journal=[dict(offset=r['offset'],role=r['role'],before=r['before'].hex(),after=r['after'].hex())for r in rows],
        dormant_Chip_bytes=14714,Chip_audio_entry_mounted=False,new_RAM_bytes=0)


def primitive_pair(cpus,length,distance,position=0x7bfe,pc=0xa0fe,flags=0x31):
    oldlen=min(length,34);lo=distance-1
    ordinary=4<=length<=34
    encoded=[bytes((lo&255,((oldlen-3)<<3)|(lo>>8))),
        bytes((lo&255,(((length-3)if ordinary else 0)<<3)|(lo>>8)))+(b''if ordinary else bytes((length-3,)))]
    result=[];dead=set()
    for side,c in enumerate(cpus):
        m=c.memory;seed(m,90,pc,position);synthetic(m,90,pc,encoded[side])
        initial=list.__getitem__(m,slice(0x7400,0x7c00));source=(position-0x7400-distance)&2047
        expected=initial[source]
        result.append(call(c,0xcb03 if side==0 else C.program()['mapping'][0xcb03],flags=flags,x=flags^0x59,y=flags^0x83))
        assert c.a==expected
        assert m[0xe2]==(oldlen if side==0 else length)-1
        assert(m[0xe3]|m[0xe4]<<8)==0x7400+((position-0x7400+1)&2047)
        end,reads,maps=fetch_expected(90,pc,len(encoded[side]))
        assert(m[0x6f39],m[0xde]|m[0xdf]<<8)==end
        assert m.reads==reads and m.maps==maps,(length,distance,pc,side,m.reads,reads,m.maps,maps)
        assert all(a in WORK or 0x7400<=a<0x7c00 or 0x17b<=a<0x200 for a,v in m.writes)
    assert regs(cpus[0])==regs(cpus[1]),('Primitive unmasked AXYP/SP',length,distance,pc,flags,[regs(c)for c in cpus])
    memories=[c.memory for c in cpus]
    for key in range(0x17b,0x1e8):
        if list.__getitem__(memories[0],key)!=list.__getitem__(memories[1],key):dead.add(key)
    # Remaining and encoded cursor are different typed structural outputs;
    # every other application/native/SMC/history byte remains exact.
    ignored=dead|{0xe2,0xde,0xdf,0x6f39,0x5115}
    counterpart_equal(memories,ignored,('Primitive state',length,distance,pc))
    return result,dead


def abi(raw,image):
    cpus=[NesMPU(memory=Memory(r))for r in(raw,image)]
    hist=Counter();dead=set();count=0
    # Every distance and ordinary length. FullP/stream-boundaries separate.
    for length in range(4,35):
        for distance in range(1,2049):
            costs,cells=primitive_pair(cpus,length,distance);hist[costs[0]-costs[1]]+=1;dead.update(cells);count+=1
    legal=(3,*range(35,256))
    for length in legal:
        for distance in BOUNDARY_DIST:
            costs,cells=primitive_pair(cpus,length,distance,position=0x7bff,pc=0xbffe)
            hist[costs[0]-costs[1]]+=1;dead.update(cells);count+=1
    for flags in range(256):
        for length,pc in((3,0xa0ff),(34,0xbffd),(35,0xbffe),(255,0xbfff)):
            costs,cells=primitive_pair(cpus,length,1+(flags*29)%2048,position=0x7400+(flags*61)%2048,pc=pc,flags=flags)
            hist[costs[0]-costs[1]]+=1;dead.update(cells);count+=1
    macro_cases=0;p=C.program()
    for i,record in enumerate(p['macro_records_old']):
        if i==216:continue
        for flags in(0,0x31,0xc4,0xff):
            for n,value in enumerate(record):
                for side,c in enumerate(cpus):
                    m=c.memory;pc=(p['macro_pointers_old']if side==0 else p['macro_pointers_new'])[i]+n
                    seed(m,38,pc);list.__setitem__(m,0x7321,1)
                    call(c,0xcb03 if side==0 else p['mapping'][0xcb03],flags=flags,x=flags^0xa5,y=flags^0x36)
                    assert c.a==value and m[0xde]|m[0xdf]<<8==pc+1
                    assert not m.maps and not m.reads
                assert regs(cpus[0])==regs(cpus[1]),('Macro unmasked AXYP',i,n,flags)
                for key in range(0x17b,0x1e8):
                    if list.__getitem__(cpus[0].memory,key)!=list.__getitem__(cpus[1].memory,key):dead.add(key)
                counterpart_equal([c.memory for c in cpus],dead|{0xde,0xdf},('Macro state',i,n,flags))
                macro_cases+=1
    return dict(passed=True,primitive_pairs=count,ordinary_lengths31_times_all2048_distances=63488,
        all222_legal_escape_lengths_times14_boundary_distances=3108,all256_P_four_boundary_shapes=1024,
        unmasked_AXYP_SP_exact=True,all_other_application_native_SMC_history_bytes_exact=True,
        explicit_structural_outputs=['Remaining=len-1','Cursor advances2 or3 typed encoded bytes','Expected actual5115 bank events'],
        cycle_saving_histogram=dict(sorted(hist.items())),actual_retired_cells=sorted(dead),
        all221_reached_macros_every_raw_byte_fourP=macro_cases,
        future_stack_reader_qualification=False,raw_decoder_input_arenas_not_genuine_Main=True)


class LogicalDecoder:
    def __init__(self,encoded,new):
        self.encoded=encoded;self.new=new;self.pos=self.bits=self.flags=self.remaining=self.distance=0;self.output=bytearray()
    def raw(self):
        value=self.encoded[self.pos];self.pos+=1;return value
    def byte(self):
        if not self.remaining:
            if not self.bits:self.flags=self.raw();self.bits=8
            flag=self.flags&1;self.flags>>=1;self.bits-=1
            if not flag:
                value=self.raw();self.output.append(value);return value
            lo,hi=self.raw(),self.raw();self.distance=1+lo+((hi&7)<<8);length=hi>>3
            if self.new and length==0:
                length=self.raw();assert length==0 or 32<=length<=252
            self.remaining=length+3
            assert self.distance<=min(len(self.output),2048)
        value=self.output[-self.distance];self.output.append(value);self.remaining-=1;return value


def frame_costs(data,costs,kind,macros):
    """Decoder-only semantic-frame costs; macro reads have equalByte cost."""
    top=iter(zip(data,costs));stack=[top];current=0;frames=[];terminal=0
    def read():
        nonlocal current
        value,cost=next(stack[-1]);current+=cost;return value
    while True:
        op=read()
        if kind=='ground':
            if op==255:terminal=current;break
            assert op<149;frames.append(current);current=0;continue
        if kind=='mask':
            if op in(254,255):terminal=current;break
            if op<128:
                assert op;frames.append(current);frames.extend([0]*(op-1));current=0;continue
            assert op in(128,129)
            mask=read()|(read()<<8)
            for _ in range(mask.bit_count()+(op&1)):read()
            frames.append(current);current=0;continue
        if op in(28,255):terminal=current;break
        if op>=32 and op!=254:
            assert op!=248 and len(stack)<33
            stack.append(iter((v,0)for v in macros[op-32]));continue
        if op==31:
            assert len(stack)>1;stack.pop();continue
        if op==29:
            n=read();assert n;frames.append(current);frames.extend([0]*(n-1));current=0;continue
        if op==254:frames.append(current);current=0;continue
        assert op<16 or op==21;read()
    assert len(stack)==1 and next(top,None)is None
    return frames,terminal


def streams(raw,image,ids,flush):
    p=C.program();q,v2=C.authority();results={}
    planned={r['id']:r for r in C.plan()if'id'in r}
    for identity in ids:
        spec=v2['records'][identity];r=planned[identity]
        oldbytes=C.old_music(*spec['old_file_half_open']);newbytes=r['after']
        source,_=C.Encoder.V1.Old.parse(oldbytes,0,spec['codec']);expected=bytes(source.output)
        encoded=(oldbytes,newbytes);cpus=[NesMPU(memory=Memory(b))for b in(raw,image)]
        logical=[LogicalDecoder(b,side==1)for side,b in enumerate(encoded)]
        roots=(r['old_root'],r['new_root']);costs=[[],[]];flags=Counter();retired=set();reads=[0,0];maps=[Counter(),Counter()]
        for side,c in enumerate(cpus):
            bank,pc=roots[side];seed(c.memory,bank,pc,position=0x7400)
            list.__setitem__(c.memory,0xe1,0);list.__setitem__(c.memory,0xe0,0x73)
        for n,value in enumerate(expected):
            for side,c in enumerate(cpus):
                m=c.memory;model=logical[side];before=model.pos;got=model.byte();assert got==value
                m.reads=[];m.maps=[];m.writes=[];m.bad_reads=[]
                cost=call(c,0xcb03 if side==0 else p['mapping'][0xcb03],flags=0x31,x=0x85,y=0x6a)
                assert c.a==value and(c.x,c.y,c.sp,c.pc)==(0x85,0x6a,0xe7,STOP),(identity,n,side,regs(c),value)
                assert c.p&0x82==((value&128)|(2 if not value else 0))
                assert m[0xe9]==value and m[0xe2]==model.remaining
                assert(m[0xe3]|m[0xe4]<<8)==0x7400+((n+1)&2047)
                bank,pc=roots[side];end,_,_=fetch_expected(bank,pc,model.pos)
                assert(m[0x6f39],m[0xde]|m[0xdf]<<8)==end,(identity,n,side,'Cursor',end)
                _,er,em=fetch_expected(*ptr_after(bank,pc,before),model.pos-before)
                assert m.reads==er and m.maps==em,(identity,n,side,'Exact raw read/map ledger')
                assert all(a in WORK or 0x7400<=a<0x7c00 or 0x17b<=a<0x200 for a,v in m.writes)
                assert not m.bad_reads,(identity,n,side,'Retired read before own write',m.bad_reads)
                reads[side]+=len(m.reads);maps[side].update(m.maps);costs[side].append(cost)
            flags[f'{cpus[0].p:02X}/{cpus[1].p:02X}']+=1
            assert(cpus[0].p^cpus[1].p)&0x0c==0 # Physical D/I remain literal.
            for key in range(0x1df,0x1e8):
                if list.__getitem__(cpus[0].memory,key)!=list.__getitem__(cpus[1].memory,key):retired.add(key)
            for c in cpus:c.memory.guard=set(retired)
        assert all(model.remaining==0 and model.pos==len(encoded[side])for side,model in enumerate(logical))
        assert list.__getitem__(cpus[0].memory,slice(0x7400,0x7c00))==list.__getitem__(cpus[1].memory,slice(0x7400,0x7c00))
        fc=[frame_costs(expected,cost,spec['codec'],p['macro_records_old'])for cost in costs]
        assert len(fc[0][0])==len(fc[1][0])
        deltas=[a-z for a,z in zip(fc[0][0],fc[1][0])]
        result=dict(passed=True,decoded_bytes=len(expected),old_encoded_bytes=len(oldbytes),new_encoded_bytes=len(newbytes),
            exact_all_actual_CPU_output_bytes=True,exact_final_history2048=True,expected_raw_reads=reads,
            exact_per_byte_source_bank_read_and_5115_ledger=True,
            old_total_Byte_cycles=sum(costs[0]),new_total_Byte_cycles=sum(costs[1]),
            total_Byte_cycles_saved=sum(costs[0])-sum(costs[1]),raw_return_P_pairs=dict(flags),
            decoder_only_semantic_frames=len(deltas),decoder_only_old_peak_frame=max(fc[0][0],default=0),
            decoder_only_new_peak_frame=max(fc[1][0],default=0),decoder_only_mean_cycles_saved=sum(deltas)/max(1,len(deltas)),
            decoder_only_worst_frame_regression=max(0,-min(deltas,default=0)),
            decoder_only_frame_delta_histogram=dict(sorted(Counter(deltas).items())),
            terminal_decode_cycles=[v[1]for v in fc],mapper_A_values=[dict(v)for v in maps],
            retired_cells=sorted(retired),observed_retired_read_before_write=0,
            full_future_reader_qualification=False,whole_Tick_NMI_APU_or_full_song_peak_claim=False,
            scope='Actual old/new6502Byte for complete tokens of this record. Decoder-only frame grouping expands immutable macros; equal uncompressed reads are excluded fromboth totals. Main dispatch/page-cross effects and frame-boundary root transitions are not included.')
        results[str(identity)]=result;flush(str(identity),result)
        print('MUSIC_CPU_RECORD '+json.dumps(dict(id=identity,decoded=len(expected),Byte_cycles_saved=result['total_Byte_cycles_saved'],
            decoder_mean_saved=result['decoder_only_mean_cycles_saved'],worst_frame_regression=result['decoder_only_worst_frame_regression'])),flush=True)
    return results


def bindings():
    q,_=C.authority();result=dict(q['bindings'])
    paths=[Path(__file__),Path(C.__file__),Path(C.Encoder.__file__),Path(C.Current.__file__),
        Path(C.Current.FF.__file__),Path(C.Current.Rogue.__file__),Path(C.Chip.__file__),Path(C.Chip.Core.__file__),
        ROOT/'tools/audit/prove_native_audio_frame_token_1110_v1.py',
        ROOT/'tools/reference/native_audio_frame_token_1110_v1.s',ROOT/'tools/audit/verify_native_relocation.py',C.PROOF]
    for path in paths:result[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    for name,digest in result.items():
        p=Path(name);p=p if p.is_absolute()else ROOT/p
        assert H(p.read_bytes())==digest,('Current source binding',name)
    return result


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--stage',choices=['prepare','abi','streams'],default='prepare')
    ap.add_argument('--ids',type=int,nargs='+',default=list(range(66)));args=ap.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);q=json.loads(OUT.read_bytes())if OUT.exists()else dict(passed=False,stages={})
    q.update(parent_SHA256=C.PARENT,candidate_SHA256=H(image),source_CPU_only=True,Mesen=False,ROM_files=0,
        decoder_runtime_qualified=False,Chip_driver_mounted=False,bindings=bindings())
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save();started=time.monotonic()
    try:
        if args.stage=='streams':
            q['stages'].setdefault('streams',{})
            def flush(identity,result):q['stages']['streams'][identity]=result;save()
            streams(raw,image,args.ids,flush)
        else:q['stages'][args.stage]=prepare(raw,image)if args.stage=='prepare'else abi(raw,image)
        q['stages'][args.stage]['elapsed_seconds']=round(time.monotonic()-started,2);q.pop('failure',None);save()
    except Exception as error:q['failure']=dict(stage=args.stage,type=type(error).__name__,message=str(error));save();raise
    print('MUSIC_LONG_MATCH_STAGE '+json.dumps(dict(stage=args.stage,passed=True,candidate=H(image),
        receipt_SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size)),flush=True)


if __name__=='__main__':main()
