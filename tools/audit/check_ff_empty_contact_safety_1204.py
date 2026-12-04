"""Interrupt/retired-history complement for the strict FF contact recipe.

No native emulator, ROM output, RAM allocation or arbitrary-pointer theorem.
The old graph is freshly queried and each reached instruction is bridged to
the delivered image; the added Parodius paths retain their typed owner ABI.
"""
import argparse
import ctypes
import json
import os
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import check_ff_empty_contact_models_1204 as M
import check_ff_empty_contact_ingress_1204 as Ingress
import check_shared_ff_body_readers_1203 as R
import check_shared_ff_window_writers_1203 as W
import check_shared_ff_frame_cache_stack_1203 as Stack
import compose_shared_parodius_music_v5_1204 as V5
import compose_shared_metroid_mask_selector_v2_1203 as Rogue
import compose_shared_ff_frame_cache_1203 as Cache
import check_shared_header_pair_1130 as Clone
import check_shared_ff_gate_protocol_1203 as Protocol

C,T,H,ROOT,OUT=M.C,M.T,M.H,M.ROOT,M.OUT
FLAGS=set(range(0x10,0x16))
CAPTURE=None


def get(raw,bank,pc,n):
    at=16+bank*8192+(pc&8191);return raw[at:at+n]


def code_rows(blob,start):
    return Protocol.instructions(blob,start)


def hits(mode,v):
    if mode in('imm','imp','acc')or v is None:return False
    return any(a<0x2000 and(a&0x7ff)in FLAGS for a in W.domain(mode,v))


