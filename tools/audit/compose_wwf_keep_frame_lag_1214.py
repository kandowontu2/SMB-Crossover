"""Private WWF retained-context experiment; no ROM writer or emulator.

Keep the existing19-byte protected hardware frame during active workers.
The helper preserves its original post-call AXYP, including its virtual X
value, without copying the frame into the now-retired21-byte C2 buffer.
Stack headroom and interruption checks are explicit separate gates.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from collections import Counter
import argparse,json

import study_shared_main_calls_1203 as Main
from py65.devices.mpu6502 import MPU
from py65.assembler import Assembler

T=Main.T;ROOT=Path(__file__).resolve().parents[2]
PARENT='5de928e2aa2ef4737eee1b2c3e13873a7aec9788501a084c6fa96dd8d43aa9c9'
CANDIDATE='50e6ecdeee6e05a04710e9868b595a8c439363faefa2318b90f9cbf06dfab7a9'
H=lambda b:sha256(b).hexdigest()
off=lambda pc:16+96*8192+(pc&8191)
OLD=bytes.fromhex('baa000bd010199c5dfe8c8c01590f4caca9aadc5df9d0101adc6df9d020160')


@lru_cache(None)
def program():
    asm=Assembler(MPU());code=bytearray();pc=0xb9b3
    for text in ['TSX']+['INX']*19+['LDY #$15','LDA $00ef,X','SEC','RTS']:
        # The absolute-X form deliberately crosses0100. py65 otherwise
        # shortens00EF into zero-page-X, whose wrap would read another byte.
        blob=bytes((0xbd,0xef,0))if text=='LDA $00ef,X'else asm.assemble(text,pc=pc)
        code.extend(blob);pc+=len(blob)
    assert len(code)==27
    code=bytes(code).ljust(len(OLD),b'\xea')
    return ((0xb9b3,OLD,code),
            (0xb3ef,bytes.fromhex('dcb9'),bytes.fromhex('34b9')),
            (0xb43c,bytes.fromhex('d2b9'),bytes.fromhex('24b6')),
            (0xb622,bytes.fromhex('d2b9'),bytes.fromhex('24b6')))


def transform(raw,reverse=False):
    """Change only the four owned envelopes; repeated application is inert.

    Uniform old/new envelopes admit disjoint later composers. A partial
    WWF install or any foreign byte inside an envelope is rejected.
    """
    states=[]
    for pc,old,new in program():
        actual=raw[off(pc):off(pc)+len(old)]
        assert actual in(old,new),('Foreign WWF envelope',hex(pc),actual.hex())
        states.append(actual==new)
    assert len(set(states))==1,('Partial WWF keep-frame installation',states)
    if states[0]==(not reverse):return bytes(raw)
    image=bytearray(raw)
    for pc,old,new in program():
        image[off(pc):off(pc)+len(old)]=old if reverse else new
    return bytes(image)


def compose(raw,expected_parent=PARENT):
    image=transform(raw)
    if expected_parent is not None:
        assert H(transform(image,True))==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
    return image


def inverse(image,expected_parent=PARENT):
    raw=transform(image,True)
    if expected_parent is not None:
        assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
    return raw


def helper(raw,image):
    cases=0;savings=Counter()
    for sp in(0x80,0xa0,0xc0,0xe0):
        for flags in range(256):
            pair=[]
            for source in(raw,image):
                m=bytearray((a*37+flags*19)&255 for a in range(65536))
                m[0xa000:0xc000]=source[off(0xa000):off(0xa000)+8192]
                c=MPU(memory=m,pc=0xb9b3);c.a,c.x,c.y,c.p,c.sp=0x93,0x67,0x55,flags,sp
                m[0x101+sp]=0xff;m[0x102+sp]=0x5a
                for _ in range(200):
                    if c.pc==0x5b00:break
                    c.step()
                else:raise AssertionError('Helper bound')
                pair.append((c,m))
            a,b=(r[0]for r in pair)
            assert(a.a,a.x,a.y,a.p,a.pc)==(b.a,b.x,b.y,b.p,b.pc),('Raw helper AXYP/PC',sp,flags)
            assert a.sp==b.sp+19
            assert pair[0][1][0xdfc7:0xdfda]==pair[1][1][0x101+b.sp:0x114+b.sp]
            assert pair[0][1][0x101+a.sp:0x200]==pair[1][1][0x101+a.sp:0x200]
            savings[a.processorCycles-b.processorCycles]+=1;cases+=1
    return dict(passed=True,cases=cases,all256_raw_P=True,saving_histogram=dict(savings),
                original_raw_AXYP_PC_exact=True,hardware_frame_retained19bytes=True,
                old_buffer_context_matches_retained_hardware_frame=True)


def normal(m):
    s=list(T.J.state(m));private=[bytearray(v)for v in s[3]]
    if T.N.get(m,'SelectedCharacter')==29:private[2][0x1fc5:0x1fda]=bytes(21)
    s[3]=tuple(map(bytes,private));return tuple(s)


class Trace(Main.Calls):
    def __init__(self,new):super().__init__();self.new=new;self.removed=[]
    def run(self,c,stop):
        m=c.memory
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:
                self.end=T.regs(c);m.joint_last_Main=self.end;return
            self.minimum=min(self.minimum,c.sp)
            old_store=not self.new and T.point(c)in((0xe0,0xb9b9),(0xe0,0xb9d8))
            before=len(m.ram_writes);c.step()
            if old_store:
                assert len(m.ram_writes)==before+1
                row=m.ram_writes[before];assert row[0]==2 and 0x1fc5<=row[1]<0x1fda
                self.removed.append((before,row))
        raise AssertionError('Actual WWF Main bound')


def run(output):
    raw=inverse(T.ROM.read_bytes(),PARENT);image=compose(raw,PARENT)
    assert H(image)==CANDIDATE and inverse(image,PARENT)==raw
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,Mesen=False,
           ROM_files=0,new_RAM=0,retired_context_half_open=[0xdfc5,0xdfda],families=[],
           journal=[dict(PC=pc,before=a.hex(),after=b.hex())for pc,a,b in program()],
           bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,Main.__file__)})
    path=output/'receipt.json';combined=json.loads(path.read_bytes())
    combined['WWF_keep_frame_trial']=q
    def save():path.write_text(json.dumps(combined,separators=(',',':'))+'\n')
    q['helper']=helper(raw,image);save();print('WWF_KEEP_FRAME_CANDIDATE',q['candidate_SHA256'],q['helper'],flush=True)
    try:
        with T.context():
            for name in('HULK HOGAN','TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT'):
                pair=[T.Q.P.start(source,name)for source in(raw,image)]
                assert normal(pair[0])==normal(pair[1]),(name,'Cold state')
                costs=Counter();minimum=[255,255]
                for phase,pad in(('idle',0),('walk',1),('attack',64),('jump',129),('release',0)):
                    for tick in range(4):
                        traces=[Trace(False),Trace(True)]
                        clocks=[T.B.main_step(m,pad,t)for m,t in zip(pair,traces)]
                        assert normal(pair[0])==normal(pair[1]),(name,phase,tick,'Application state except retired context')
                        assert traces[0].end==traces[1].end,(name,phase,tick,'Raw endpoint registers')
                        assert T.peek(pair[0],0x100,0x17b)==T.peek(pair[1],0x100,0x17b),(name,phase,tick,'Native queues/SMC')
                        for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log'):
                            assert getattr(pair[0],field)==getattr(pair[1],field),(name,phase,tick,field)
                        removed=dict(traces[0].removed)
                        assert [r for i,r in enumerate(pair[0].ram_writes)if i not in removed]==pair[1].ram_writes
                        assert clocks[0][1]==clocks[1][1]
                        for i,t in enumerate(traces):minimum[i]=min(minimum[i],t.minimum)
                        costs[clocks[0][0]-clocks[1][0]]+=1
                q['families'].append(dict(name=name,Main_pairs=20,source_savings=dict(costs),minimum_SP=minimum))
                save();print('WWF_KEEP_FRAME_FAMILY',name,dict(costs),minimum,flush=True)
        q['passed']=True
        q['scope']='Private performance and stack-headroom experiment only. RetiredDFC5 context reader/caller closure, busyNMI/IRQ at deeper worker stack, foreign controls and native cadence remain unqualified.'
    except BaseException as error:q['failure']=repr(error);raise
    finally:save()


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    run(ap.parse_args().output)
