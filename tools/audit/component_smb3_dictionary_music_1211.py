"""Actual6502 SMB3 ordered player with the reversible240-pair source codec.

Isolated logical C/A fixture only. All original commands and sample tokens
survive. No current ROM, physical E map, host mixer/RAM or IRQ grant exists.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import argparse
import json
from pathlib import Path
import re

from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import study_smb3_music_capacity_1211 as Capacity
import port_kirby_original_music_v4_1211 as Kirby

ROOT=Capacity.ROOT;H=Capacity.H
FIELDS=dict(XgAudioSelection=0x731e,XgAudioBank=0x6f39,XgAudioPtr=0xde,XgAudioDelay=0x6f3a,
    XgLzSavedX=0xea,XgLzSavedY=0xeb,XgLzValue=0xe9,XgLzBits=0xe1,XgLzRemaining=0xe2,
    XgLzPosition=0xe3,XgLzFlags=0xe0,XgLzDistance=0xe7,XgLzCopy=0xe5,XgLzHistory=0x7400,
    B3PairPending=0x7321,B3PairValue=0x730e,B3PairRegister=0x730f,B3SampleToken=0x7310)

BACKEND='''
B323ResetDecoder:
lda XgAudioBank
ora #$80
sta $5115
lda #0
sta XgLzBits
sta XgLzRemaining
sta XgLzPosition
sta B3PairPending
lda #$74
sta XgLzPosition+1
lda #0
rts
B323SourceByte:
stx XgLzSavedX
sty XgLzSavedY
jsr B3PairByte
sta XgLzValue
ldx XgLzSavedX
ldy XgLzSavedY
lda XgLzValue
rts
B3PairByte:
lda B3PairPending
beq B3PairNew
lda #0
sta B3PairPending
lda B3PairValue
rts
B3PairNew:
jsr B3LzByte
cmp #$f0
bcs B3PairControl
tay
lda B3PairValues,y
sta B3PairValue
lda #1
sta B3PairPending
lda B3PairTags,y
rts
B3PairControl:
beq B3PairLiteral
cmp #$f1
beq B3PairFrame
cmp #$f2
beq B3PairLoop
jsr B3LzByte
ora #$80
rts
B3PairFrame:
lda #$18
rts
B3PairLoop:
lda #$19
rts
B3PairLiteral:
jsr B3LzByte
sta B3PairRegister
jsr B3LzByte
sta B3PairValue
lda #1
sta B3PairPending
lda B3PairRegister
rts
B3LzByte:
lda XgLzRemaining
bne B3CopyLz
lda XgLzBits
bne B3LzToken
jsr B3RawByte
sta XgLzFlags
lda #8
sta XgLzBits
B3LzToken:
dec XgLzBits
lsr XgLzFlags
bcs B3LzMatch
jsr B3RawByte
jmp B3WriteHistory
B3LzMatch:
jsr B3RawByte
sta XgLzDistance
jsr B3RawByte
pha
and #7
sta XgLzDistance+1
pla
lsr a
lsr a
lsr a
bne B3KnownLength
jsr B3RawByte
B3KnownLength:
clc
adc #3
sta XgLzRemaining
clc
lda XgLzPosition
sbc XgLzDistance
sta XgLzCopy
lda XgLzPosition+1
sbc XgLzDistance+1
cmp #$74
bcs B3CopyInRange
clc
adc #8
B3CopyInRange:
sta XgLzCopy+1
B3CopyLz:
ldy #0
lda (XgLzCopy),y
tax
inc XgLzCopy
bne B3CopyNoPage
inc XgLzCopy+1
lda XgLzCopy+1
cmp #$7c
bne B3CopyNoPage
lda #$74
sta XgLzCopy+1
B3CopyNoPage:
dec XgLzRemaining
txa
B3WriteHistory:
ldy #0
sta (XgLzPosition),y
tax
inc XgLzPosition
bne B3HistoryNoPage
inc XgLzPosition+1
lda XgLzPosition+1
cmp #$7c
bne B3HistoryNoPage
lda #$74
sta XgLzPosition+1
B3HistoryNoPage:
txa
rts
B3RawByte:
ldy #0
lda (XgAudioPtr),y
pha
inc XgAudioPtr
bne B3RawDone
inc XgAudioPtr+1
B3RawDone:
pla
rts
B323WriteApu:
sta $4000,x
rts
B323SelectSample:
sta B3SampleToken
rts
'''


@lru_cache(None)
def inputs():
    assert H(Capacity.COMPONENT.read_bytes())==Capacity.COMPONENT_SHA
    component=json.loads(Capacity.COMPONENT.read_bytes())['components']['SMB3'];streams=[];frequency=Counter()
    for role,row in component['roles'].items():
        for stream in row['compiled_streams']:
            plain=Capacity.old_decode(bytes.fromhex(stream['data']),stream['raw_bytes']);units=Capacity.commands(plain)
            frequency.update(x for x in units if len(x)==2)
            streams.append(dict(role=role,kind=stream['kind'],plain=plain,units=units))
    dictionary=[row for row,_ in frequency.most_common(240)];unique={};pool=bytearray()
    for row in streams:
        transformed=Capacity.pair_encode(row['units'],dictionary)
        packed,_,_=Capacity.Long.repack(transformed)
        assert Capacity.pair_decode(Capacity.Long.decode(packed,len(transformed)),dictionary)==row['plain']
        if packed not in unique:unique[packed]=len(pool);pool.extend(packed)
        row.update(root=0xa000+unique[packed],packed_bytes=len(packed))
    assert len(pool)==7706 and len(unique)==21
    return component,streams,dictionary,bytes(pool)


def flatten(text):
    blocks=[]
    for name,body in re.findall(r'\.proc (\w+)\n(.*?)\.endproc',text,re.S):
        labels=set(re.findall(r'(?m)^\s*(\w+):',body))
        for label in labels:body=re.sub(r'\b'+label+r'\b',name+'_'+label,body)
        blocks.append(name+':\n'+body)
    assert len(blocks)==3
    return '\n'.join(blocks)


@lru_cache(None)
def program():
    component,streams,dictionary,pool=inputs();kirby=Kirby.program();start=0xc000+len(kirby['images']['KCORE'])
    prefix='\n'.join(f'{name}=${value:04x}'for name,value in FIELDS.items())+'\n.segment "B3CORE"\n'
    source=prefix+flatten(component['emitted_namespace_assembly'])+'\n'+BACKEND
    roles=list(component['roles'])
    for kind in('intro','loop'):
        roots=[next(row['root']for row in streams if row['role']==role and row['kind']==kind)for role in roles]
        for suffix,values in(('Banks',[0]*12),('Lo',[x&255 for x in roots]),('Hi',[x>>8 for x in roots])):
            source+=f'B323{kind.title()}{suffix}:\n.byte '+','.join(f'${x:02x}'for x in values)+'\n'
    source+='B3PairTags:\n.byte '+','.join(f'${x[0]:02x}'for x in dictionary)+'\n'
    source+='B3PairValues:\n.byte '+','.join(f'${x[1]:02x}'for x in dictionary)+'\n'
    p=V1assemble(source,{'B3CORE':(start,0xd000-start)})
    return dict(p,CPU_start=start,CPU_end=start+len(p['images']['B3CORE']),roles=roles,
                combined_Kirby_SMB3_core_bytes=len(kirby['images']['KCORE'])+len(p['images']['B3CORE']))


def V1assemble(source,layout):return Kirby.V1.assemble(source,layout)


class Bus(list):
    def __init__(self,p,pool):
        super().__init__([0]*65536);self.pool=pool+b'\xff'*(8192-len(pool));self.events=[];self.bank=0
        code=p['images']['B3CORE'];list.__setitem__(self,slice(p['CPU_start'],p['CPU_end']),code)
    def __getitem__(self,key):
        if 0xa000<=key<0xc000:assert self.bank==0;return self.pool[key-0xa000]
        return list.__getitem__(self,key)
    def __setitem__(self,key,value):
        if key==0x5115:self.bank=value&127;assert self.bank==0;return
        assert key<0x8000
        if 0x4000<=key<=0x4017:self.events.append((key,value&255))
        if key==FIELDS['B3SampleToken']:self.events.append((0x401b,value&255))
        return list.__setitem__(self,key,value&255)


def frames(plain):
    rows=[];row=[]
    for unit in Capacity.commands(plain):
        if len(unit)==2:row.append((0x4000+unit[0],unit[1]))
        elif unit[0]==0x18:rows.append(tuple(row));row=[]
        elif unit[0]>=128:assert not row;rows.extend([()]*(1+(unit[0]&127)))
        else:assert unit==b'\x19'and not row
    return rows


def invoke(cpu,entry,a=0,x=0,y=0,status=0x24):
    m=cpu.memory;cpu.pc=entry;cpu.a=a;cpu.x=x;cpu.y=y;cpu.p=status;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);m.events=[];before=cpu.processorCycles
    for _ in range(100000):
        if cpu.pc==0x7f00:break
        assert MPU.disassemble[m[cpu.pc]][0]not in('BRK','???'),hex(cpu.pc)
        cpu.step()
    else:raise AssertionError('SMB3 full player frame bound')
    assert cpu.sp==255
    return cpu.processorCycles-before


def qualify():
    component,streams,dictionary,pool=inputs();p=program();rows=[];digest=sha256()
    for index,role in enumerate(p['roles']):
        m=Bus(p,pool);cpu=NesMPU(memory=m)
        invoke(cpu,p['symbols']['B323Start'],x=index)
        expected=frames(next(row['plain']for row in streams if row['role']==role and row['kind']=='intro'))
        loop=frames(next(row['plain']for row in streams if row['role']==role and row['kind']=='loop'))
        expected+=loop*2;costs=[];stores=0
        for frame,row in enumerate(expected):
            costs.append(invoke(cpu,p['symbols']['B323Tick'],a=0xa5,x=0x17,y=0x83,status=0x65))
            assert(cpu.a,cpu.x,cpu.y,cpu.p&0xcf,cpu.sp)==(0xa5,0x17,0x83,0x45,255)
            assert m.events==list(row),('Exact SMB3 ordered frame',role,frame,m.events,row)
            stores+=len(row)
            for at,value in row:digest.update(bytes((at&255,at>>8,value)))
        rows.append(dict(role=role,frames=len(expected),loop_iterations=2,ordered_APU_and_sample_commands=stores,
                         mean_player_cycles=sum(costs)/len(costs),peak_player_cycles=max(costs)))
        print('SMB3_PLAYER '+json.dumps(rows[-1],separators=(',',':')),flush=True)
    return dict(passed=True,source_CPU_player_only=True,host_integration_qualified=False,ROM_files=0,Mesen=False,
        player_source=p['source'],symbols=p['symbols'],core_CPU=[p['CPU_start'],p['CPU_end']],core_bytes=len(p['images']['B3CORE']),
        core_SHA256=H(p['images']['B3CORE']),stream_bytes=len(pool),stream_SHA256=H(pool),source_roles=rows,
        dictionary_bytes=480,root_table_bytes=72,both_C_cores_fit_before_D000=True,
        combined_Kirby_SMB3_core_bytes=p['combined_Kirby_SMB3_core_bytes'],raw_Kirby_page8_D000_E000_reserved=True,
        exact_original_ordered_APU_sample_tokens_and_tick_AXYP_SP=True,trace_SHA256=digest.hexdigest(),
        sample_callback_is_symbolic_token_only=True,no_physical_DMC_sample_map_or_mixer_or_IRQ_or_native_claim=True,
        no_current_ROM_RAM_or_bank_grant=True,bindings={str(path.relative_to(ROOT)).replace('\\','/'):H(path.read_bytes())for path in
            (Path(__file__),Path(Capacity.__file__),Path(Kirby.__file__),Capacity.COMPONENT)})


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);args=ap.parse_args();result=qualify()
    if args.output:
        old=json.loads(args.output.read_bytes());old['SMB3_dictionary_player']=result
        args.output.write_text(json.dumps(old,separators=(',',':'))+'\n')
    print('SMB3_PLAYER_RESULT '+json.dumps({k:result[k]for k in('passed','core_bytes','stream_bytes','combined_Kirby_SMB3_core_bytes','ROM_files','Mesen')},separators=(',',':')),flush=True)
