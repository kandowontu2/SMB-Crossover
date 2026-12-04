"""Fixture-only internal FF scoped header-check primitive.

This creates no cartridge image, runtime hook, or RAM allocation. LeaseState
is a Python property intercepted at a deliberately non-RAM fixture address.
Its cached-positive domain requires a separate frame/header lifetime proof.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import sys

import compose_shared_ff_four_lane_auth_1202 as Frozen
import check_shared_callback_joint_1130 as J

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PARENT='ddfd9faae3921f72f1f1027df7abc594b6fb17bbf05eb5c9d82404000567d4c0'
ORIGIN=0x3000                 # Interpreter arena only; not an NES code lease.
LEASE=0xFFFF                  # Intercepted property, NOT an allocated RAM byte.
OFF,ARMED,POSITIVE=0,0x80,0x81
H=lambda value:sha256(value).hexdigest()


@lru_cache(maxsize=8)
def program(origin=ORIGIN,lease_address=LEASE):
    """Assemble without choosing or allocating a runtime code/state address."""
    old=Frozen.program()['new_check']
    success=old['symbols']['Reject']-8
    assert old['images']['CHECK'][success-Frozen.START:success-Frozen.START+8]==bytes.fromhex('babd04010901d006')
    source=f'''LeaseState=${lease_address:04x}
SelectedCharacter=$6002
CurrentBankC=$7da1
FullCheck=${Frozen.START:04x}
NativeSuccess=${success:04x}
.segment "SCOPE"
Internal:
 php
 pha
 lda LeaseState
 cmp #$81
 bne Full
 lda SelectedCharacter
 cmp #22
 bne Full
 txa
 pha
 lda CurrentBankC
 pha
 lda #3
 sta CurrentBankC
 sta $5116
 ldx #3
 jmp NativeSuccess
Full:
 pla
 plp
 jsr FullCheck
 php
 pha
 bcc Failed
 lda LeaseState
 cmp #$80
 bne Finished
 lda #$81
 sta LeaseState
 bne Finished
Failed:
 lda #0
 sta LeaseState
Finished:
 pla
 plp
 rts
'''
    out=Frozen.assemble(source,{'SCOPE':(origin,128)})
    assert set(i['op']for i in out['instructions'])<=set(('PHP','PHA','LDA','CMP','BNE','TXA','STA','LDX','JMP','PLA','PLP','JSR','BCC','RTS'))
    assert [i['operand']for i in out['instructions']if i['op']=='JSR']==[Frozen.START]
    return dict(out,native_success=success,fixture_only_addresses=True)


def native(raw):
    assert H(raw)==PARENT,('strict current input',H(raw),PARENT)
    Frozen.guard(raw)
    p=Frozen.program()['new_check']
    check=raw[Frozen.off(Frozen.START):Frozen.off(Frozen.START)+81]
    restore=raw[Frozen.off(0xBFF5):Frozen.off(0xBFF5)+11]
    assert check==p['images']['CHECK']
    assert restore==Frozen.Pair.OLD[-11:]
    cookie=raw[Frozen.off(0xAF0E):Frozen.off(0xAF0E)+16]
    assert len(cookie)==16 and cookie[0]==0xA7
    return cookie,dict(tag=0xBE,physical_bank=62,entry=Frozen.START,
        check_hex=check.hex(),check_SHA256=H(check),restore_address=0xBFF5,
        restore_hex=restore.hex(),expected_header_hex=cookie.hex(),
        BE_bank_SHA256=H(raw[Frozen.off(0xA000):Frozen.off(0xA000)+8192]))


class Memory(bytearray):
    """Only the checker's actual C mapping is modeled; no PPU or RAM lease."""
    def __init__(self,raw,code):
        super().__init__((i*37+11)&255 for i in range(65536))
        self.raw=raw;self.code=code
        bytearray.__setitem__(self,slice(0xA000,0xC000),raw[Frozen.off(0xA000):Frozen.off(0xA000)+8192])
        bytearray.__setitem__(self,slice(ORIGIN,ORIGIN+len(code)),code)
        self.template=bytes(self)
        self.ram=[bytes((17*b+i*29)&255 for i in range(8192))for b in range(4)]
        self.rawtags=[0xFE,0xBE,3,0xFF]
        self.lease_state=OFF;self.log=[];self.reads=[];self.stack_written=set()

    def map_C(self,tag):
        assert tag<4 or tag>=128,('fixture does not invent RAM pages 4..127',tag)
        if tag<4:view=self.ram[tag]
        else:
            at=16+(tag&127)*8192;view=self.raw[at:at+8192]
        bytearray.__setitem__(self,slice(0xC000,0xE000),view)
        self.rawtags[2]=tag

    def reset_case(self,header,owner,lease,shadow,hardware):
        bytearray.__setitem__(self,slice(None),self.template)
        self.ram[3]=self.ram[3][:0x1FE0]+header+self.ram[3][0x1FF0:]
        self.map_C(hardware)
        bytearray.__setitem__(self,0x6002,owner)
        bytearray.__setitem__(self,0x7DA1,shadow)
        bytearray.__setitem__(self,0x5116,hardware)
        self.lease_state=lease;self.log=[];self.reads=[];self.stack_written=set()

    def __getitem__(self,key):
        if isinstance(key,int):
            if key==LEASE:return self.lease_state
            if 0xDFE0<=key<0xDFF0:
                assert self.rawtags[2]==3,('header read without actual map3',self.rawtags)
                self.reads.append(key)
        return bytearray.__getitem__(self,key)

    def __setitem__(self,key,value):
        if isinstance(key,int):
            value&=255
            if key==LEASE:
                self.lease_state=value;self.log.append((key,value));return
            assert 0x100<=key<0x200 or key in(0x7DA1,0x5116),('unexpected primitive application write',key,value)
            if 0x100<=key<0x200:self.stack_written.add(key)
            else:self.log.append((key,value))
            if key==0x5116:self.map_C(value)
        return bytearray.__setitem__(self,key,value)


