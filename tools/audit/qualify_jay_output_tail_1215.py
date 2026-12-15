"""Finite actual-caller and lifetime gates for the same-1KiB output tail.

Uses the current initialized eight-WRAM source machine. No synthetic stream,
new memory owner, unmasked IRQ or extra secondary-mount guarantee is asserted.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from types import SimpleNamespace
from collections import Counter
import argparse,json
import compose_jay_output_tail_1215 as C
import qualify_jay_steve_byte_group_1215 as Q
import check_shared_tail_residency_1130 as Residency

S,T,N,W=Q.S,Q.T,Q.N,Q.W
H=lambda b:sha256(b).hexdigest()
FIELDS=C.Build.FIELDS
DEST=set(FIELDS.values())

def static(raw,image):
    old=C.P.inspect(raw);new=C.inspect(image);a=old['header'];b=C.P.P.carrier(image)[:1024]
    assert new['decoded']==old['decoded'] and new['encoded']==old['encoded']
    for lo,hi in ((0,0x36),(0x3b,0x50),(0x1b4,0x1ff),(0x20c,0x261),(0x2d3,0x39d),(0x3ad,0x400)):
        # The scalar-field operands in these blocks intentionally change.
        permitted=set()
        for pc,source,dest in new['relocated_operands']:permitted.update((pc-0xb800+1,pc-0xb800+2))
        assert all(a[i]==b[i]or i in permitted for i in range(lo,hi)),(lo,hi)
    assert a[0x2e7:0x39d]==b[0x2e7:0x39d],'Original raw/page tables and all22 scatter rows'
    assert a[0x1b4:0x1ff]==b[0x1b4:0x1ff].replace(b'\x8f\xba',b'\xcc\xba'), 'Only SavedSP operand may change in failure/commit tail'
    assert Q.header_leaf(image,(C.NEW_COOKIE,C.NEW_COOKIE))
    assert not Q.header_leaf(image,(C.P.NEW_COOKIE,C.P.NEW_COOKIE))
    for bank in (0,1):
        for i in range(4):
            pair=[bytearray(C.NEW_COOKIE),bytearray(C.NEW_COOKIE)];pair[bank][i]^=1
            assert not Q.header_leaf(image,pair)
    heads=C.Build.Base.graph(b);oldheads=C.Build.Base.graph(a)
    refs={hex(at):[]for at in DEST}
    for pc,op in heads.items():
        if len(op)==3 and int.from_bytes(op[1:],'little')in DEST:
            refs[hex(int.from_bytes(op[1:],'little'))].append([pc,op.hex()])
    assert all(refs.values()) and not DEST&heads.keys()
    assert all(int.from_bytes(op[1:],'little')not in FIELDS for op in heads.values()if len(op)==3)
    external=[]
    for pc,op in heads.items():
        if op[0]in (0x20,0x4c):
            target=int.from_bytes(op[1:],'little')
            if not 0xb800<=target<0xbc00:external.append([pc,target])
    oldexternal=[[pc,int.from_bytes(op[1:],'little')]for pc,op in oldheads.items()
        if op[0]in(0x20,0x4c)and not 0xb800<=int.from_bytes(op[1:],'little')<0xbc00]
    assert sorted(external)==sorted(oldexternal)==sorted([[0xb802,0x80c2],[0xb833,0x15a],[0xb8e3,0x15a]]),external
    public=[];table=image[16+79*8192:16+80*8192]
    for row in range(144):
        i=table[0x1975+row];tag=table[0x1a33+i];pc=table[0x18e5+row]|table[0x1a05+i]<<8
        if tag==1 and 0xb800<=pc<0xbc00:public.append([row,pc])
    rda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            if image[bo+i]==1 and 0xb8<=image[ho+i]<=0xbb:rda.append([kind,i])
    assert not public and not rda
    # The raw path enters the counter with equal-CMP C1. PutByte owns C0.
    assert b[0x91:0xa7]==a[0x91:0xa7] and b[0x28c:0x28f]==bytes.fromhex('4cbeba')
    assert b[0x2be]==0x18 and b[0x2bf:0x2d3]==C.Build.B.Assemble.assemble(C.Build.COUNTER,0xbabf)[0]
    return dict(passed=True,scalar_relocation={hex(k):hex(v)for k,v in FIELDS.items()},scalar_static_references=refs,
        old_CFG_heads=len(oldheads),new_CFG_heads=len(heads),external_edges=external,
        public144_RDA224_direct_private_targets=[public,rda],
        unchanged='8763 encoded bytes, BA0C physical reader/map,22scatter rows, store/readback instructions except the declared2-byte move, independent two-pass and full16 commit/failure tails',
        warm_leaf_cases=10,revision='AA102013 changes the complete first4-byte warm key in all3source views; AA102010 cache is rejected.',
        secondary_mount_scope='Original1024-byte secondary mount unchanged; no new readback guarantee or execution outsideB800..<BC00.',
        counter_scope='Prior65536-state count proof reused; newC0 tail returns to parser or row continuation, rawC1 JSR returns unchanged. Dynamic caller checks are separate.')

class Bus(Q.Bus):
    scalar_active=False
    scalar_initialized=None
    scalar_reads=None
    scalar_writes=None

def probe(c,variant):
    # Vary Y as well as the earlier A/X/C/V classes. The current busy ISR
    # must preserve the raw interrupted tuple at the new Y0 producer.
    source=c if not variant else SimpleNamespace(memory=c.memory,pc=c.pc,a=c.a,x=c.x,y=c.y^0x55,p=c.p,sp=c.sp)
    return Q.probe(source,variant)

def reached(image,interrupts):
    Base=S.CPU;rows=[];seen=set();minimum=255;names=[];scalar_rows=[];calls=Counter()
    head=C.P.P.carrier(image)[:1024];heads=C.Build.Base.graph(head)
    old=C.Build.Base.graph(C.P.P.carrier(C.inverse(image))[:1024])
    changed={pc for pc,op in heads.items()if old.get(pc)!=op}
    # Include caller boundaries for C-tail routing and Y-owned loop lifetime.
    changed.update((0xb850,0xb8a2,0xb8a5,0xb91e,0xb932,0xb951,0xb954,0xb995,0xb998,0xba0c,0xba36,0xba61,0xba8c,0xba91,0xba98,0xbabe,0xbabf,0xbbad))
    class CPU(Base):
        def step(self):
            nonlocal minimum
            m=self.memory
            if isinstance(m,Bus)and m.rawtags[1]==1:
                pc=self.pc
                if pc==0xb850:
                    m.scalar_active=True;m.scalar_initialized=set();m.scalar_reads=Counter();m.scalar_writes=Counter()
                if m.scalar_active and pc in heads:
                    op=heads[pc]
                    if len(op)==3 and int.from_bytes(op[1:],'little')in DEST:
                        at=int.from_bytes(op[1:],'little')
                        if op[0]in(0x8c,0x8d,0x8e):m.scalar_initialized.add(at);m.scalar_writes[at]+=1
                        else:
                            assert at in m.scalar_initialized,('Scalar read before producer',names[-1],hex(pc),hex(at))
                            m.scalar_reads[at]+=1
                    if pc==0xba61:assert self.y==0,('Pass-ownedY0',names[-1],self.y)
                    if pc==0xb8a2:assert self.p&1,'Raw equality CMP C1 survives pointer increments'
                    if pc==0xbabe:calls['tail_CLC']+=1
                    if pc==0xbacb:calls['counter_C0'if not self.p&1 else'counter_C1']+=1
                    if pc==0xb9e0:
                        assert m.scalar_initialized==DEST
                        scalar_rows.append(dict(name=names[-1],initialized=[hex(v)for v in sorted(m.scalar_initialized)],
                            readers={hex(k):v for k,v in m.scalar_reads.items()},writes={hex(k):v for k,v in m.scalar_writes.items()}))
                        m.scalar_active=False
                    if interrupts and pc in changed:
                        key=(names[-1],pc,m.ram[1][0x1836],bool(self.p&1),self.y==0)
                        if key not in seen:
                            seen.add(key);a,row=probe(self,False);b,other=probe(self,True)
                            assert a==b and row==other,('Actual busy ISR AX/Y/C/V independence',key)
                            minimum=min(minimum,row['minimum_SP']);rows.append(dict(name=key[0],PC=pc,compare=key[2],carry=key[3],Y0=key[4],**row))
                            if len(rows)%100==0:print('JAY_TAIL_ISR',len(rows),minimum,flush=True)
            return super().step()
    with patch.object(S,'Bus',Bus),patch.object(S,'CPU',CPU):
        for name in ('JAY MCCRAY','STEVE HERMANN'):
            names.append(name);S.cold(image,name)
    assert len(scalar_rows)==2 and calls['tail_CLC']>20000 and calls['counter_C1']>0 and calls['counter_C0']>0,calls
    if interrupts:assert len(rows)>100 and {r['compare']for r in rows}=={0,1}
    return dict(passed=True,rows=rows,scalar_rows=scalar_rows,cut_count=len(rows),actual_busy_NMI=2*len(rows),
        hardware_masked_IRQ_checks=2*len(rows),minimum_SP=minimum if interrupts else None,call_counts=dict(calls),
        full_constructor_and_first4Main=True,all7_scalar_initialized_before_first_read=True,Y0_at_every_PutByte=True,
        scope='Both genuine menu/Select/Start constructors. All reached changed instruction heads plus retained caller boundaries; no arbitrary corrupted stream or unmaskedIRQ claim. Foreground code/private state may differ inside the retired1KiB arena; public full constructor is separately exact.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--warm',action='store_true');ap.add_argument('--isr',action='store_true');ap.add_argument('--lifetime',action='store_true');a=ap.parse_args()
    raw=C.P.Codec.ROM.read_bytes();image=C.compose(raw)
    key='Jay_output_tail_ISR_1215'if a.isr else'Jay_output_tail_warm_1215'if a.warm else'Jay_output_tail_lifetime_1215'if a.lifetime else'Jay_output_tail_static_1215'
    if a.warm:
        with patch.object(Q,'C',C):result=Q.warm(raw,image)
    elif a.isr or a.lifetime:result=reached(image,a.isr)
    else:result=static(raw,image)
    q=dict(source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(C.__file__).read_bytes()),**result)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer[key]=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('JAY_TAIL_GATE',key,q['passed'],flush=True)

if __name__=='__main__':main()
