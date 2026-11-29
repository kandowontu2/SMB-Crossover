"""Exact069a shared renderer compaction and signed-Y work reduction.

Only native PRG4 changes. A short clip-exit branch funds a negative-Y compare
that saves two cycles for visible cells. The rare high-page overflow corner
explicitly restores the original V flag. Native OAM, clipping, software tags,
rotation, capacity/header checks and full return ABI stay byte-equivalent.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from py65.disassembler import Disassembler
from verify_native_relocation import NesMPU
import check_prince_wall_sweep_1110_v6 as Asm

PARENT='069ad4c8d62a5bfde68502ff73f0cee21a8eedefca9b40c8ccf1128e62263e77'
CANDIDATE='086e6ab0c21f0f8c3bb46d506dc5b9465e973bd59354020e9408ea1c71f686bb'
BANK,START,END=4,0xA5BA,0xA670
OFFSET=16+BANK*8192+(START&8191)
OLD=bytes.fromhex('''
aede06a000b103d0021860a82903f00798a0000900186098186dde06b0f2ad0b6cf0058a6d086caa981016
4ce9a5ea888888a9f89d0002e8e8e8e888d0034c5ea618b103100d65079d0302a50869fff00dd0dc65079d0302
a5086900d0d18818b103100f65099d0002a50a69ffc901f00fd0bd65099d0002a50a6900c901d0b088b1032c6fa6
f008a50629fc1103d002050629f39d020288b1039d0102e8e8e8e888d09d8aac0b6cf00438ed086c8dde06a000386020
''')
H=lambda data:sha256(data).hexdigest()
assert len(OLD)==END-START and H(OLD)=='69cfb26d4486135600de9e784591aefaaa05c08d07d95c5fe8748a32ed99ec20'


@lru_cache(maxsize=1)
def worker():
    memory=bytearray(65536);memory[START:END]=OLD
    dis=Disassembler(NesMPU(memory=memory));rows=[];pc=START
    while pc<END-1:
        width,text=dis.instruction_at(pc)
        assert text!='???'
        rows.append((pc,width,text));pc+=width
    assert pc==END-1 and OLD[-1]==0x20
    # The exact loaded binary, rather than a stale retained source version,
    # supplies every unchanged instruction and all branch destinations.
    clip=OLD.index(bytes.fromhex('d0034c5ea6'))+START
    y_at=OLD.index(bytes.fromhex('69ffc901f00fd0bd'))+START
    y_visible=y_at+6+memory[y_at+5]
    y_skip=y_at+8+int.from_bytes(bytes((memory[y_at+7],)),'little',signed=True)
    tail=OLD.index(bytes.fromhex('8aac0b6cf00438ed086c8dde06a0003860'))+START
    branch_ops={0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0}
    targets={END-1}
    for pc,width,text in rows:
        op=memory[pc]
        if op in branch_ops:
            target=(pc+2+int.from_bytes(bytes((memory[pc+1],)),'little',signed=True))&65535
        elif op in(0x20,0x4C,0x2C):target=memory[pc+1]+256*memory[pc+2]
        else:continue
        if START<=target<END:targets.add(target)
    targets.update((START,clip,y_at,tail))
    def label(address):return f'At_{address:04X}'
    def original(pc,width,text):
        op=memory[pc]
        if op in branch_ops:
            target=(pc+2+int.from_bytes(bytes((memory[pc+1],)),'little',signed=True))&65535
            return text.split()[0]+' '+label(target)if target in targets else text
        if op in(0x20,0x4C,0x2C):
            target=memory[pc+1]+256*memory[pc+2]
            if target in targets:return text.split()[0]+' '+label(target)
        return text
    def source(changed):
        lines=[];skip_until=0
        for pc,width,text in rows:
            if pc<skip_until:continue
            if pc in targets:lines.append(label(pc)+':')
            if changed and pc==clip:
                lines.append(' beq '+label(0xA65E));skip_until=pc+5
            elif changed and pc==y_at:
                lines.extend((' adc #$fe',' beq '+label(y_visible),' cmp #$7f',
                    ' bne '+label(y_skip),' clv',' beq '+label(y_skip)))
                skip_until=pc+8
            elif changed and pc==tail:
                lines.extend((' txa',' ldy $6c0b',' beq StoreCursor',' sec',' sbc $6c08',
                    ' ldy #0','StoreCursor:',' sta $06de',' sec',' rts'))
                skip_until=END-1
            else:lines.append(' '+original(pc,width,text))
        lines.append(label(END-1)+':')
        return '\n'.join(lines)
    before,old_labels=Asm.assemble(source(False),START)
    assert before+b'\x20'==OLD
    text=source(True);code,labels=Asm.assemble(text,START);code+=b'\x20'
    assert len(code)==len(OLD)
    return code,dict(labels),dict(source=text,old_label_addresses=old_labels,
        clip_exit=clip,negative_Y=y_at,tail=tail,bytes=len(code),worker_SHA256=H(code),
        source_SHA256=H(text.encode()),new_RAM=0,new_PRG_or_CHR_bytes=0,
        visible_negative_Y_saving=2,nonrotated_return_saving=2,
        full_V_overflow_preserved=True)


def transform(raw,reverse=False):
    new=worker()[0];before,after=(new,OLD)if reverse else(OLD,new)
    assert len(raw)==2097168 and raw[OFFSET:OFFSET+len(before)]==before
    return raw[:OFFSET]+after+raw[OFFSET+len(before):]


def compose(raw):
    assert H(raw)==PARENT
    image=transform(raw)
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    raw=transform(image,True);assert H(raw)==PARENT
    assert compose(raw)==image
    return raw


class Memory(bytearray):
    def __setitem__(self,key,value):
        if isinstance(key,int)and getattr(self,'watch',False):
            self.writes.append((key,value))
        return super().__setitem__(key,value)


def fixture(raw,*,x=120,xh=0,y=180,yh=1,dx=0,dy=0,attr=0,local_attr=0,
            count=1,cursor=0,rotation=0,active=0,flags=0x31,header=None,stack=224):
    mem=Memory(65536)
    bank=16+4*8192;mem[0xA000:0xC000]=raw[bank:bank+8192]
    mem[0x200:0x300]=bytes(range(256))
    record=bytes((count*4 if header is None else header,))+bytes((17,local_attr,dy,dx))*max(count,63)
    mem[0x8000:0x8000+len(record)]=record
    mem[3:11]=bytes((0,0x80,91,attr,x,xh,y,yh))
    mem[0x6DE]=cursor;mem[0x6C08]=rotation;mem[0x6C0B]=active
    c=NesMPU(memory=mem,pc=START);c.a,c.x,c.y,c.p,c.sp=83,71,109,flags,stack
    c.stPushWord(0x5AFF);mem.writes=[];mem.watch=True
    for steps in range(10000):
        if c.pc==0x5B00:break
        assert mem[c.pc],hex(c.pc)
        c.step()
    else:raise AssertionError(('Native renderer bound',hex(c.pc)))
    assert c.sp==stack
    return dict(regs=(c.a,c.x,c.y,c.p,c.sp),OAM=bytes(mem[0x200:0x300]),
        scratch=bytes(mem[3:16]),cursor=mem[0x6DE],writes=mem.writes,
        cycles=c.processorCycles,steps=steps)


def check(parent,image):
    counts=Counter();savings=Counter();worst=[]
    def pair(group,**options):
        a,b=fixture(parent,**options),fixture(image,**options)
        for field in('regs','OAM','scratch','cursor','writes'):
            assert a[field]==b[field],(group,options,field,a[field],b[field])
        delta=a['cycles']-b['cycles'];counts[group]+=1;savings[group,delta]+=1
        if delta<0 and len(worst)<4:worst.append(dict(group=group,options=options,saved=delta))
    for yh in range(256):
        for dy in range(256):
            for y in(0,255):
                for active in(0,1):pair('all_Y_high_and_offsets_both_carries',yh=yh,dy=dy,y=y,active=active,rotation=252)
    print('RENDERER_STAGE '+json.dumps(dict(stage='Ymath',cases=dict(counts))),flush=True)
    for attr in range(256):
        for local in range(256):pair('all_attribute_pairs',attr=attr,local_attr=local,dy=240,active=1,rotation=212)
    print('RENDERER_STAGE '+json.dumps(dict(stage='attributes',cases=dict(counts))),flush=True)
    for xh in(0,1,255,127,128):
        for x in(0,1,127,128,255):
            for dx in(0,1,7,127,128,129,248,255):
                for dy in(0,128,255):
                    for active in(0,1):pair('X_clipping_and_mixed_Y',xh=xh,x=x,dx=dx,dy=dy,active=active,rotation=252)
    for header in(0,1,2,3,4,8,12,16,124,128,132,248,252,255):
        for cursor in range(256):
            for active in(0,1):pair('header_capacity_and_rotation',header=header,cursor=cursor,
                count=max(1,header//4),active=active,rotation=cursor,dy=255)
    for flags in range(256):
        for stack in(64,127,224,243):
            for yh in(0,1,128,129):pair('all_flags_stack_and_V_edges',flags=flags,stack=stack,yh=yh,dy=255,y=255,active=0)
    actual=[]
    import prince_ground_bank_grab_1129 as Ground
    import check_hogan_current_bounded_v1 as N
    from check_ff_stdout_controller_source_1110 import W
    native=N.NesMPU;durations=[]
    class Clock(native):
        def __init__(self,*args,**kw):super().__init__(*args,**kw);self.pending=None
        def step(self):
            mem=self.memory;tag=mem.rawtags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else-1
            if self.pending and(self.pc,self.sp)==self.pending[:2]:
                durations.append(self.processorCycles-self.pending[2]);self.pending=None
            if tag==132 and self.pc==START and mem[3]+256*mem[4]==0xC200:
                assert self.pending is None
                ret=(mem[0x100+((self.sp+1)&255)]+256*mem[0x100+((self.sp+2)&255)]+1)&65535
                self.pending=(ret,(self.sp+2)&255,self.processorCycles)
            return super().step()
    for side in(1,2):
        for pose in(4,15,50,125):
            rows=[];times=[]
            for raw in(parent,image):
                durations.clear()
                with patch.object(N,'NesMPU',Clock):
                    q=Ground.Motion.fixture(raw,Ground.Loader.extract(raw)[0],side=side,pad=0,pose=pose,draw=True)
                assert len(durations)==1
                rows.append(q);times.append(durations[0])
            assert rows[0]==rows[1],(side,pose,rows)
            assert times[1]<times[0],(side,pose,times)
            actual.append(dict(side=side,pose=pose,cycles=times,saved=times[0]-times[1],exact_native_OAM=True))
    assert inverse(image)==parent
    return dict(passed=True,cases=dict(counts),total_cases=sum(counts.values()),
        saved_cycle_histograms={group:dict(sorted((delta,n)for (name,delta),n in savings.items()if name==group))for group in counts},
        clipped_far_page_regressions=worst,actual_banked_Prince_records=actual,
        exact_ordered_writes_OAM_scratch_AXYP_SP_and_cursor=True,inverse_exact=True,Mesen=False)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    parent=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(parent)==PARENT
    image=compose(parent);proof=check(parent,image)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        native_worker=worker()[2],patch=dict(physical_PRG=BANK,CPU_half_open=[START,END],file_offset=OFFSET,
            before=OLD.hex(),after=worker()[0].hex()),outputs=2,installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHARED_RENDERER '+json.dumps({k:v for k,v in proof.items()if k not in('native_worker','patch')}),flush=True)