def execute(memory,entry,a,x,y,status,sp):
    c=J.Strict.Strict(memory=memory,pc=entry)
    c.a,c.x,c.y,c.p,c.sp=a,x,y,status,sp
    c.stPushWord(0x5AFF)
    begin=c.processorCycles;minimum=c.sp;full_calls=0
    for _ in range(300):
        if (c.pc,c.sp)==(0x5B00,sp):break
        assert memory[c.pc]and memory[c.pc]not in J.Strict.KIL
        assert c.disassemble[memory[c.pc]][0]!='???'
        full_calls+=c.pc==Frozen.START
        c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError(('primitive did not return',entry,status,sp,c.pc))
    return c,dict(cycles=c.processorCycles-begin,min_SP=minimum,full_calls=full_calls)


def registers(c):return c.a,c.x,c.y,c.p,c.sp,c.pc


def compare_pair(memories,cookie,*,owner,lease,status,shadow=0x9C,hardware=3,
                 corrupt=None,a=0x81,x=0x76,y=0x24,sp=0xD0,excluded=False):
    header=bytearray(cookie)
    if corrupt is not None:header[corrupt[0]]^=corrupt[1]
    cpus=[];stats=[]
    for m,entry in zip(memories,(Frozen.START,ORIGIN),strict=True):
        m.reset_case(bytes(header),owner,lease,shadow,hardware)
        c,s=execute(m,entry,a,x,y,status,sp);cpus.append(c);stats.append(s)
    left,right=cpus;lm,rm=memories
    valid=owner==22 and corrupt is None
    positive=lease==POSITIVE and owner==22
    result=positive or valid
    expectedP=lambda carry:(status&0xFE)|0x30|carry
    assert registers(left)==(a,x,y,expectedP(valid),sp,0x5B00)
    assert registers(right)==(a,x,y,expectedP(result),sp,0x5B00)
    assert excluded==(positive and not valid),('excluded cached-corruption domain',owner,lease,corrupt)
    if not excluded:assert registers(left)==registers(right)
    # Compare ALL native 0100..017A plus all non-stack memory and the true
    # live stack. Retired stack differences are retained explicitly below.
    for lo,hi in((0,0x17B),(0x200,65536),(0x101+sp,0x200)):
        assert bytearray.__getitem__(lm,slice(lo,hi))==bytearray.__getitem__(rm,slice(lo,hi)),('state',lo,hi,owner,lease,corrupt)
    assert lm.rawtags==rm.rawtags and lm.rawtags[2]==shadow
    oldmap=[row for row in lm.log if row[0]!=LEASE]
    newmap=[row for row in rm.log if row[0]!=LEASE]
    assert oldmap==newmap==([(0x7DA1,3),(0x5116,3)]if owner==22 else[])+[(0x7DA1,shadow),(0x5116,shadow)]
    transition=lease if positive else(POSITIVE if valid and lease==ARMED else lease if valid else OFF)
    assert rm.lease_state==transition and lm.lease_state==lease
    assert stats[0]['full_calls']==1 and stats[1]['full_calls']==(0 if positive else 1)
    if positive:assert not rm.reads
    else:assert lm.reads==rm.reads
    if valid:assert len(lm.reads)==16 and set(lm.reads)==set(range(0xDFE0,0xDFF0))
    dead=[at for at in range(0x17B,0x101+sp)if bytearray.__getitem__(lm,at)!=bytearray.__getitem__(rm,at)]
    assert all(at in(lm.stack_written|rm.stack_written)for at in dead)
    return dict(costs=[q['cycles']for q in stats],min_SP=[q['min_SP']for q in stats],
        dead_offsets=sorted(at-(0x100+sp)for at in dead),
        written_offsets=[sorted(at-(0x100+sp)for at in m.stack_written)for m in memories],
        lease_after=transition,header_reads=[len(m.reads)for m in memories])


