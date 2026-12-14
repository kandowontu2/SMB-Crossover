"""Current CF constructor/retire, raw-P and real interrupt supplement.

Normal initialized typed CF producers only. Immutable header-tail corruption
is excluded; this never substitutes arbitrary corrupt-tail acceptance tests
for the actual full-copy/readback and validity-last producer contract.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,inspect
from py65.devices.mpu6502 import MPU

import compose_cf_header_lag_1214 as C
import check_kirby_joint_irq_1211 as IRQ

T=C.T;Profile=C.Profile;N=T.N;H=lambda b:sha256(b).hexdigest()
SOURCE=inspect.getsource(IRQ.vector).replace('def vector(', 'main_vector = None\ndef main_vector(')
SOURCE=SOURCE.replace('T.execute(c,(0x5b00,224),bound=500000)',
                      'T.execute(c,(reference.pc,reference.sp),bound=500000)')
SOURCE=SOURCE.replace('0x17b<=a<0x1e1','0x17b<=a<0x101+reference.sp')
SOURCE=SOURCE.replace('T.peek(m,0x1e1,0x200)==T.peek(ref,0x1e1,0x200)',
                      'T.peek(m,0x101+reference.sp,0x200)==T.peek(ref,0x101+reference.sp,0x200)')
_space=dict(vars(IRQ));exec(SOURCE,_space);main_vector=_space['main_vector']


class Monitor(Profile.Bus64):
    def __init__(self,*args,**kwargs):
        self.header_events=[];self.header_violations=[];self.copy_publications=[]
        super().__init__(*args,**kwargs)
    def __setitem__(self,at,value):
        bank=None
        if isinstance(at,int):
            if 0x8000<=at<=0xffff:
                tag=self.rawtags[(at-0x8000)//8192]
                if not tag&128:bank=tag&7
            elif 0x6000<=at<0x8000:bank=self.low_bank
        offset=at&8191 if bank is not None else None
        if bank==2 and 0x1fe0<=offset<0x1ff0:
            valid=self.ram[2][0x1fe0]==167 and self.ram[2][0x1fe1]==31
            if valid and offset!=0x1fe0 and self.ram[2][offset]!=(value&255):
                self.header_violations.append((at,value))
            self.header_events.append((offset,value&255,valid))
        out=super().__setitem__(at,value)
        if bank==2 and offset==0x1fe0 and value==167 and self.ram[2][0x1fe1]==31:
            raw=self.bundle['raw'];cookie=bytearray(raw[573373:573389]);cookie[2]=(N.get(self,'FmGroups')>>3)&3
            assert bytes(self.ram[2][0x1fe0:0x1ff0])==cookie,'Full CF cookie publication'
            payload=bytearray(b''.join(self.ram[1:4]));start=8192+0x1fe0
            payload[start:start+16]=raw[C.PAYLOAD+start:C.PAYLOAD+start+16]
            assert bytes(payload)==raw[C.PAYLOAD:C.PAYLOAD+C.BYTES],'All24KiB at validity commit'
            assert any(o==0x1fe0 and v==0 for o,v,live in self.header_events[:-1]),'No prior invalidation'
            assert self.ppu_reads>=2*C.BYTES,'Full source copy and PPU readback'
            self.copy_publications.append(dict(cookie=cookie.hex(),PPUDATA_reads=self.ppu_reads,all24576_payload_bytes_exact=True))
        return out


def raw_flags(raw,image):
    cases=0;hist=Counter()
    for variant in range(4):
        for flags in range(256):
            for kind in('outer','inner'):
                result=[]
                for source in(raw,image):
                    m=bytearray(65536)
                    if kind=='outer':
                        m[0xa000:0xc000]=source[16+69*8192:16+70*8192]
                        m[0xc000:0xe000]=source[C.PAYLOAD+8192:C.PAYLOAD+16384]
                        m[0xdfe0:0xdff0]=source[573373:573389];m[0xdfe2]=variant
                        m[0x6002]=31;m[0x5fe8]=variant<<3;m[0x7da1]=0xd8
                        c=MPU(memory=m,pc=0xbf47);c.sp=224;c.stPushWord(0x5aff);stop=(0x5b00,224)
                    else:
                        m[0xa000:0xc000]=source[C.PAYLOAD+8192:C.PAYLOAD+16384]
                        m[0xc000:0xe000]=source[16+78*8192:16+79*8192]
                        m[0xbfe0:0xbff0]=source[573373:573389];m[0xbfe2]=variant
                        c=MPU(memory=m,pc=0xbe8f);c.sp=224;stop=(0xbea0,224)
                    c.a,c.x,c.y,c.p=0xce,71,109,flags
                    for _ in range(1000):
                        if(c.pc,c.sp)==stop:break
                        assert m[c.pc];c.step()
                    else:raise AssertionError(('Raw header leaf bound',kind,variant,flags,hex(c.pc)))
                    result.append((c,m))
                a,b=(x[0]for x in result)
                assert T.regs(a)==T.regs(b),(kind,variant,flags,'raw AXYP/SP/PC')
                assert result[0][1][0x100:0x17b]==result[1][1][0x100:0x17b]
                assert result[0][1][0x101+a.sp:0x200]==result[1][1][0x101+b.sp:0x200]
                hist[a.processorCycles-b.processorCycles]+=1;cases+=1
    assert hist=={228:2048}
    return dict(passed=True,cases=cases,all256P_both_loops_all4_variants=True,
                complete_outer_return_and_inner_prevariant_AXYP_SP_PC_exact=True,savings=dict(hist),
                corrupt_immutable_tail_gate=False)


class Trace:
    def __init__(self,watch=None):self.watch=watch;self.end=None;self.cpu=None;self.minimum=255
    def run(self,c,stop):
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:
                self.end=T.regs(c);self.cpu=c;c.memory.joint_last_Main=self.end;return
            self.minimum=min(self.minimum,c.sp)
            if self.watch:self.watch(c)
            c.step()
        raise AssertionError('Current CF Main bound')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    path=args.output/'receipt.json';aggregate=json.loads(path.read_bytes());trial=aggregate['CF_header_trial']
    raw=C.inverse(T.ROM.read_bytes());image=C.compose(raw)
    assert trial['passed'] and len(trial['families'])==4 and trial['candidate_SHA256']==H(image)
    assert C.compose(image)==image and C.inverse(raw)==raw and C.inverse(image)==raw
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,Mesen=False,ROM_files=0,
           rows=[],raw_flags=raw_flags(raw,image),bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,C.__file__,Profile.__file__,IRQ.__file__)},
           actual_Main_IRQ_observer_SHA256=H(SOURCE.encode()))
    aggregate['CF_header_qualification']=q
    def save():path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    save();print('CF_HEADER_RAW_FLAGS_PASS',q['raw_flags']['cases'],flush=True)
    with T.context(),patch.object(T.W,'ControllerBus',Monitor),patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi):
        for name in('BURNS','SMITH','IRON','BEANS'):
            m=T.Q.P.start(image,name)
            assert m.copy_publications and not m.header_violations
            for _ in range(4):T.clear(m);T.B.main_step(m,0,Trace())
            seed=N.fork(m);T.clear(m);reference=Trace();T.B.main_step(m,192,reference)
            seen=set();cuts=[];busy=[]
            def watch(c):
                tag,pc=T.point(c)
                outer=tag==0xc5 and 0xbf72<=pc<=0xbf91
                inner=tag==2 and 0xbe8f<=pc<=0xbead
                if not(outer or inner):return
                key=tag,pc,c.sp,c.x,bool(c.p&4)
                if key in seen:return
                seen.add(key)
                if not c.p&4:
                    for pending in(0,128):cost,_=main_vector(c,pending,reference.cpu);assert cost==120
                    cuts.append((tag,pc,c.sp,c.x,c.p))
                kind='outer'if outer else'inner'
                if kind not in [b['kind']for b in busy]:
                    d=IRQ.clone(c);dm=d.memory;before=T.regs(d)
                    live=T.peek(dm,0x101+d.sp,0x200);smc=T.peek(dm,0x15a,0x17b)
                    actor=tuple(bytes(v)for v in dm.ram[1:4]);resume=d.pc,d.sp;minimum=d.sp
                    assert N.get(dm,'NmiDisable')&128;d.nmi()
                    for _ in range(500000):
                        if(d.pc,d.sp)==resume:break
                        minimum=min(minimum,d.sp);d.step()
                    else:raise AssertionError(('CF busy NMI bound',name,kind))
                    assert T.regs(d)==before and T.peek(dm,0x101+d.sp,0x200)==live
                    assert T.peek(dm,0x15a,0x17b)==smc and tuple(bytes(v)for v in dm.ram[1:4])==actor
                    assert not dm.header_violations and minimum>=0x7b and not dm.blocked
                    T.execute(d,(reference.cpu.pc,reference.cpu.sp),bound=500000)
                    assert not dm.header_violations and not dm.blocked
                    busy.append(dict(kind=kind,point=(tag,pc),entry_SP=resume[1],minimum_SP=minimum,
                                     interrupted_raw_AXYP_SP_PC_live_frame_SMC_exact=True,all24576_actor_WRAM_bytes_unchanged=True,
                                     real_current_music_busy_NMI_and_resumed_Main=True))
            T.clear(seed);replay=Trace(watch);T.B.main_step(seed,192,replay)
            assert replay.end==reference.end and T.J.state(seed)==T.J.state(m)
            assert len(busy)==2 and cuts and not m.header_violations and not seed.header_violations
            old_header=bytes(m.ram[2][0x1fe0:0x1ff0]);T.clear(m)
            retire=N.invoke(m,'CfRetire')
            assert m.ram[2][0x1fe0]==0 and bytes(m.ram[2][0x1fe1:0x1ff0])==old_header[1:]
            assert not m.header_violations and not m.blocked
            q['rows'].append(dict(name=name,full_copy_publications=m.copy_publications,header_violations=[],
                                  Main_minimum_SP=reference.minimum,IRQ_vectors=2*len(cuts),IRQ_cuts=cuts,
                                  busy_NMI=busy,real_retire_magic_cleared=True,retire=retire))
            save();print('CF_HEADER_QUALIFIED_FAMILY',name,2*len(cuts),flush=True)
    q['passed']=True;q['scope']='Actual current4-class verified24KiB constructor, full16-byte commit with magic last, unchanged live header metadata and actual retirement, all256 rawP both loop leaves, real unmasked IRQ cuts and current-music busy NMI at outer/inner checks. Initialized typed CF producers only; arbitrary corrupted immutable tails/old savestates are excluded.'
    save();print('CF_HEADER_QUALIFICATION_COMPLETE',flush=True)


if __name__=='__main__':main()
