"""Private same-envelope WWF copy-loop experiment; no ROM files or emulator.

The actual C96:DD46..<DD8C70-byte region keeps both fixed continuations and
source/header validators. Only the private verify head moves DD5F->DD65.
This is a positive cost/fit study, not a production-qualified component.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,time
from py65.assembler import Assembler
from py65.devices.mpu6502 import MPU
import audit_lives_portraits_1214 as I
from check_mini_funded_actor_1108_v3 import slim_fork
import compose_cold_speed_bundle_1215 as Bundle

T=I.T
H=lambda b:sha256(b).hexdigest()
BASE='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
START,END=0xdd46,0xdd8c
AT=16+96*8192+(START&8191)
OLD=bytes.fromhex('ad07209103c8d0f8e604cad0f3a50438e90485042021dea204ad0720d103f0034cbfddc8d0f3e604cad0eee605a505c918f00ba504c9c0d0c2e6064c35dd20fadeb0034cbfdd')
assert len(OLD)==END-START==70


def program(raw):
    assert raw[AT:AT+70]==OLD,'Exact current owned WWF cold envelope'
    asm=Assembler(MPU());code=bytearray();pc=START
    parts=[
        'LDA $2007','STA ($03),Y','INY',
        'LDA $2007','STA ($03),Y','INY','BNE $DD46',
        'INC $04','DEX','BNE $DD46',
        'LDA $04','SEC','SBC #$04','STA $04','JSR $DE21','LDX #$04',
        'LDA $2007','CMP ($03),Y','BNE $DDBF','INY','BNE $DD65',
        'INC $04','DEX','BNE $DD65',
        'INC $05','LDA $05','CMP #$18','BEQ $DD87',
        'LDA $04','CMP #$C0','BNE $DD41','INC $06','JMP $DD35',
        'JSR $DEFA','BCC $DDBF',
    ]
    heads={}
    for text in parts:
        heads.setdefault(text,pc)
        blob=asm.assemble(text,pc=pc);code.extend(blob);pc+=len(blob)
    assert pc==END and heads['CMP ($03),Y']==0xdd68 and heads['JSR $DEFA']==0xdd87
    image=bytearray(raw);image[AT:AT+70]=code
    return bytes(image),dict(parent_hex=OLD.hex(),candidate_hex=code.hex(),
        physical_PRG=96,CPU_C_half_open=[START,END],bytes=70,
        fixed_entry=0xdd00,fixed_copy_head=0xdd46,private_verify_head=[0xdd5f,0xdd65],
        fixed_failure=0xddbf,fixed_source_mapper=0xde21,fixed_header_validator=0xdefa,
        fixed_continuation=END,extra_storage=0,SMC=False,
        expected_saving=24576*5//2+1)


class Seed(Exception):
    def __init__(self,c):self.cpu=c


def seed(raw,name):
    original=I.recorder
    def recorder(base):
        Parent=original(base)
        class CPU(Parent):
            def step(self):
                if T.point(self)==(0xe0,0xdd00):raise Seed(self)
                return super().step()
        return CPU
    with patch.object(I,'recorder',recorder):
        try:I.observe(raw,name)
        except Seed as caught:return caught.cpu
    raise AssertionError(('No genuine WWF cold entry',name))


def one(c0,raw):
    m=slim_fork(c0.memory);m.bundle=dict(m.bundle,raw=raw)
    for win,tag in enumerate(m.rawtags):
        if tag&128:m.raw_page(win,tag)
    for name in ('writes','ram_writes','ppu_log','joint_io_writes','joint_reads'):
        if hasattr(m,name):setattr(m,name,[])
    before=m.ppu_reads
    c=T.N.NesMPU(memory=m,pc=c0.pc)
    c.a,c.x,c.y,c.p,c.sp=c0.a,c0.x,c0.y,c0.p,c0.sp
    ret=(m[0x100+((c.sp+1)&255)]|m[0x100+((c.sp+2)&255)]<<8)+1
    stop=(ret&65535,(c.sp+2)&255);minimum=c.sp
    for _ in range(2_000_000):
        if(c.pc,c.sp)==stop:break
        assert m[c.pc],('Actual WWF core BRK',T.point(c))
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Actual WWF core bound',T.point(c)))
    return m,c,dict(CPU=c.processorCycles,minimum_SP=minimum,return_AXYP_SP=list(T.regs(c)),
        PPU_data_reads=m.ppu_reads-before,private_writes=len(m.ram_writes),
        private_write_SHA256=H(json.dumps(m.ram_writes,separators=(',',':')).encode()))


def compare(a,ca,b,cb):
    assert T.regs(ca)==T.regs(cb),'Whole actual WfCopyCore raw return'
    assert a.ram==b.ram and len(a.ram)==8,'All eight physical WRAM banks'
    indices=list(range(0x100))+list(range(0x101+ca.sp,0x8000))
    assert all(list.__getitem__(a,i)==list.__getitem__(b,i)for i in indices),'Native/SMC/live stack'
    for key in ('rawtags','banks','low_bank','chr_latches','upper','lastset','ppu_addr',
                'toggle','buffer','ppuctrl','vram','protection','blocked','ram_writes',
                'ppu_log','joint_io_writes','joint_reads'):
        if hasattr(a,key):assert getattr(a,key)==getattr(b,key),('Whole core ordered state',key)
    assert len(a.writes)==len(b.writes)
    changed=[]
    for i,(left,right)in enumerate(zip(a.writes,b.writes)):
        if left==right:continue
        address,old=left;new_address,new=right
        assert address==new_address and 0x100<=address<=0x100+ca.sp
        assert(old,new)in((0x5c,0x62),(0x86,0x89)),('Relocated private JSR word',i,left,right)
        changed.append((old,new))
    assert changed.count((0x5c,0x62))==24 and changed.count((0x86,0x89))==1,changed


def run(output):
    started=time.monotonic();installed=I.ROM.read_bytes()
    # This inverse is fixture-only reference recovery; the local code patch
    # itself neither pins nor reconstructs the installed parent.
    raw=installed if H(installed)==BASE else Bundle.inverse(installed)
    assert H(raw)==BASE
    image,layout=program(raw)
    q=dict(passed=False,source_only=True,production_qualified=False,Mesen=False,ROM_files=0,
        installed_observed_SHA256=H(installed),reference_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),layout=layout,rows={})
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['WWF_cold_pair_copy_positive_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();print('WWF_PAIR_FIT',json.dumps(layout,separators=(',',':')),flush=True)
    c0=seed(raw,'HULK HOGAN')
    q['genuine_seed']=dict(point=T.point(c0),registers=T.regs(c0),
        rawmaps=c0.memory.rawtags,mode=list.__getitem__(c0.memory,0x771),
        task=list.__getitem__(c0.memory,0x73f),disable=list.__getitem__(c0.memory,0x775),
        music4_7_SHA256=[H(v)for v in c0.memory.ram[4:8]])
    a,ca,left=one(c0,raw);b,cb,right=one(c0,image);compare(a,ca,b,cb)
    saved=left['CPU']-right['CPU'];assert saved==layout['expected_saving'],saved
    q.update(passed=True,whole_core_positive=True,ordered_MMIO_and_private_writes_exact=True,
        only_native_write_differences='25 dead-stack low JSR return bytes:24 DE21 calls +6,1 DEFA call +3; high bytes and all live stack exact',
        all8_WRAM_maps_PPU_live_SMC_stack_raw_return_exact=True,saved_cycles=saved,
        parent=left,candidate=right,seconds=round(time.monotonic()-started,3),
        scope='One genuine initialized HULK HOGAN cold core, no asynchronous NMI. This proves fit/positive whole-core cost only; public whole-load, private-entry closure, fault, actual6-owner and ISR checks remain pending.')
    save();print('WWF_PAIR_POSITIVE',json.dumps({k:q[k]for k in('passed','saved_cycles','parent','candidate','seconds')},separators=(',',':')),flush=True)
    return q


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path)
    run(ap.parse_args().output)