def interrupt_domains(raw,image):
    base=Rogue.inverse(V5.inverse(raw));assert Cache.inverse(base)
    audio,ap=R.graph(R.Audio,base,'heads',22);video,vp=R.graph(R.Video,base,'seen')
    auxiliary,xh=R.auxiliary_graph(base)
    groups=[('audio',list(W.rows(audio.pop('_heads'),False))),
            ('video',list(W.rows(video.pop('_heads'),True))),('auxiliary',list(W.rows(xh,True)))]
    controller=bytes.fromhex('a9028d1440ad7a078d0120a20186dc8e1640ca8e1640ad17402903c90136ddad16402903c90126dc90ec60')
    assert get(raw,127,0xe000,len(controller))==controller
    entries=[]
    for bank,pc,mn,mode,v in groups[1][1]:
        dest=v if mn in('JMP','JSR')and mode=='abs'else (pc+2+(v if v<128 else v-256))&65535 if mode=='rel'else None
        if dest is not None and 0xe000<=dest<0xe02a and not 0xe000<=pc<0xe02a:
            assert mn=='JSR'and dest==0xe000;entries.append((bank,pc,dest))
    assert entries
    current_extents=V5.V4.helper_extents()
    rows=[];bridges=[];indirect=[]
    for name,heads in groups:
        count=0;found=[]
        for bank,pc,mn,mode,v in heads:
            if mn in W.WRITES and mode!='acc':count+=1
            size=T.SIZES[mode];old=get(base,bank,pc,size);now=get(raw,bank,pc,size)
            if old!=now:
                extent=next((q for q in current_extents if q['bank']==bank and q['PC']<=pc<q['PC']+len(q['after'])),None)
                assert extent is not None,('Changed graph instruction outside delivered journal',bank,hex(pc),old.hex(),now.hex())
                assert get(raw,bank,extent['PC'],len(extent['after']))==extent['after']
                bridges.append((bank,pc,old.hex(),now.hex(),extent['role']))
                # The relocated replacement body is decoded below. Old
                # instruction boundaries within it are not new boundaries.
                continue
            assert get(raw,bank,pc,size)==get(image,bank,pc,size)
            if mn not in W.WRITES or mode=='acc':continue
            if mode in('iny','inx','ind'):indirect.append((bank,pc,mn,mode,v));continue
            if hits(mode,v):
                assert(bank,pc,mn,mode,v)==(127,0xe01d,'ROL','zpx',0xdd)
                # LDX1, DEX before the loop; no call/X writer in the loop.
                assert controller[11:14]==bytes.fromhex('a20186')
                found.append(dict(PC=pc,nominal_alias=True,actual_X=0,effective_address=0xdd))
        rows.append(dict(group=name,heads=len(heads),writer_heads=count,conservative_aliases_source_closed=found))
    assert [q['heads']for q in rows]==[1295,998,642]
    assert [q['writer_heads']for q in rows]==[331,192,140]
    assert indirect==[(38,0xcb90,'STA','iny',0xe3)]
    assert get(raw,38,0xcb26,13)==get(base,38,0xcb26,13)==bytes.fromhex('a27486e4a90085e185e285e360')
    assert get(raw,38,0xcb90,20)==get(base,38,0xcb90,20)==bytes.fromhex('91e3e6e3d00ce6e4a5e4c97cd004a97485e48a60')
    irq=get(raw,126,0x8000,68);assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    # Delivered new music has one changed instruction in the old22 graph.
    # Check its entire concrete helper rather than substituting old STA4011.
    pause=get(raw,29,0xa920,13)
    for pc,mn,mode,v,encoded in code_rows(pause,0xa920):
        assert mode not in('inx','iny','ind')
        if mn in W.WRITES:assert not hits(mode,v)
    # A foreign old Parodius owner is retired by the actual universal body
    # before legacy22 audio; all its nonstack stores are explicit abs fields.
    additional=[]
    for q in current_extents:
        if len(q['after'])==1:continue # operand, not a code head
        assert get(raw,q['bank'],q['PC'],len(q['after']))==q['after']
        for pc,mn,mode,v,encoded in code_rows(q['after'],q['PC']):
            if mn in W.WRITES and mode!='acc':
                assert mode not in('inx','iny','ind')and not hits(mode,v)
                additional.append((q['bank'],pc,mn,mode,v))
    assert additional
    # Existing previous-Rogue retirement: freshly decode the complete C82
    # source and exact cancellation leaves from the immutable protocol proof.
    doc=ROOT/'docs/qa/shared-ff-frame-cache-protocol-source-1203.json'
    proof=json.loads(doc.read_bytes());retire=proof['previous25_retirement_to_ordinary22_join']
    blocks=[dict(bank=82,PC=retire['entry']['PC'],bytes=get(raw,82,retire['entry']['PC'],558).hex())]
    # The 558-byte native C82 body starts at the retained source's start.
    funding=json.loads((ROOT/'docs/qa/shared-ff-frame-cache-funding-source-1203.json').read_bytes())
    start=funding['previous25_retirement']['C82']['start']
    blocks[0]=dict(bank=82,PC=start,bytes=get(raw,82,start,558).hex())
    assert H(bytes.fromhex(blocks[0]['bytes']))==funding['previous25_retirement']['C82']['SHA256']
    blocks += [retire['retire_leaf'],retire['cancel_leaf'],retire['Rds_foreign']]
    retirement_writers=[]
    for block in blocks:
        bank,pc,code=block['bank'],block['PC'],bytes.fromhex(block['bytes'])
        assert get(raw,bank,pc,len(code))==get(image,bank,pc,len(code))==code
        for at,mn,mode,v,encoded in code_rows(code,pc):
            if mn in W.WRITES and mode!='acc':
                assert mode not in('inx','iny','ind')and not hits(mode,v)
                retirement_writers.append((bank,at,mn,mode,v))
    return dict(passed=True,fields=sorted(FLAGS),initialized_Selected22=True,graphs=rows,
        derived_graph_AST_SHA256=dict(audio=ap,video=vp),actual_current_instruction_bridges=bridges,
        controller_actual_index=dict(X=0,entrypoints=entries,code=controller.hex()),
        sole_indirect_store=dict(head=indirect[0],initialized_half_open=[0x7400,0x7c00],
            arbitrary_Y_conservative_half_open=[0x7400,0x7cff]),
        IRQ_SHA256=H(irq),new_pause_helper=pause.hex(),new_delivered_helper_writers=additional,
        previous25_retirement_writers=retirement_writers,
        retirement_protocol_document_SHA256=H(doc.read_bytes()),
        statement='No admitted IRQ or initialized selected22 normal/busy audio/video path changes Enemy_Flag10..15. The controller conservative ZP alias is source-bound X0. Previous25 retirement and new foreign-Parodius release are included; no nested NMI or malformed initialized pointer is admitted.')


