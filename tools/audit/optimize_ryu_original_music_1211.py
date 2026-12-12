"""Versioned source-only Ryu dual-window component; no host/bank lease.

Keep the complete original NSF payload. Loan the existing host DE..EB ZP
span inside an API and cache the virtual work pointer in borrowed03/04.
The fixed IRQ prefix is literal; its displaced68 source bytes and64 tail
bytes remain in the core. One small aggregate, no ROM or emulator output.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import argparse
import json
import traceback

import relocate_ryu_original_music_1211 as B

ROOT,H,D=B.ROOT,B.H,B.D
OUT=ROOT/'build/ryu-original-fast-1211/receipt.json'
BASE_SHA='563c5de0c175aaeece7b56b289ddfe3b7027f09699ee4806dbadc2c30622b469'
SEALED_SHA='3837eb2f8bf3ae905a65740b8b536d91562a9f518e5301f0f1bb7f002f4b0a13'
IRQ_SHA='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
ZP={at:0xde+at-0xf0 for at in range(0xf0,0xfe)}
SAVE03,SAVE04,VALUE,PFLAGS,TEMP03,TEMP04=range(0x740e,0x7414)


def seal():
    path=ROOT/'build/ryu-original-music-1211/receipt.json'
    assert H(path.read_bytes())==SEALED_SHA
    q=json.loads(path.read_bytes());assert q['passed']and q['writer_stopped']
    for name,digest in q['bindings'].items():assert H((ROOT/name).read_bytes())==digest,name
    return q


def zp(at):return ZP[at]


@lru_cache(None)
def program(tags=(0x80,0x81)):
    assert H(Path(B.__file__).read_bytes())==BASE_SHA
    assert len(tags)==2 and len(set(tags))==2 and all(0x80<=v<=0xff for v in tags)
    _,raw,_=B.source();code,tables=B.cfg(raw)
    assert not any(r['mode']in('zpx','zpy')for r in code.values())
    assert not any(r['mode']in('abs','abx','aby')and r['value']<0x100 for r in code.values())
    assert all(r['name']=='STA'for r in code.values()if r['mode']=='zpg'and r['value']in(0xf0,0xf1)and r['name']not in('LDA','ADC'))
    lines=['.setcpu "6502"','.segment "RY_CORE"'];helpers=[];apu=[];direct=[]
    for pc,r in sorted(code.items()):
        name,mode,v=r['name'],r['mode'],r['value'];lines.append(f'RyP{pc:04X}:')
        suffix=',x'if mode in('zpx','abx')else',y'if mode in('zpy','aby')else''
        if mode=='rel':text=f'{name.lower()} RyP{v:04X}'
        elif name in('JMP','JSR'):
            text=f'jmp RyDispatch{pc:04X}'if mode=='ind'else f'{name.lower()} RyP{v:04X}'
        elif mode in('imp','acc'):text=name.lower()+(' a'if mode=='acc'else'')
        elif mode=='imm':text=f'{name.lower()} #${v:02x}'
        elif mode=='iny':
            assert v in(0xf0,0xf4,0xf6)
            if v!=0xf0:assert name=='LDA';text=f'jsr RyRead{v:02X}'
            elif name=='STA':text='sta ($03),y'
            elif name=='LDA':
                text=f'''lda ${zp(0xf1):02x}
 bmi RyWorkRom{pc:04X}
 lda ($03),y
 jmp RyWorkDone{pc:04X}
RyWorkRom{pc:04X}:
 jsr RyReadF0
RyWorkDone{pc:04X}:'''
            else:
                assert name in('AND','ORA')
                text=f'''pha
 lda ${zp(0xf1):02x}
 bmi RyWorkRom{pc:04X}
 pla
 {name.lower()} ($03),y
 jmp RyWorkDone{pc:04X}
RyWorkRom{pc:04X}:
 jsr RyReadF0
 sta ${VALUE:04x}
 pla
 {name.lower()} ${VALUE:04x}
RyWorkDone{pc:04X}:'''
        elif mode in('abs','abx','aby')and 0x4000<=v<=0x4017:
            label=f'RyApu{pc:04X}';text=f'jsr {label}'
            helpers += [label+':',f' {name.lower()} ${v:04x}{suffix}',' rts'];apu.append((pc,name,v,mode))
        elif mode in('abs','abx','aby')and v>=0x8000:
            assert name=='LDA'and 0x8044<=v<0xc000
            text='jsr RyRawBFE3'if pc==0xbfe3 else f'lda ${v:04x}{suffix}'
            direct.append((pc,v,mode))
        elif mode=='zpg':
            text=f'{name.lower()} ${zp(v):02x}'
            if name=='STA'and v==0xf0:text+='\n sta $03'
            elif name=='STA'and v==0xf1:text+='\n jsr RyCacheHigh'
        else:
            assert mode in('abs','abx','aby')and 0x600<=v<0x700
            text=f'{name.lower()} ${B.private(v):04x}{suffix}'
        lines.append(' '+text+f' ; source{pc:04X}')
    # A flags-and-A preserving RTS dispatch leaves cached03/04 untouched.
    for pc,row in tables.items():
        index=row['index'];helpers += [f'RyDispatch{pc:04X}:',' php',f' sta ${VALUE:04x}',' pla',f' sta ${PFLAGS:04x}',
            f' lda RyVectorHi{pc:04X},{index}',' pha',f' lda RyVectorLo{pc:04X},{index}',' pha',
            f' lda ${PFLAGS:04x}',' pha',f' lda ${VALUE:04x}',' plp',' rts',f'RyVectorHi{pc:04X}:',
            ' .byte '+','.join(f'>(RyP{target:04X}-1),0'for target in row['targets']),f'RyVectorLo{pc:04X}:',
            ' .byte '+','.join(f'<(RyP{target:04X}-1),0'for target in row['targets'])]
    helpers += ['RyCacheHigh:',' php',' pha',' bmi RyCacheRom',' ora #$70','RyCacheRom:',' sta $04',' pla',' plp',' rts']
    helpers += ['RyRawBFE3:',' php',' tya',' pha',' clc',' adc #$f0',' tay',' bcc RyRawBFE3Lower',
        ' cpy #64',' bcs RyRawBFE3Zero',' lda RyOriginalTail,y',' jmp RyRawBFE3Done',
        'RyRawBFE3Zero:',' lda #0',' jmp RyRawBFE3Done','RyRawBFE3Lower:',' lda $bf00,y',
        'RyRawBFE3Done:',f' sta ${VALUE:04x}',' pla',' tay',' plp',f' lda ${VALUE:04x}',' rts']
    for ptr in(0xf0,0xf4,0xf6):
        z=zp(ptr)
        helpers += [f'RyRead{ptr:02X}:',f' lda ${z+1:02x}',' eor #$80',f' bmi RyReadSlow{ptr:02X}',
            f' beq RyReadSlow{ptr:02X}',' and #$40',f' bne RyReadSlow{ptr:02X}',f' lda ${z+1:02x}',
            ' eor #$bf',f' beq RyReadSlow{ptr:02X}',f' lda (${z:02x}),y',' rts',
            f'RyReadSlow{ptr:02X}:',' php',' tya',' pha',' lda $03',f' sta ${TEMP03:04x}',' lda $04',f' sta ${TEMP04:04x}',
            ' tya',' clc',f' adc ${z:02x}',' sta $03',f' lda ${z+1:02x}',' adc #0',' sta $04',' jsr RyReadEffective',
            f' lda ${TEMP03:04x}',' sta $03',f' lda ${TEMP04:04x}',' sta $04',' pla',' tay',' plp',f' lda ${VALUE:04x}',' rts']
    helpers += ['RyReadEffective:',' lda $04',' bne RyReadNonZero',' lda $03',' cmp #$f0',' bcc RyReadColdZero',
        ' cmp #$fe',' bcs RyReadColdZero',' sec',' sbc #$12',' sta $03',' jmp RyReadNative',
        'RyReadColdZero:',' lda #0',f' sta ${VALUE:04x}',' rts',
        'RyReadNonZero:',' cmp #$80',' bcc RyReadRam',' bne RyReadNotHead',' lda $03',' cmp #68',' bcs RyReadNative',
        ' tay',' lda RyOriginalHead,y',f' sta ${VALUE:04x}',' rts',
        'RyReadNotHead:',' cmp #$c0',' bcc RyReadNative',' lda $03',' tay',' lda RyOriginalTail,y',f' sta ${VALUE:04x}',' rts',
        'RyReadRam:',' ora #$70',' sta $04','RyReadNative:',' ldy #0',' lda ($03),y',f' sta ${VALUE:04x}',' rts']
    for kind,entry in(('Init',0xbfe0),('Play',0x8000)):
        prologue=[f' lda #${tags[0]:02x}',' sta $5114',f' lda #${tags[1]:02x}',' sta $5115']
        epilogue=[]
        for virtual,native in ZP.items():
            prologue += [f' lda ${B.private(virtual):04x}',f' sta ${native:02x}']
            epilogue += [f' lda ${native:02x}',f' sta ${B.private(virtual):04x}']
        prologue += [f' lda ${zp(0xf0):02x}',' sta $03',f' lda ${zp(0xf1):02x}',' jsr RyCacheHigh']
        helpers += ['RyNative'+kind+':',' php',' pha',' lda $03',f' sta ${SAVE03:04x}',' lda $04',f' sta ${SAVE04:04x}',
            *prologue,' pla',' plp',f' jsr RyP{entry:04X}',' php',' pha',*epilogue,' lda #$fe',' sta $5114',
            f' lda ${SAVE03:04x}',' sta $03',f' lda ${SAVE04:04x}',' sta $04',' pla',' plp',' rts']
    payload=raw[128:];head=payload[0x400:0x400+68];tail=payload[-64:]
    helpers += ['RyOriginalHead:',' .byte '+','.join(str(v)for v in head),'RyOriginalTail:',' .byte '+','.join(str(v)for v in tail)]
    body='\n'.join(lines+helpers)+'\n'
    for _ in range(128):
        try:p=D.assemble(body,{'RY_CORE':(0xc000,8192)});break
        except AssertionError as error:
            z=error.args[0]if len(error.args)==1 else None
            if not isinstance(z,tuple)or len(z)!=2 or not isinstance(z[0],dict)or z[0].get('op')not in B.BRANCH:raise
            item,delta=z;line=item['line'];ls=body.splitlines();skip=f'RyLong{line}'
            ls[line-1]=f' {B.INVERSE[item["op"]].lower()} {skip}\n jmp {item["operand"]}\n{skip}:'
            body='\n'.join(ls)+'\n'
    else:raise AssertionError('Bounded Ryu branch relaxation')
    import compose_ff_joint_host_addon_v2_1211 as FF
    parent=FF.Joint.ROM.read_bytes();irq=parent[FF.off(126,0x8000):FF.off(126,0x8000)+68]
    assert H(irq)==IRQ_SHA
    p.update(source=body,source_code=code,tables=tables,APU_sites=apu,direct_readers=direct,tags=tags,
        APIs={kind:p['symbols']['RyNative'+kind]for kind in('Init','Play')},fixed_irq=irq,
        data_images=(irq+payload[0x400+68:0x2400],payload[0x2400:0x4400]),sample_image=payload[:0x400],
        source_head=head,source_tail=tail)
    assert [len(b)for b in p['data_images']]==[8192,8192]
    assert p['images']['RY_CORE'][p['symbols']['RyOriginalHead']-0xc000:p['symbols']['RyOriginalTail']-0xc000]==head
    assert p['images']['RY_CORE'][p['symbols']['RyOriginalTail']-0xc000:]==tail
    assert b''.join((p['sample_image'],head,p['data_images'][0][68:],p['data_images'][1],tail))==payload
    return p


class Memory(B.RelocatedMemory):
    def __init__(self,raw,p,status):
        super().__init__(raw,p,status);self.low_bank=126;self.low_maps=[]
    def __getitem__(self,at):
        if not isinstance(at,int):return list.__getitem__(self,at)
        self.reads.add(at)
        if 0xde<=at<=0xeb:return list.__getitem__(self,at)
        if 0x8000<=at<0xa000:
            if self.low_bank==126:assert at<0x8044;return self.p['fixed_irq'][at-0x8000]
            assert self.low_bank==self.p['tags'][0]&127
            return self.p['data_images'][0][at-0x8000]
        if 0xa000<=at<0xc000:
            assert self.bank==self.p['tags'][1]
            return self.p['data_images'][1][at-0xa000]
        if at==0x4015:self.io_reads[at]+=1;return self.status
        assert(at in(3,4)or 0x100<=at<0x200 or 0x7400<=at<=TEMP04 or 0x7600<=at<0x7700
            or 0xc000<=at<0xc000+len(self.p['images']['RY_CORE'])),('Fast Ryu read domain',hex(self.pc),hex(at))
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        value&=255
        if at==0x5114:
            assert value in(self.p['tags'][0],0xfe);self.low_bank=value&127;self.low_maps.append(value);return
        if at==0x5115:
            assert value==self.p['tags'][1];self.bank=value;self.a_maps.append(value);return
        if 0xde<=at<=0xeb or 0x7400<=at<=TEMP04:
            self.writes.add(at);return list.__setitem__(self,at,value)
        return super().__setitem__(at,value)


def pairs(raw,p,calls):
    original=B.RelocatedMemory
    try:
        B.RelocatedMemory=Memory
        result=B.paired(raw,p,calls)
    finally:B.RelocatedMemory=original
    return result


def fragments(raw,p):
    old=B.SourceMemory(raw,0);new=Memory(raw,p,0);new.low_bank=p['tags'][0]&127;new.bank=p['tags'][1]
    dispatch=0;readers=0;costs=Counter();work=0
    def seed():
        for at in B.STATE:
            value=(at*73+11)&255;list.__setitem__(old,at,value);list.__setitem__(new,B.private(at),value)
            if at in ZP:list.__setitem__(new,ZP[at],value)
        list.__setitem__(new,3,0xa7);list.__setitem__(new,4,0x76)
    for site,row in p['tables'].items():
        for index,target in enumerate(row['targets']):
            for flags in range(256):
                seed();ptr=row['pointer']
                for m in(old,new):
                    native=ZP[ptr]if m is new else ptr
                    list.__setitem__(m,native,target&255);list.__setitem__(m,native+1,target>>8)
                x,y=(0x59,index*2)if row['index']=='y'else(index*2,0x83)
                a=B.fragment_execute(old,p,site,(target>>8,x,y,flags),(target,253))
                b=B.fragment_execute(new,p,p['symbols'][f'RyP{site:04X}'],(target>>8,x,y,flags),(p['symbols'][f'RyP{target:04X}'],253))
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp)
                assert(new[3],new[4])==(0xa7,0x76)
                assert all(old[at]==new[ZP[at]]for at in ZP)
                dispatch+=1
    positions=((0,0),(0,1),(0xef,0),(0xf0,0),(0xfd,0),(0xfe,0),(0x600,0),(0x6fe,1),
        (0x7fff,1),(0x8000,0),(0x8000,67),(0x8043,1),(0x9fff,1),(0xbfff,1),(0xc03f,0))
    for ptr in(0xf0,0xf4,0xf6):
        stub=0x7e00;old.test_stub=(stub,stub+3);list.__setitem__(old,slice(stub,stub+3),bytes((0xb1,ptr,0x60)))
        for flags in range(256):
            for virtual,y in positions:
                seed()
                list.__setitem__(old,ptr,virtual&255);list.__setitem__(old,ptr+1,virtual>>8)
                list.__setitem__(new,ZP[ptr],virtual&255);list.__setitem__(new,ZP[ptr+1],virtual>>8)
                before=(new[3],new[4])
                a=B.fragment_execute(old,p,stub,(0xa7,0x59,y,flags))
                b=B.fragment_execute(new,p,p['symbols'][f'RyRead{ptr:02X}'],(0xa7,0x59,y,flags))
                assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('Fast reader',ptr,flags,virtual,y)
                assert(new[3],new[4])==before
                assert all(old[at]==new[ZP[at]]for at in ZP)
                costs[b.processorCycles]+=1;readers+=1
    direct=0
    stub=0x7e00;old.test_stub=(stub,stub+4);list.__setitem__(old,slice(stub,stub+4),bytes((0xb9,0xf0,0xbf,0x60)))
    for flags in range(256):
        for y in(0,15,16,79,80,255):
            seed();before=(new[3],new[4])
            a=B.fragment_execute(old,p,stub,(0xa7,0x59,y,flags))
            b=B.fragment_execute(new,p,p['symbols']['RyRawBFE3'],(0xa7,0x59,y,flags))
            assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(b.a,b.x,b.y,b.p&0xcf,b.sp),('BFF0 direct boundary',flags,y)
            assert(new[3],new[4])==before
            direct+=1
    return dict(passed=True,typed_dispatch_allP=dispatch,reader_allP=readers,direct_BFF0_allP=direct,reader_cycles=dict(costs),positions=positions,
        cached03_04_untouched=True,source14_live_ZP_exact=True,physical_flags='CZIDVN; virtualB/U excluded',
        no_mapper_writes_inside_readers=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--calls',type=int,default=256);args=ap.parse_args();assert 1<=args.calls<=512
    previous=json.loads(OUT.read_bytes())if OUT.exists()else{}
    negatives=previous.get('negative_attempts',[])
    if previous.get('failure'):negatives.append(dict(failure=previous['failure'],assembled=previous.get('assembled'),bindings=previous.get('bindings')))
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False,retirement_granted=False,negative_attempts=negatives)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        sealed=seal();_,raw,plan=B.source();p=program()
        paths=[Path(__file__),Path(B.__file__),ROOT/'build/ryu-original-music-1211/receipt.json',ROOT/plan['source']]
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in paths}
        q['assembled']=dict(bytes=len(p['images']['RY_CORE']),SHA256=H(p['images']['RY_CORE']),APIs=p['APIs'])
        q['payload']=dict(full_original_retained=True,bytes=len(raw)-128,SHA256=H(raw[128:]),
            raw_windows=[8192,8192],sample_bytes=1024,source_head68_in_core=True,source_tail64_in_core=True,
            exact_fixed_IRQ_SHA256=H(p['fixed_irq']),physical_tags_fixture_only=p['tags'],proposed_ROM_bytes=17408+len(p['images']['RY_CORE']))
        q['RAM']=dict(source_bytes=270,canonical_ZP=[0x7400,0x740e],canonical_channels=[0x7600,0x7700],
            transient_source_ZP_loan=[0xde,0xec],borrowed03_04_restored=True,helper_bytes=[SAVE03,TEMP04+1],no_grant=True)
        save();print('RYU_FAST_LINKED '+json.dumps(q['assembled'],separators=(',',':')),flush=True)
        q['fragments']=fragments(raw,p);save();print('RYU_FAST_FRAGMENTS_PASS',flush=True)
        q['paired']=pairs(raw,p,args.calls);save()
        q['conditional_funding']=sealed['consumer_census']
        q['performance']=dict(source_peak=max(r['source_peak']for r in q['paired']['rows']),
            fast_peak=max(r['relocated_peak']for r in q['paired']['rows']),old_core_peak=max(r['relocated_peak']for r in sealed['paired']['rows']),
            host_timing_qualified=False,full_NMI_not_run=True)
        q['scope']='Bounded registered track prefixes and finite typed dispatch/readers only. Not full recurrence, global DMC closure, host/mixer/owner/ISR/native or retirement qualification.'
        for name,digest in q['bindings'].items():assert H((ROOT/name).read_bytes())==digest
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('RYU_FAST_PASS '+json.dumps(q['performance'],separators=(',',':')),flush=True)


if __name__=='__main__':main()
