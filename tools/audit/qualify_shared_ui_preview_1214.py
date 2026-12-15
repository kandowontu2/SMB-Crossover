"""Actual FRC entry and IRQ/NMI proof of the granted shared34-byte worker.

The reference arena supplies the otherwise-omitted STA immediately before
the identical body. This is a fixture-only three-byte prefix, never an
additional production lease or a change to the frozen names implementation.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import compose_shared_ui_preview_1214 as W
import audit_lives_existing_preview_1214 as Existing
import qualify_lives_portrait_isr_1214 as ISR

T=Existing.T
H=lambda b:sha256(b).hexdigest()

def image(raw):return W.compose(W.Names.compose(raw))

def interrupt_pair(c,kind,reference_raw):
    """Keep actual native0 busy reload effects; compare the standard oracle.

    The six-only ISR helper requires ReloadCHRBank to be invariant. Native0
    deliberately clears it in a busy NMI. This worker does not alter that
    publisher, so its exact reference effect is the appropriate obligation.
    Full lives/BGM publication atomicity remains the outer caller's gate.
    """
    if kind=='IRQ'and c.p&4:return dict(masked=True,minimum_SP=c.sp)
    views=[];minimum=255;reload=[]
    for raw in(reference_raw,c.memory.bundle['raw']):
        m=ISR.clone(c.memory);m.bundle=dict(m.bundle,raw=raw)
        cpu=T.N.NesMPU(memory=m,pc=c.pc);cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=c.a,c.x,c.y,c.p,c.sp
        before=T.regs(cpu);live=T.peek(m,0x101+cpu.sp,0x200);smc=T.peek(m,0x15a,0x17b);prior_reload=m[0x146]
        cpu.nmi()if kind=='NMI'else cpu.irq()
        for steps in range(200000):
            if(cpu.pc,cpu.sp)==(c.pc,c.sp):break
            minimum=min(minimum,cpu.sp);assert m[cpu.pc],('Worker ISR BRK',kind,T.point(cpu));cpu.step()
        else:raise AssertionError(('Worker ISR bound',kind,T.point(cpu)))
        assert T.regs(cpu)==before and T.peek(m,0x101+cpu.sp,0x200)==live
        assert T.peek(m,0x15a,0x17b)==smc,('Actual ISR all33SMC',kind,T.point(c))
        views.append((T.peek(m,0,0x17b),T.peek(m,0x101+cpu.sp,0x8000),tuple(map(bytes,m.ram[1:8])),tuple(m.rawtags),
            tuple(m.chr_latches),m.upper,bytes(m.vram),m.ppu_addr,m.toggle,m.buffer,cpu.processorCycles))
        reload.append((prior_reload,m[0x146]))
    assert views[0]==views[1],('Actual standard-reference IRQ/NMI effect',kind,T.point(c))
    return dict(masked=False,minimum_SP=minimum,reload_before_after=reload[1])

def invoke(m,entry,arg,flags,watch=None):
    m[0x16a]=arg;m[0x16c]=entry&255;m[0x16d]=entry>>8
    Base=T.N.NesMPU
    class CPU(Base):
        def step(self):
            if watch:watch(self)
            return super().step()
    cpu=CPU(memory=m,pc=0x15a);cpu.a=0xef;cpu.x=71;cpu.y=109;cpu.p=flags;cpu.sp=224
    cpu.stPushWord(0x5aff);T.execute(cpu,(0x5b00,224))
    return cpu

def one(raw,name):
    source=Existing.post_a1(raw,name);compiled=image(raw);a,b=ISR.clone(source),ISR.clone(source)
    assert T.peek(source,0x169,0x16c)==bytes((0xa9,source[0x16a],0x20)), 'Actual LDA#SafecallA then JSR target entry'
    a.bundle=dict(a.bundle,raw=compiled);b.bundle=dict(b.bundle,raw=compiled)
    # Bus physical ROM reads use the actual bundle raw image. Existing raw
    # aliases must all point to this image; Bus64 has no separate PRG copy.
    at=W.off(111,W.ORIGIN-3);oracle=bytearray(compiled);oracle[at:at+3]=bytes.fromhex('8d6a01')
    a.bundle=dict(a.bundle,raw=bytes(oracle))
    reached=set();counts=Counter();minimum=255;entries=[]
    def watch(c):
        nonlocal minimum
        m=c.memory
        if m.rawtags[1]!=0xef:return
        if c.pc==W.ORIGIN:
            assert c.a==m[0x16a],('Actual FRC Full entry',name,c.a,m[0x16a])
            entries.append((c.a,m[0x16a]))
        if not W.ORIGIN<=c.pc<W.END or c.pc in reached:return
        reached.add(c.pc)
        for kind in('IRQ','NMI'):
            result=interrupt_pair(c,kind,bytes(oracle))
            counts[kind+'_masked'if result['masked']else kind]+=1
            minimum=min(minimum,result['minimum_SP'])
    with T.context():
        old=invoke(a,W.ORIGIN-3,83,0x31)
        new=invoke(b,W.ORIGIN,83,0x31,watch)
    assert entries==[(83,83)],('One actual Full entry',name,entries)
    assert T.regs(old)==T.regs(new),('Public AXYP/SP/PC',name,T.regs(old),T.regs(new))
    # Both bodies occupy the SAME addresses. Only the reference's first
    # absolute store is additional; all nested return words/typed frames
    # are therefore the real candidate's exact words.
    assert old.processorCycles-new.processorCycles==4,('Only identical store cost',name,old.processorCycles,new.processorCycles)
    assert T.peek(a,0,0x17b)==T.peek(b,0,0x17b)
    assert T.peek(a,0x1e1,0x8000)==T.peek(b,0x1e1,0x8000),('All persistent native state/live caller stack',name)
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('All7 actor/music WRAM banks',name)
    assert a.vram==b.vram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    assert not a.blocked and not b.blocked
    return dict(passed=True,entry_A_and_SafecallA=83,reached_heads=len(reached),ISR_counts=dict(counts),minimum_SP=minimum,
        reference_cycles=old.processorCycles,candidate_cycles=new.processorCycles,
        public_AXYP_live_stack_all_SMC_native_state_actor_music_maps_text_OAM_exact=True,
        entry_opcode_binding='ActualRAM0169=LDA#SafecallA,016B=JSRtarget. The JSR changes only its return stack; actualIRQ/NMI preserve rawA and all33SMC. Therefore A==016A holds for every8-bit argument and incomingP, not only the observed83.',
        reference='Fixture-onlySTA016A atBF95 then identical candidate bodyBF98; no production claim onBF95..BF98.',
        scope='Genuine current selected menu/Start/post-A1 initialized fixture. Exact standard-reference ISR effects include inherited native0 busy Reload clear. This qualifies the omitted identical-value store and typed worker transport; outer lives/BGM publication atomicity and arbitrary tuples are not qualified.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('names',nargs='*');a=ap.parse_args()
    raw=W.Base.ROM.read_bytes();compiled=image(raw);p=W.program();path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    key='shared_ui_preview_transport_1214';q=outer.get(key,{})
    if q.get('candidate_SHA256')!=H(compiled):q=dict(rows={})
    q.update(parent_SHA256=H(raw),candidate_SHA256=H(compiled),source_SHA256=H(Path(__file__).read_bytes()),
        composer_source_SHA256=H(Path(W.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,
        finite_owner_scope=True,source_qualified=False)
    outer[key]=q
    for name in a.names or('MARIO','ROGUE DAWN','QUICK MAN','KARNOV','DONKEY KONG','THOMAS','METAL STORM','BURNS','ARTHUR'):
        q['rows'][name]=one(raw,name);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('SHARED_UI_TRANSPORT',name,json.dumps(q['rows'][name],separators=(',',':')),flush=True)
    q['source_qualified']=all(r['passed']for r in q['rows'].values())and len(q['rows'])>=9
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')

if __name__=='__main__':main()