class CPU(T.AuditCPU):
    def step(self):
        if CAPTURE is not None:CAPTURE(self)
        return super().step()


def snap(c):
    z=Clone.clone(c)
    for name in('joint_reads','joint_io_writes','joint_oam_dma','ram_writes','ppu_log'):
        setattr(z.memory,name,list(getattr(c.memory,name)))
    z.memory.ff_dead=set(c.memory.ff_dead);z.memory.ff_dead_reads=list(c.memory.ff_dead_reads)
    return z


def stop(c):
    return((int.from_bytes(T.peek(c.memory,0x101+c.sp,0x103+c.sp),'little')+1)&65535,(c.sp+2)&255)


def capture(raw,image,occupied):
    global CAPTURE
    seeds=[];stops=[]
    for code in(raw,image):
        m=T.Q.P.start(code,'FF FIGHTER')
        if occupied:
            for i in range(160):
                T.B.main_step(m,1,T.Trace())
                if any(T.N.get(m,'Enemy_Flag',j)for j in range(6)):break
            else:raise AssertionError('No actual occupied Main')
        local=[]
        def collect(c):
            if not local and T.point(c)==(3,0xb877):local.append(snap(c))
        class Trace(T.Trace):
            def run(self,cpu,end):self.stop=end;return super().run(cpu,end)
        CAPTURE=collect;tr=Trace()
        try:T.clear(m);T.B.main_step(m,0,tr)
        finally:CAPTURE=None
        assert len(local)==1 and list.__getitem__(local[0].memory,0x139)==255
        seeds.append(local[0]);stops.append(tr.stop)
    assert stops[0]==stops[1]
    return seeds,stops[0]


def trace(seed,new):
    c=snap(seed);T.clear(c.memory);points=[];seen=set();end=stop(c)
    for _ in range(25000):
        if(c.pc,c.sp)==end:return c,points
        p=T.point(c)
        if p[0]==3 and(0xb700<=p[1]<0xb7ac or 0xb877<=p[1]<0xb8bd):
            key=p,c.sp,c.x if p[1]<0xb790 else None
            if key not in seen:seen.add(key);points.append(snap(c))
        c.step()
    raise AssertionError(('Actual weapons bound',T.point(c)))


def app(c,raw,image):
    return(T.J.state(M.normalized(c.memory,raw,image)),T.peek(c.memory,0x100,0x17b),
        tuple(c.memory.joint_io_writes),tuple(c.memory.joint_reads),tuple(c.memory.ram_writes),c.p&4)


def vector(c,kind,pending):
    before=T.regs(c);end=c.pc,c.sp;m=c.memory
    if kind=='irq':
        list.__setitem__(m,0x5204,pending)
        if c.p&4:return None
    smc=T.peek(m,0x100,0x17b);live=T.peek(m,0x101+c.sp,0x200)
    maps=tuple(m.rawtags);shadow=T.peek(m,0x140,0x15a);flags=T.peek(m,0x10,0x16)
    begin=len(m.joint_io_writes);getattr(c,kind)();T.execute(c,end)
    assert T.regs(c)==before,('Individual full RTI',kind,before,T.regs(c))
    assert T.peek(m,0x100,0x17b)==smc and T.peek(m,0x101+c.sp,0x200)==live
    assert tuple(m.rawtags)==maps and T.peek(m,0x140,0x15a)==shadow and T.peek(m,0x10,0x16)==flags
    return m.joint_io_writes[begin:]


