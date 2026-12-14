"""Private typed CF tail transport experiment; no ROM/emulator writer.

Only the authenticated C2 private resolver's return uses this tail. Its
actual D7/SFC context supplies entry A/NZ from016A, a live016E return, and
the enclosing SFC owns A restoration. Generic/public CfCallA stays intact.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
import study_cf_main_hot_lag_1214 as Profile

T=Profile.Main.T;N=T.N;H=lambda b:sha256(b).hexdigest()
PARENT='0371b08c6c9f804914af54f1ad8fe98f4949fe74791eafef517e48071a2323a2'
PAYLOAD=2006032;BYTES=24576;ENTRY=PAYLOAD+8192+0x1f91;TAIL=PAYLOAD+8192+0x1ff0
OLD_PAYLOAD='e74e81184f7b8d9ea2a812e0973ee54d9787af7d5d9b2b0392ade22cc331974a'
OLD_COOKIE=bytes.fromhex('a71f0005e74e81184f7b8d9ea2a812e0')
CODE=bytes.fromhex('a9038d45018d1551ad6a016cecc2')


def program(raw):
    packet=bytearray(raw[PAYLOAD:PAYLOAD+BYTES]);assert len(packet)==BYTES and len(CODE)==14
    for at,old,new in((ENTRY,b'\x4c\x0b\xca',b'\x4c\xf0\xdf'),(TAIL,bytes(14),CODE)):
        start=at-PAYLOAD;assert packet[start:start+len(old)]in(old,new)
        packet[start:start+len(old)]=old
    assert H(packet)==OLD_PAYLOAD
    packet[ENTRY-PAYLOAD:ENTRY-PAYLOAD+3]=bytes.fromhex('4cf0df')
    packet[TAIL-PAYLOAD:TAIL-PAYLOAD+14]=CODE
    cookie=bytes.fromhex('a71f0005')+sha256(packet).digest()[:12]
    return ((ENTRY,bytes.fromhex('4c0bca'),bytes.fromhex('4cf0df')),(TAIL,bytes(14),CODE),
            (573373,OLD_COOKIE,cookie),(642966,OLD_COOKIE,cookie))


def transform(raw,reverse=False):
    edits=program(raw);states=[]
    for at,old,new in edits:
        got=raw[at:at+len(old)];assert got in(old,new),('Foreign CF tail envelope',at,got.hex())
        states.append(got==new)
    assert len(set(states))==1,('Partial CF private tail layer',states)
    if states[0]==(not reverse):return bytes(raw)
    image=bytearray(raw)
    for at,old,new in edits:image[at:at+len(old)]=old if reverse else new
    return bytes(image)


def compose(raw):
    image=transform(raw);assert H(transform(image,True))==PARENT;return image


def inverse(image):
    raw=transform(image,True);assert H(raw)==PARENT;return raw


class Guard(Profile.Bus64):
    def __init__(self,*args,**kwargs):
        self.cf_guard=False;self.cf_point=None;self.cf_fetch=None;self.cf_fresh={0x2ef:False,0x2f0:False};self.cf_reads=Counter()
        super().__init__(*args,**kwargs)
    def physical(self,at):
        if not isinstance(at,int):return None
        if 0x8000<=at<=0xffff:
            tag=self.rawtags[(at-0x8000)//8192]
            return None if tag&128 else(tag&7,at&8191)
        if 0x6000<=at<0x8000:return self.low_bank,at&8191
        return None
    def __getitem__(self,at):
        physical=self.physical(at)
        if self.cf_guard and physical is not None and physical[0]==2:
            offset=physical[1]
            if offset in(0x2ef,0x2f0):
                assert self.cf_point in((2,0xca20),(2,0xca24),(2,0xca3a),(2,0xca3e)),('External CF temporary reader',self.cf_point,at)
                assert self.cf_fresh[offset],('CF temporary read before fresh write',self.cf_point,at)
                self.cf_reads[self.cf_point,offset]+=1
            if 0x1ff0<=offset<0x1ffe:
                assert self.cf_fetch and self.cf_point[0]==2 and self.cf_fetch[0]<=at<self.cf_fetch[1],('CF unused tail data reader',self.cf_point,at)
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if self.cf_guard:
            physical=self.physical(at)
            if physical in((2,0x2ef),(2,0x2f0)):self.cf_fresh[physical[1]]=True
        return super().__setitem__(at,value)


class CPU(T.AuditCPU):
    def step(self):
        m=self.memory
        if isinstance(m,Guard):
            m.cf_point=T.point(self)
            if m.cf_point==(2,0xca0b):m.cf_fresh={0x2ef:False,0x2f0:False}
            m.cf_fetch=self.pc,self.pc+1
            op=m[self.pc];mode=self.disassemble[op][1]
            m.cf_fetch=self.pc,self.pc+T.SIZES.get(mode,1)
        try:return super().step()
        finally:
            if isinstance(m,Guard):m.cf_fetch=None


def normal(m):
    q=list(T.J.state(m));private=[bytearray(v)for v in q[3]]
    private[2][0x1f91:0x1f94]=bytes.fromhex('4c0bca')
    private[2][0x1ff0:0x1ffe]=bytes(14)
    private[2][0x1fe4:0x1ff0]=OLD_COOKIE[4:]
    private[2][0x2ef:0x2f1]=bytes(2)
    q[3]=tuple(map(bytes,private));return tuple(q)


class Trace(Profile.Main.Calls):
    def __init__(self,new):
        super().__init__();self.new=new;self.private=[];self.removed_RAM=[];self.removed_IO=[];self.private_calls=0
    def run(self,c,stop):
        m=c.memory
        for _ in range(2500000):
            if(c.pc,c.sp)==stop:
                assert not self.private;self.end=T.regs(c);m.joint_last_Main=self.end;return
            while self.private and(c.pc,c.sp)==self.private[-1]['return']:self.private.pop()
            point=T.point(c)
            if point==(2,0xdf91):
                ret=(list.__getitem__(m,0x101+c.sp)|list.__getitem__(m,0x102+c.sp)<<8)+1
                assert ret==0x16e and m.rawtags[1]==0xd7 and list.__getitem__(m,0x145)==0xd7
                assert c.a==list.__getitem__(m,0x16a) and c.p&0x82==((c.a&128)|(2 if c.a==0 else 0))
                assert m.ram[2][0x2ee]==3
                self.private.append(dict(return_=(ret,(c.sp+2)&255),SP=c.sp))
                self.private[-1]['return']=self.private[-1].pop('return_');self.private_calls+=1
            frame=self.private[-1]if self.private else None
            old_temp=(not self.new and frame and point[0]==2 and
                ((c.pc in(0xca0b,0xca10)and c.sp==frame['SP'])or(c.pc in(0xca2b,0xca30)and c.sp==frame['SP']-1)))
            old_map=(not self.new and frame and point==(2,0xca37)and c.sp==frame['SP'])
            beforeRAM=len(m.ram_writes);beforeIO=len(m.joint_io_writes)
            self.minimum=min(self.minimum,c.sp);c.step()
            if old_temp:
                assert len(m.ram_writes)==beforeRAM+1 and m.ram_writes[-1][:2]in((2,0x2ef),(2,0x2f0))
                self.removed_RAM.append(beforeRAM)
            if old_map:
                assert len(m.joint_io_writes)==beforeIO+1 and m.joint_io_writes[-1]==(0x5115,0xd7)
                self.removed_IO.append(beforeIO)
        raise AssertionError('CF private tail Main bound')


def run(output):
    raw=inverse(T.ROM.read_bytes());image=compose(raw)
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,Mesen=False,ROM_files=0,new_RAM=0,
           reused_C2_padding=[0xdff0,0xdffe],retired_observations=[0xc2ef,0xc2f0],families=[],
           journal=[dict(offset=at,before=a.hex(),after=b.hex())for at,a,b in program(raw)],
           source_SHA256=H(Path(__file__).read_bytes()),profile_source_SHA256=H(Path(Profile.__file__).read_bytes()))
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['CF_private_tail_trial']=q
    def save():path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    save();print('CF_PRIVATE_TAIL_CANDIDATE',q['candidate_SHA256'],flush=True)
    with T.context(),patch.object(T.W,'ControllerBus',Guard),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Profile.normal_nmi):
        for name in('BURNS','SMITH','IRON','BEANS'):
            pair=[T.Q.P.start(source,name)for source in(raw,image)]
            assert normal(pair[0])==normal(pair[1]),(name,'Cold state')
            for m in pair:m.cf_guard=True;m.ram[2][0x2ef:0x2f1]=bytes.fromhex('9357')
            costs=Counter();private=Counter();minimum=[255,255]
            for phase,pad in(('idle',0),('walk',1),('attack',64),('B+A',192),('release',0)):
                for tick in range(4):
                    for m in pair:T.clear(m)
                    traces=[Trace(False),Trace(True)];clocks=[T.B.main_step(m,pad,t)for m,t in zip(pair,traces)]
                    assert normal(pair[0])==normal(pair[1]),(name,phase,tick,'Retained state')
                    assert traces[0].end==traces[1].end and clocks[0][1]==clocks[1][1],(name,phase,tick,'Raw endpoint/NMI')
                    assert T.peek(pair[0],0x100,0x17b)==T.peek(pair[1],0x100,0x17b),(name,phase,tick,'Native queues/33SMC')
                    sp=traces[0].end[4];assert T.peek(pair[0],0x101+sp,0x200)==T.peek(pair[1],0x101+sp,0x200)
                    for field in('joint_reads','joint_oam_dma','ppu_log'):
                        assert getattr(pair[0],field)==getattr(pair[1],field),(name,phase,tick,field)
                    assert [v for i,v in enumerate(pair[0].ram_writes)if i not in traces[0].removed_RAM]==pair[1].ram_writes
                    assert [v for i,v in enumerate(pair[0].joint_io_writes)if i not in traces[0].removed_IO]==pair[1].joint_io_writes
                    assert traces[0].private_calls==traces[1].private_calls
                    costs[clocks[0][0]-clocks[1][0]]+=1;private[traces[0].private_calls]+=1
                    for i,t in enumerate(traces):minimum[i]=min(minimum[i],t.minimum)
            q['families'].append(dict(name=name,Main_pairs=20,savings=dict(costs),private_calls_per_Main=dict(private),minimum_SP=minimum,
                                     source_SFC_return_A_and_NZ_invariants=True,temporary_reads_fresh_CA_only=True,tail_data_readers=0))
            save();print('CF_PRIVATE_TAIL_FAMILY',name,dict(costs),dict(private),minimum,flush=True)
    q['passed']=True;q['scope']='Private80 paired current Main/NMI comparisons with real music. Entry016E/SafecallA/NZ and scratch fresh-read/unused-tail guards pass. General typed lifetime, real IRQ/busyNMI and native controls remain separate gates.'
    save();print('CF_PRIVATE_TAIL_TRIAL_COMPLETE',flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);run(ap.parse_args().output)
