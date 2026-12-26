"""Executable, unmounted Jay/Steve per-bank music staging experiment.

No ROM or native-emulator output.  This deliberately reports layout failures;
an independently executable component is not an installation qualification.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from collections import Counter
import music_source_pin_1221 as Pin
import analyze_music_ram6_staging_1215 as Data
from verify_native_relocation import NesMPU

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
EXT=0xda2c
LIMITS={'EXT':(EXT,466),'AUX':(0xd767,25),'SPLIT':(0xd943,22),'WAIT':(0xd900,67)}

# Only an already admitted score10/11 may call Entry.  Parent LoadIfNeeded
# owns AXYP, the live caller stack, ZP00..03 and the final native publication.
# The temporary child never changes D800 or DA26..DA2B ownership.  DA26/27
# are used only by the inherited linked-fragment reader, as before.
SOURCE='''
.segment "EXT"
Entry:
 sec
 sbc #10
 asl a
 sta Actor+1
 lda #$91
 sta TransferStore
 jsr Pass
 bcs Exit
 lda #$d1
 sta TransferStore
 jsr Pass
 bcs Exit
 ldx Actor+1
 jsr PrimeDecode
 bcs Exit
 ldx Actor+1
 inx
 jsr PrimeDecode
Exit:
 php
 lda #0
 sta $5113
 plp
 rts
Pass:
Actor:
 ldx #0
 lda InitialLow,x
 sta CarrierLow+1
 lda InitialMeta,x
 sta CarrierMeta+1
 lda #0
 sta $da26
 sta $da27
 jsr Transfer
 bcs PassExit
 inx
 jmp Transfer
PassExit:
 rts
Transfer:
 lda Banks,x
 sta $5113
 lda StartLow,x
 sta $00
 lda StartHigh,x
 sta $01
 ldy #0
TransferByte:
 jsr Fetch
TransferStore:
 sta ($00),y
 cmp ($00),y
 bne TransferBad
 inc $00
 bne TransferByte
 inc $01
 bpl TransferByte
 clc
 rts
TransferBad:
 sec
 rts
PrimeDecode:
 lda Banks,x
 sta $5113
 sta ActiveBank+1
 lda StartLow,x
 sta InputRead+1
 lda StartHigh,x
 sta InputRead+2
 jsr Prefetch
Decode:
 lda #0
 sta $00
 lda #$60
 sta $01
 ldy #0
Next:
 lda $01
 bmi Finished
 jsr CPUReader
 tax
 bpl Literal
 ora #$f0
 sta $03
 jsr CPUReader
 clc
 adc $00
 sta $02
 lda $03
 adc $01
 sta $03
 cmp #$60
 bcc DecodeBad
 txa
 lsr a
 lsr a
 lsr a
 lsr a
 sec
 sbc #5
 cmp #10
 bne Short
 jsr CPUReader
Short:
 tax
Copy:
 lda ($02),y
 jsr Emit
 inc $02
 bne SourceNext
 inc $03
SourceNext:
 dex
 bne Copy
 beq Next
Literal:
 inx
Lit:
 jsr CPUReader
 jsr Emit
 dex
 bne Lit
 beq Next
Finished:
 lda InputRead+2
 cmp #$81
 bne DecodeBad
 clc
 rts
DecodeBad:
 sec
 rts
Emit:
 pha
 lda $01
 bmi EmitBad
 cmp InputRead+2
 bcc EmitGood
 bne EmitBad
 lda $00
 cmp InputRead+1
 bcs EmitBad
EmitGood:
 pla
 sta ($00),y
 inc $00
 bne EmitExit
 inc $01
 jsr WaitNormalNMI
EmitExit:
 rts
EmitBad:
 pla
 jmp NestedBad
CPUReader:
 lda #0
 pha
 lda InputRead+2
 cmp #$80
 beq LastCached
 bcs ReaderBad
 jsr Prefetch
 pla
 rts
LastCached:
 inc InputRead+2
 pla
 rts
ReaderBad:
 pla
NestedBad:
 pla
 pla
 sec
 rts
Prefetch:
InputRead:
 lda $7fff
 sta CPUReader+1
 inc InputRead+1
 bne PrefetchExit
 inc InputRead+2
PrefetchExit:
 rts
Fetch:
 lda $da26
 bne ReadByte
 lda $da27
 bne BorrowHigh
CarrierMeta:
 lda #0
 and #3
 sta $5130
CarrierLow:
 lda #0
 sta $5127
 sta $512b
 bit $2002
 lda CarrierMeta+1
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 ora #$1c
 sta $2006
 lda CarrierMeta+1
 and #$1c
 asl a
 asl a
 asl a
 sta $2006
 lda $2007
 lda $2007
 sta $da26
 lda $2007
 sta $da27
 lda $2007
 sta CarrierLow+1
 lda $2007
 sta CarrierMeta+1
 lda $da26
 bne ReadByte
BorrowHigh:
 dec $da27
ReadByte:
 dec $da26
 lda $2007
 rts
.segment "AUX"
StartLow: .byte $c3,$44,$34,$f3
StartHigh: .byte $6b,$6f,$76,$67
Banks: .byte 5,6,5,6
InitialLow: .byte 71,0,42
InitialMeta: .byte 44,0,85
.segment "WAIT"
WaitNormalNMI:
 php
 pha
 lda $00
 pha
 lda $01
 pha
 lda #0
 sta $5113
 sta $0139
 lda $0779
 sta $2000
AwaitNMI:
 bit $0139
 bpl AwaitNMI
 lda $0779
 and #$7b
 sta $2000
ActiveBank:
 lda #0
 sta $5113
 pla
 sta $01
 pla
 sta $00
 pla
 plp
 rts
'''


def program():
    return Data.L.W.Routes.S.M.assemble(SOURCE,LIMITS)


def input_rows(raw):
    """Extract just the admitted immutable streams, not additional music."""
    rows=[]
    for tag,low,meta in ((10,71,44),(11,42,85)):
        # Linked fragments use >=16; keep the real ordinal and mutable link.
        s=Data.Stream(raw,[0]*18+[71,42],[0]*18+[44,85],tag+8)
        out=[];encoded=[];splits=[]
        for bank in (5,6):
            start=len(s.bytes)
            value=Data.decode(s,bank)
            encoded.append(bytes(s.bytes[start:]))
            out.append(value['SHA256'])
            splits.append(dict(bank=bank,index=s.index,remaining=s.limit-s.pos,
                pos=s.pos,limit=s.limit,base=s.base,next_low=s.lower[s.index],
                next_meta=s.meta[s.index],encoded_boundary=len(s.bytes)))
        rows.append(dict(tag=tag,encoded=encoded,output_SHA256=out,
            splits=splits,fragments=s.fragments))
    return rows


class Bus:
    """6502 component bus; no simulated normal-NMI claim is made."""
    def __init__(self,raw,obj,row,*,fault=None):
        self.memory=bytearray(65536);self.raw=raw;self.z=obj['symbols'];self.row=row
        self.ram=[bytearray([0xa5])*8192 for _ in range(8)]
        self.low=0;self.upper=0;self.page=0;self.v=0;self.toggle=0;self.buffer=0
        self.reads=0;self.writes=0;self.decode_writes=[0,0];self.min_gap=[8193,8193]
        self.input_reads=[0,0];self.unread_compare_checks=0
        self.decoding=False;self.waits=0;self.ptr_reads_past=False;self.fault=fault
        self.fault_used=False;self.stage_writes=0;self.payload_reads=0
        self.splits=[];self.pass_starts=0;self.trace_pc=0
        for name,(start,_) in LIMITS.items():
            data=obj['images'].get(name,b'');self.memory[start:start+len(data)]=data
        self.memory[0x779]=0xa8
        self.initial_ram7=bytes(self.ram[7]);self.initial_d800=bytes(self.memory[0xd800:0xd900])
    def __len__(self):return 65536
    def __getitem__(self,a):
        if isinstance(a,slice):return self.memory[a]
        if self.decoding and self.trace_pc==self.z['InputRead'] and a<0x9000:
            assert 0x6000<=a<0x8000,('Prefetch beyond staged bank',hex(a))
            self.input_reads[self.low-5]+=1
        if 0x6000<=a<0x8000:
            return self.ram[self.low][a-0x6000]
        if a==0x2002:self.toggle=0;return 0x80
        if a==0x2007:
            at=Data.CHR+(self.upper*256+self.page)*1024+(self.v&1023)
            value=self.raw[at];old=self.buffer;self.buffer=value;self.v=(self.v+1)&0x3fff;self.reads+=1
            if self.fault and self.fault[0]=='input' and self.reads==self.fault[1]:
                old^=self.fault[2];self.fault_used=True
            return old
        if a==0x139:
            # This is a component scheduling seam, not real NMI delivery.
            return self.memory[a]|0x80
        return self.memory[a]
    def __setitem__(self,a,v):
        v&=255
        if 0x6000<=a<0x8000:
            if self.decoding:
                assert self.low in (5,6),('Decoded bank',self.low)
                i=self.low-5;d=a-0x6000
                assert d==self.decode_writes[i],('Nonsequential output',i,d,self.decode_writes[i])
                next_read=self.memory[self.z['InputRead']+1]+256*self.memory[self.z['InputRead']+2]
                # 81xx marks exhausted cached input.  It owns no unread byte.
                gap=(min(next_read,0x8000)-a)
                assert gap>0,('Unread input overwrite',self.low,d,next_read)
                self.min_gap[i]=min(self.min_gap[i],gap);self.decode_writes[i]+=1
            else:
                self.stage_writes+=1
                if self.fault and self.fault[0]=='stage' and self.stage_writes==self.fault[1]:
                    v^=self.fault[2];self.fault_used=True
            self.ram[self.low][a-0x6000]=v;self.writes+=1;return
        self.memory[a]=v
        if a==0x5113:self.low=v
        elif a==0x5130:self.upper=v
        elif a==0x512b:self.page=v
        elif a==0x2006:
            if self.toggle==0:self.v=(v&63)*256;self.toggle=1
            else:self.v=(self.v&0xff00)|v;self.toggle=0


HARNESS='''
.segment "HARNESS"
Harness:
 php
 sei
 pha
 txa
 pha
 tya
 pha
 ldx #3
SaveZ:
 lda $00,x
 pha
 dex
 bpl SaveZ
 lda #SCORE
 jsr ENTRY
 php
 pla
 sta $0200
 ldx #0
PopZ:
 pla
 sta $00,x
 inx
 cpx #4
 bne PopZ
 pla
 tay
 pla
 tax
 pla
 plp
 rts
'''


def execute(raw,obj,row,*,fault=None,wrapped=False):
    m=Bus(raw,obj,row,fault=fault);z=obj['symbols']
    m.memory[:256]=bytes((i*37+5)&255 for i in range(256))
    m.memory[0x100:0x200]=bytes((i*19+3)&255 for i in range(256))
    live_stack=bytes(m.memory[0x1d8:0x200]);initial_z=bytes(m.memory[:256])
    if wrapped:
        # In-memory caller fixture only, outside the candidate's runtime image.
        source=HARNESS.replace('SCORE',str(row['tag'])).replace('ENTRY',str(z['Entry']))
        harness=Data.L.W.Routes.S.M.assemble(source,{'HARNESS':(0x300,128)})['images']['HARNESS']
        m.memory[0x300:0x300+len(harness)]=harness
    c=NesMPU(memory=m,pc=0x300 if wrapped else z['Entry']);c.a=row['tag'];c.x=0x39;c.y=0x67;c.p=0x71;c.sp=0xd7
    c.stPushWord(0x5aff);phase_cycles={};profile=Counter();visits=Counter();steps=0
    ranges=[('entry',z['Entry'],z['Pass']),('pass_setup',z['Pass'],z['Transfer']),
        ('transfer',z['Transfer'],z['PrimeDecode']),('prime',z['PrimeDecode'],z['Decode']),
        ('token_decoder',z['Decode'],z['Emit']),('emit_and_unread_guard',z['Emit'],z['CPUReader']),
        ('prefetch_reader',z['CPUReader'],z['Fetch']),('linked_PPU_reader',z['Fetch'],EXT+len(obj['images']['EXT'])),
        ('component_wait_seam',0xd900,0xd900+len(obj['images']['WAIT']))]
    for _ in range(2_000_000):
        m.trace_pc=c.pc
        visits[c.pc]+=1
        if c.pc==z['Pass']:
            m.pass_starts+=1;phase_cycles['pass'+str(m.pass_starts)]=c.processorCycles
        if c.pc==z['PrimeDecode']:
            m.decoding=True;phase_cycles['decode'+str(c.x&1)]=c.processorCycles
        if c.pc==z['Transfer'] and c.x&1:
            m.splits.append(dict(pass_number=m.pass_starts,remaining=m.memory[0xda26]+256*m.memory[0xda27],
                next_low=m.memory[z['CarrierLow']+1],next_meta=m.memory[z['CarrierMeta']+1],PPUv=m.v,
                physical_page=m.upper*256+m.page))
        if c.pc==z['WaitNormalNMI']:m.waits+=1
        if c.pc==0x5b00:break
        before=c.processorCycles;here=c.pc;c.step();steps+=1
        owner=next((name for name,start,end in ranges if start<=here<end),'caller_fixture')
        profile[owner]+=c.processorCycles-before
    else:raise AssertionError(('CPU bound',hex(c.pc),c.sp))
    exact=[H(m.ram[b])==row['output_SHA256'][b-5] for b in (5,6)]
    assert bytes(m.ram[7])==m.initial_ram7 and bytes(m.memory[0xd800:0xd900])==m.initial_d800
    assert bytes(m.memory[0x1d8:0x200])==live_stack
    success=not bool((m.memory[0x200] if wrapped else c.p)&1)
    if wrapped:
        assert [c.a,c.x,c.y,c.p,c.sp]==[row['tag'],0x39,0x67,0x71,0xd7]
        assert bytes(m.memory[:256])==initial_z
    assert m.input_reads==list(map(len,row['encoded'])) if success else True
    return dict(success=success,exact=exact,cycles=c.processorCycles,phase_cycles=phase_cycles,
        output_writes=m.decode_writes,minimum_unread_gap=m.min_gap,stage_writes=m.stage_writes,
        PPU_reads=m.reads,component_wait_seams=m.waits,AXYP_SP=[c.a,c.x,c.y,c.p,c.sp],
        component_steps=steps,cycles_by_region=dict(profile),routine_visits={name:visits[z[name]]for name in('Fetch','CPUReader','Prefetch','Emit')},
        input_prefetch_reads=m.input_reads,no_prefetch_past_8000=True,live_caller_stack_preserved=True,
        public_fixture_AXYP_ZP_SP_preserved=wrapped,RAM7_unchanged=True,D800_unchanged=True,
        split_snapshots=m.splits,fault_used=m.fault_used)


def eof_proof(raw,obj,row):
    results=[];z=obj['symbols']
    for pointer in (0x7fff,0x8000,0x8100):
        m=Bus(raw,obj,row);m.low=5;m.decoding=True
        m.memory[z['CPUReader']+1]=0x3c
        m.memory[z['InputRead']+1]=pointer&255;m.memory[z['InputRead']+2]=pointer>>8
        m.ram[5][-1]=0xa5
        c=NesMPU(memory=m,pc=z['CPUReader']);c.sp=0xd7;c.stPushWord(0x5aff)
        if pointer==0x8100:c.stPushWord(0x3fff)
        for _ in range(100):
            m.trace_pc=c.pc
            if c.pc==0x5b00:break
            c.step()
        else:raise AssertionError('EOF component bound')
        assert c.sp==0xd7
        if pointer==0x7fff:
            assert c.a==0x3c and m.input_reads==[1,0] and m.memory[z['CPUReader']+1]==0xa5
            assert m.memory[z['InputRead']+2]==0x80
        elif pointer==0x8000:
            assert c.a==0x3c and m.input_reads==[0,0] and m.memory[z['InputRead']+2]==0x81
        else:assert c.p&1 and m.input_reads==[0,0]
        results.append(dict(source_pointer=pointer,source_reads=m.input_reads,
            returned_A=c.a,returned_SP=c.sp,cycles=c.processorCycles,
            extra_request_unwinds_decoder=pointer==0x8100))
    return dict(passed=True,cases=results)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw,installed=Pin.read();obj=program();sizes={k:len(v) for k,v in obj['images'].items()}
    fit=all(sizes.get(k,0)<=n for k,(_,n) in LIMITS.items())
    rows=input_rows(raw);results=[]
    for row in rows:
        result=execute(raw,obj,row);assert result['success'] and all(result['exact']),result
        results.append(dict(tag=row['tag'],encoded_bytes=list(map(len,row['encoded'])),
            output_SHA256=row['output_SHA256'],real_splits=row['splits'],run=result))
    faults=[]
    for kind,ordinal in (('stage',1),('input',6)):
        result=execute(raw,obj,rows[0],fault=(kind,ordinal,1))
        assert not result['success'] and result['fault_used'] and result['output_writes']==[0,0]
        faults.append(dict(kind=kind,ordinal=ordinal,run=result))
    fixture=execute(raw,obj,rows[0],wrapped=True)
    assert fixture['success'] and all(fixture['exact'])
    q=dict(source_only=True,implementation=True,mounted=False,installable=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),installed_input_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),
        source=SOURCE,symbols=obj['symbols'],sizes=sizes,runtime_fits=fit,
        runtime_limits={k:list(v)for k,v in LIMITS.items()},rows=results,focused_faults=faults,public_caller_fixture=fixture,
        eof_boundary=eof_proof(raw,obj,rows[0]),rejected_for_speed=True,
        source_budget=dict(EXT_AUX_used=sizes['EXT']+sizes['AUX'],source512_maximum=512,WAIT_used=sizes['WAIT'],WAIT_maximum=67,
            original_generic_blocking_source_preserved_in_candidate=False,combined_generic_specialized_funded=False),
        cost_scope='RP2A03 instruction cycles from component bus; wait flags are immediately ready. No real normal-NMI, video or wall-clock wait included.',
        baseline_scope='Historical actual A146 Start music704879 cycles, not a fresh matched AEC2 baseline. Candidate is rejected even against this slower historical value.',
        cost_findings=[
            'Copy plus independent source replay/readback alone costs883633 Jay /809331 Steve cycles, before CPU decode; the entire old actual Jay load was704879.',
            'The SMC reader costs511298/468083 cycles across9465/8665 logical bytes, about54 cycles per byte before its caller JSR is counted. Its nested Prefetch call and PHA/PLA dominate.',
            'Per-output Emit and unread-input guard cost642616/647386 cycles across16384 writes, about39 cycles per output before caller JSR. Per-byte pointer increments also replace old fast indexed runs.',
            'Token decoder itself costs456599/466400 cycles, linked PPU fetch381224/349364, and transfer loop502301/459859.',
            'Sharing Prefetch inline saves12 cycles per input (113580/103980) and removing the immediate copy-pass readback CMP saves about5 per input (47325/43325). Those optimistic savings still leave more than2.2m cycles, so they do not support another candidate.',
            'A plausible faster direction requires direct-PPU token/decoder optimization or a substantially smaller compatible stream, rather than this extra staging and replay. Neither is demonstrated or authorized as a new candidate here.'],
        scope='6502 component execution and small caller save/restore fixture, no source mount integration.',
        remaining=['Runtime/source coexistence with all original blocking callers.',
            'Parent raw mount and real normal-NMI/IRQ/cache-header publication qualification.',
            'Carrier-header faults, arbitrary malformed encoded input, retry/cache-header commit and partial-output native isolation.',
            'Native wall time, input cadence, visible pixels, and exact-hash delivery.'])
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes()) if path.exists()else{}
    outer['Music_bank_staging_controller_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('MUSIC_BANK_CONTROLLER',sizes,'fits',fit,[(r['tag'],r['run']['cycles'],r['run']['output_writes'])for r in results],flush=True)


if __name__=='__main__':main()