def isr(raw,image,occupied=False,limit=None):
    seeds,main_stop=capture(raw,image,occupied)
    old,points=trace(seeds[0],False);new,cuts=trace(seeds[1],True)
    M.equal([old.memory,new.memory],raw,image,'Uninterrupted actual weapons',[T.regs(old),T.regs(new)])
    # Empty helper every head, plus changed target heads in genuine occupied
    # calls. Deduplicate PCs here; no synthetic fields or I changes.
    cuts=[c for c in cuts if 0xb700<=c.pc<0xb7aa]
    unique={}
    for c in cuts:unique.setdefault(c.pc,c)
    cuts=list(unique.values());assert cuts
    if limit is not None:cuts=cuts[:limit]
    rows=[];unread=set();retired=set();counts=Counter()
    for z in cuts:
        options=[a for a in points if app(a,raw,image)==app(z,raw,image)]
        assert options,('No exact real application/I/publication phase',hex(z.pc),z.sp)
        a=min(options,key=lambda q:(q.pc!=z.pc,abs(q.sp-z.sp)))
        for kind,pending in(('nmi',0),('irq',0),('irq',128)):
            pair=[snap(a),snap(z)]
            for c in pair:T.clear(c.memory)
            io=[vector(c,kind,pending)for c in pair]
            assert(io[0]is None)==(io[1]is None)
            if io[0]is None:counts['masked_irq']+=1;continue
            assert io[0]==io[1],('Every vector hardware event',hex(z.pc),kind)
            for c in pair:T.execute(c,stop(seeds[0]))
            label=('occupied'if occupied else'empty',hex(z.pc),kind,pending)
            cells=M.equal([c.memory for c in pair],raw,image,label,[T.regs(c)for c in pair]);retired.update(cells)
            for c in pair:T.execute(c,main_stop)
            M.equal([c.memory for c in pair],raw,image,(label,'Complete current Main'),[T.regs(c)for c in pair])
            ends=[]
            for c in pair:
                T.clear(c.memory);tr=T.Trace();T.B.main_step(c.memory,0,tr);ends.append(tr.end)
            M.equal([c.memory for c in pair],raw,image,(label,'Next normal NMI/Main'),ends)
            for c in pair:unread.update(c.memory.ff_dead);assert not c.memory.ff_dead_reads
            counts[f'{kind}_{pending}']+=1
            rows.append(dict(candidate_PC=z.pc,reference_PC=a.pc,SP=[a.sp,z.sp],vector=kind,pending=pending,retired=cells))
    return dict(passed=True,qualification_complete=limit is None,genuine_occupied=occupied,
        tested_cuts=len(cuts),vectors=dict(counts),witnesses=rows,retired_cells=sorted(retired),
        remaining_unwritten_unread=sorted(unread),mirror_read_before_write=0,
        literal_all_IO_full_native0100_017A_all33SMC_live_stack_private_and_current_next_Main=True)


def save(q):OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['domains','empty_isr','occupied_isr'],required=True)
    ap.add_argument('--limit',type=int);args=ap.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);q=json.loads(OUT.read_bytes());key=args.stage
    try:
        if key=='domains':result=interrupt_domains(raw,image)
        else:
            with T.context(),patch.object(T.W,'ControllerBus',M.WatchBus),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
                result=isr(raw,image,key=='occupied_isr',args.limit)
        q['stages'][key]=result
        q.setdefault('stage_sources',{})[key]={Path(m.__file__).resolve().as_posix():H(Path(m.__file__).read_bytes())
            for m in tuple(sys.modules.values())if getattr(m,'__file__',None)and Path(m.__file__).resolve().is_relative_to(ROOT)and Path(m.__file__).suffix=='.py'}
        q.pop('failure',None);save(q)
    except Exception as e:q['failure']=dict(stage=key,type=type(e).__name__,message=str(e));save(q);raise
    print('FF_EMPTY_SAFETY '+json.dumps(dict(stage=key,passed=True,tested_cuts=result.get('tested_cuts'),vectors=result.get('vectors'),receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