def bindings():
    modules=(sys.modules[__name__],Frozen,Frozen.Pair,J,J.Strict,
        sys.modules[Frozen.assemble.__module__])
    paths={Path(m.__file__).resolve()for m in modules}
    paths.add(ROOT/'tools/reference/sonic_sms_relocated_core_1110.py')
    paths.add(Frozen.SOURCE)
    for cls in J.Strict.Strict.__mro__:
        if cls is object:continue
        paths.add(Path(inspect.getfile(cls)).resolve())
    return {p.relative_to(ROOT).as_posix()if p.is_relative_to(ROOT)else p.as_posix():H(p.read_bytes())for p in sorted(paths)}


def qualify(raw):
    cookie,native_proof=native(raw);p=program();code=p['images']['SCOPE']
    memories=[Memory(raw,code)for _ in range(2)]
    counts=Counter();hist={};depths=set();dead=set();written=[set(),set()]
    def check(group,**case):
        row=compare_pair(memories,cookie,**case);counts[group]+=1
        key=f'{group}:lease{case["lease"]:02x}'
        hist.setdefault(key,Counter())[tuple(row['costs'])]+=1
        depths.add(tuple(case.get('sp',0xD0)-v for v in row['min_SP']))
        dead.update(row['dead_offsets'])
        for target,offsets in zip(written,row['written_offsets'],strict=True):target.update(offsets)
        return row
    with J.strict_context():
        # Full P coverage with coherent and mismatched hardware/shadow views.
        contexts=((0,0),(3,2),(0x9C,3),(255,0))
        for lease in(OFF,ARMED,POSITIVE):
            for status in range(256):
                for shadow,hardware in contexts:
                    check('valid_all_P',owner=22,lease=lease,status=status,shadow=shadow,
                        hardware=hardware,a=status^0x83,x=(status*17)&255,y=status^0x62,
                        sp=(0xB0,0xD0,0xF0)[status%3])
        # Every nonidentity corruption of every header byte, only off/armed.
        for lease in(OFF,ARMED):
            for index in range(16):
                for delta in range(1,256):
                    check('all_header_corruptions',owner=22,lease=lease,
                        status=(index*17+delta)&255,corrupt=(index,delta),
                        a=delta,x=index*11,y=delta^index)
        for lease in(OFF,ARMED,POSITIVE):
            for owner in range(256):
                if owner!=22:
                    check('all_foreign_owners',owner=owner,lease=lease,status=owner^0xA5,
                          a=owner,x=owner^0x7F,y=owner^0x80)
        maps=[(v,v)for v in range(4)]+[(v,v)for v in range(128,256)]
        maps += [(3,2),(2,3),(0x9C,3),(3,0x9C),(0,255),(255,0)]
        for lease in(OFF,ARMED,POSITIVE):
            for shadow,hardware in maps:
                check('all_normal_C_maps',owner=22,lease=lease,status=0x69,
                      shadow=shadow,hardware=hardware)
        # A/X/Y branches are independent by dataflow; also vary each input
        # independently to avoid relying only on the correlated all-P cases.
        for lease in(OFF,ARMED,POSITIVE):
            for register in('a','x','y'):
                for value in range(256):
                    check('independent_registers',owner=22,lease=lease,status=0x89,
                          **{register:value})
        exclusions=[]
        for index in range(16):
            row=compare_pair(memories,cookie,owner=22,lease=POSITIVE,status=0x49,
                             corrupt=(index,1),excluded=True)
            exclusions.append(dict(byte=index,old_C=0,scoped_C=1,**row))
    return dict(passed=True,primitive_qualified=True,integration_qualified=False,
        source_CPU_only=True,parent_SHA256=H(raw),ROM_edits=False,RAM_allocated=False,
        fixture=dict(origin=ORIGIN,LeaseState=LEASE,storage='intercepted Python property; no RAM backing',
                     addresses_not_runtime_allocation=True,states={'off':OFF,'armed':ARMED,'positive':POSITIVE},
                     stack_base_SP=[0xB0,0xD0,0xF0],nonwrapped_frame_only=True),
        program=dict(hex=code.hex(),bytes=len(code),SHA256=H(code),symbols=p['symbols'],
                     source=p['source'],native_success=p['native_success'],native=native_proof),
        cases=dict(counts),equivalent_pairs=sum(counts.values()),
        cost_histograms={key:[dict(old=pair[0],scoped=pair[1],cases=count,
            saved=pair[0]-pair[1])for pair,count in sorted(rows.items())]for key,rows in sorted(hist.items())},
        max_stack_depth_from_caller_SP=sorted(map(list,depths)),
        written_stack_offsets_from_caller_SP=[sorted(q)for q in written],
        observed_retired_stack_difference_offsets=sorted(dead),
        native_0100_017A_live_stack_all_nonstack_RAM_exact=True,
        exact_CurrentBankC_and_5116_protocol=True,actual_map3_before_any_header_read=True,
        dataflow=dict(Y='No instruction writes Y, including unchanged FullCheck/Restore.',
            X='Hit TXA/PHA uses the exact native saved slot; native Restore PLA/TAX restores it. Miss leaves X to unchanged FullCheck.',
            A='Initial PHA is restored on miss before FullCheck; hit uses the native saved A slot. Post-miss PHP/PHA protects the returned AXYP while updating LeaseState.',
            P='Native success or unchanged full check sets only saved C; post-miss PHP/PLP preserves every returned status bit. All 256 input P bytes compared without masking.',
            app_writes='Only stack, CurrentBankC and 5116; symbolic LeaseState is intercepted separately.'),
        excluded_cached_positive_header_corruption=dict(equivalent=False,cases=exclusions,
            requirement='Every initialized positive scope must exclude any header/code/owner invalidation not routed through LeaseState=0; separate caller/lifetime/ISR proof required.'),
        open_integration_gates=['Actual code funding and LeaseState RAM ownership are not allocated.',
            'No public entry or internal caller is retargeted; no Main timing or emulator claim.',
            'Scope publication/clear, owner/header lifetime, interrupt cuts and atomic 80-to-81 update require separate proof.',
            'Misses use two additional stack bytes; retired stack history and future readers need caller-specific qualification.'],
        source_SHA256=bindings())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if os.name=='nt':
        import ctypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.GetCurrentProcess.restype=ctypes.c_void_p
        kernel.SetPriorityClass.argtypes=(ctypes.c_void_p,ctypes.c_uint32)
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(),0x4000),ctypes.get_last_error()
    proof=qualify(ROM.read_bytes())
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(proof,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=proof['passed'],output=args.output.as_posix(),
        SHA256=H(args.output.read_bytes()),source_SHA256=H(Path(__file__).read_bytes()),
        primitive_bytes=proof['program']['bytes'],equivalent_pairs=proof['equivalent_pairs'],
        costs=proof['cost_histograms'],max_stack_depth=proof['max_stack_depth_from_caller_SP']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
