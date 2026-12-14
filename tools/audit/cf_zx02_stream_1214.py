"""CF-owned512B ZX02 mount with PPU streaming and whole-image readback.

Adapted decoder: (c)2022 DMSC, MIT license reproduced in
measure_cf_zx02_1214.py. No ROM mutation or install API. The resident caller
owns forcedblank, mountingA2:A000, FF restoration and final cookie publish.
"""
import argparse
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

import measure_cf_zx02_1214 as Z

H=lambda b:sha256(b).hexdigest()
PREFIX=512
PAGES=15
FIRST=935
ORIGIN=0xa000
DIRECTORY=0xa1e0
MODE,SAVED_C,BANK,PAGE,RESULT=range(0xa1e9,0xa1ee)
INIT=0xa1f0
SOURCE='''
Entry:
 lda $7da1
 sta SavedC
 ldx #9
SaveZP:
 lda $80,x
 pha
 dex
 bpl SaveZP
 lda #0
 sta BankIndex
 sta Result
BankLoop:
 lda #0
 sta Mode
 jsr Run
 bcc Done
 lda #128
 sta Mode
 jsr Run
 bcc Done
 inc BankIndex
 lda BankIndex
 cmp #3
 bcc BankLoop
 lda #1
 sta Result
Done:
 lda SavedC
 sta $7da1
 sta $5116
 ldx #0
RestoreZP:
 pla
 sta $80,x
 inx
 cpx #10
 bcc RestoreZP
 lda Result
 lsr
 rts
Run:
 lda BankIndex
 clc
 adc #1
 sta $7da1
 sta $5116
 ldx #192
 cmp #2
 bne Destination
 ldx #197
Destination:
 stx Init+4
 lda BankIndex
 asl
 clc
 adc BankIndex
 tax
 lda Directory,x
 sta Page
 lda Directory+1,x
 sta Init+5
 lda Directory+2,x
 sta Init+6
 lda #3
 sta $5130
 lda Page
 sta $512b
 bit $2002
 lda Init+6
 sta $2006
 lda Init+5
 sta $2006
 lda $2007
 ldx #6
CopyInit:
 lda Init,x
 sta $80,x
 dex
 bpl CopyInit
 dex
Literal:
 ldy #1
 jsr GetElias
 jsr PutByte
 bcs NewOffset
 iny
 jsr GetElias
Copy:
 lda $85,x
 sbc $82,x
 sta $89,x
 inx
 bne Copy
 jsr PutByte
 bcc Literal
NewOffset:
 iny
 jsr GetElias
 beq Success
 dey
 tya
 lsr
 sta $81
 jsr GetByte
 ror
 sta $80
 ldy #1
 jsr EliasSkip
 iny
 bcc Copy
EliasLoop:
 asl $82
 rol
 tay
GetElias:
 asl $82
 bne EliasSkip
 jsr GetByte
 rol
 sta $82
EliasSkip:
 tya
 bcs EliasLoop
 rts
Success:
 lda $83
 bne BadEnd
 lda $84
 cmp #224
 bne BadEnd
 sec
 rts
BadEnd:
 clc
 rts
GetByte:
 txa
 bpl History
 lda $2007
 inc $85
 bne GetExit
 inc $86
 pha
 lda $86
 and #3
 bne SourcePop
 inc Page
 lda Page
 sta $512b
 bit $2002
 lda #12
 sta $86
 sta $2006
 lda #0
 sta $2006
 lda $2007
SourcePop:
 pla
GetExit:
 rts
History:
 lda ($87,x)
 inc $87,x
 bne HistoryExit
 inc $88,x
HistoryExit:
 rts
PutByte:
 stx $89
PutLoop:
 ldx $89
 jsr GetByte
 ldx #254
 bit Mode
 bpl Store
Compare:
 cmp ($85,x)
 bne VerifyFailure
 beq Advance
Store:
 sta ($85,x)
Advance:
 inc $83
 bne PutNext
 inc $84
PutNext:
 dey
 bne PutLoop
 asl $82
 rts
VerifyFailure:
 pla
 pla
 clc
 rts
'''


def program(directory):
    symbols=dict(Directory=DIRECTORY,Mode=MODE,SavedC=SAVED_C,BankIndex=BANK,
        Page=PAGE,Result=RESULT,Init=INIT)
    text=re.sub(r'\b(Init|Directory)\+(\d+)',lambda m:'$%04x'%(symbols[m[1]]+int(m[2])),SOURCE)
    code,labels=Z.Base.Asm.assemble(text,ORIGIN,symbols)
    assert len(code)<=DIRECTORY-ORIGIN,(len(code),DIRECTORY-ORIGIN)
    prefix=bytearray(b'\xff'*PREFIX);prefix[:len(code)]=code
    prefix[DIRECTORY-ORIGIN:DIRECTORY-ORIGIN+9]=bytes(v for row in directory for v in row)
    prefix[INIT-ORIGIN:INIT-ORIGIN+7]=bytes((0,0,128,0,192,0,12))
    return bytes(prefix),labels,len(code)


def compress(data,output,tool=None):
    output=Path(output).resolve()
    tool=Path(tool or 'build/shared-attribute-render-1214/zx02_audit.exe').resolve()
    receipt=json.loads((tool.parent/'receipt.json').read_text())['CF_ZX02_measurement_1214']
    assert H(tool.read_bytes())==receipt['compiler_executable_SHA256']
    source=output/'zx02_input.bin';target=output/'zx02_packed.bin'
    assert not source.exists()and not target.exists()
    try:
        source.write_bytes(data)
        result=subprocess.run([str(tool),'-f',str(source),str(target)],capture_output=True,text=True,timeout=300)
        assert result.returncode==0,result.stderr[-2000:]
        return target.read_bytes()
    finally:
        for p in(source,target):
            if p.exists():
                assert p.resolve().is_relative_to(output)
                p.unlink()


def layout(payload,output,tool=None):
    """Return exact15-page archive; caller composes it into its own candidate."""
    payload=bytes(payload);assert len(payload)==24576
    assert payload[8192:8192+1280]==b'\xff'*1280,'Mounted bank2 BSS must be restoredFF'
    inputs=(payload[:8192],payload[8192+1280:16384],payload[16384:])
    streams=[compress(data,output,tool)for data in inputs]
    directory=[];offset=PREFIX
    for stream in streams:
        ppu=0xc00+(offset%1024)
        directory.append((FIRST+offset//1024&255,ppu&255,ppu>>8));offset+=len(stream)
    prefix,labels,used=program(directory)
    archive=prefix+b''.join(streams)
    assert len(archive)<=PAGES*1024,(len(archive),PAGES*1024)
    return dict(archive=archive.ljust(PAGES*1024,b'\xff'),prefix=prefix,streams=streams,
        directory=directory,labels=labels,kernel_bytes=used,used_archive_bytes=len(archive),
        packed_bytes=sum(map(len,streams)),prefix_bytes=PREFIX,spare_bytes=PAGES*1024-len(archive),
        payload_SHA256=H(payload),archive_SHA256=H(archive.ljust(PAGES*1024,b'\xff')),
        output_banks=[1,2,3],output_starts=[0xc000,0xc500,0xc000],output_ends=[0xe000]*3,
        ZP_half_open=[0x80,0x8a],entry=ORIGIN)


class KernelMemory:
    """BufferedPPU source + eight distinct MMC5 WRAM banks; no NMI fixture."""
    def __init__(self,image,fault=None,status=0):
        self.data=bytearray((0x5a,))*65536
        self.ram=[bytearray((i*37+j*13+7)&255 for j in range(8192))for i in range(8)]
        self.ram[2][:PREFIX]=image['prefix']
        self.archive=image['archive'];self.cbank=0xce;self.fault=fault;self.status=status
        self.high=0;self.low=0;self.address=0;self.latch=1;self.buffer=0x65
        self.ppu_reads=0;self.writes=[];self.output_writes=[];self.maps=[]
        self[0x7da1]=0xce
    def __getitem__(self,at):
        if isinstance(at,slice):return bytes(self[i]for i in range(*at.indices(65536)))
        at&=65535
        if at==0x2002:self.latch=0;return self.status
        if at==0x2007:
            result=self.buffer;offset=self.address-0xc00;page=(self.high<<8)|self.low
            self.buffer=self.archive[(page-FIRST)*1024+offset]if FIRST<=page<FIRST+PAGES and 0<=offset<1024 else 0xff
            self.address=(self.address+1)&0x3fff;self.ppu_reads+=1;return result
        if 0x6000<=at<0x8000:return self.ram[0][at&8191]
        if 0xa000<=at<0xc000:return self.ram[2][at&8191]
        if 0xc000<=at<0xe000 and self.cbank<8:
            value=self.ram[self.cbank][at&8191]
            if self.fault==(self.cbank,at&8191)and self.ram[2][MODE-ORIGIN]&128:return value^1
            return value
        return self.data[at]
    def __setitem__(self,at,value):
        at&=65535;value&=255;self.writes.append((at,value))
        if at==0x5116:self.cbank=value;self.maps.append(value)
        elif at==0x5130:self.high=value&3
        elif at==0x512b:self.low=value
        elif at==0x2006:
            self.address=((value<<8)if not self.latch else((self.address&0xff00)|value));self.latch^=1
        elif 0x6000<=at<0x8000:self.ram[0][at&8191]=value
        elif 0xa000<=at<0xc000:self.ram[2][at&8191]=value
        elif 0xc000<=at<0xe000 and self.cbank<8:
            self.ram[self.cbank][at&8191]=value
            self.output_writes.append((self.cbank,at&8191,value))
        else:self.data[at]=value


def prove(image,payload):
    cases=[(None,status)for status in(0,0x40,0x80,0xc0)]
    cases.extend((fault,0)for fault in((1,0),(1,1023),(1,8191),(2,1280),(2,4096),(2,8160),(2,8191),(3,0),(3,8191)))
    rows=[]
    for fault,status in cases:
        m=KernelMemory(image,fault,status);before=[bytes(bank)for bank in m.ram]
        zp=bytes((i*29+17)&255 for i in range(10));m.data[0x80:0x8a]=zp
        c=Z.Base.NesMPU(memory=m,pc=ORIGIN);c.a,c.x,c.y,c.p,c.sp=83,71,109,0x31,224
        c.stPushWord(0x5aff);minimum=c.sp;compared=[]
        for steps in range(16000000):
            if(c.pc,c.sp)==(0x5b00,224):break
            minimum=min(minimum,c.sp)
            if c.pc==image['labels']['Compare']:
                target=m.data[0x83]|m.data[0x84]<<8
                compared.append((m.cbank,target&8191))
            assert m[c.pc]and c.disassemble[m[c.pc]][0]!='???',('Stream kernel opcode',hex(c.pc),fault)
            c.step()
        else:raise AssertionError(('Stream kernel bound',hex(c.pc),fault))
        assert bytes(m.data[0x80:0x8a])==zp and c.sp==224,'BorrowedZP/SP restored'
        assert m.cbank==m[0x7da1]==0xce,'Entry C mapping restored'
        assert all(bytes(m.ram[i])==before[i]for i in(0,4,5,6,7)),'Native/audio banks preserved'
        assert not any(at in(0x5113,0x5114,0x5115,0x5117,0x5123)for at,_ in m.writes),'Unowned mapper writes'
        assert bytes(m.ram[2][:image['kernel_bytes']])==image['prefix'][:image['kernel_bytes']],'Mounted code immutable'
        if fault is None:
            assert c.p&1,'Genuine stream success'
            assert bytes(m.ram[1])==payload[:8192]
            assert bytes(m.ram[2][1280:])==payload[8192+1280:16384]
            assert bytes(m.ram[3])==payload[16384:]
            expected=[(bank,offset)for bank,start in((1,0),(2,1280),(3,0))for offset in range(start,8192)]
            assert[(bank,offset)for bank,offset,_ in m.output_writes]==expected,'Each decoded byte stored once'
            assert compared==expected,'Every decoded byte independently read back once'
            assert m.maps==[1,1,2,2,3,3,0xce]
            assert bytes(m.ram[2][0x1fe0:0x1ff0])==bytes(16),'Cookie remains unpublished'
        else:assert not c.p&1,('Readback fault accepted',fault)
        row=dict(fault=fault,PPU_status=status,accepted=bool(c.p&1),cycles=c.processorCycles,
            steps=steps,minimum_SP=minimum,PPUDATA_reads=m.ppu_reads,
            decoded_stores=len(m.output_writes),readback_compares=len(compared),maps=m.maps)
        rows.append(row);print('CF_STREAM_CASE '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,cases=rows,all8_WRAM_banks_modeled=True,audio_banks4_7_exact=True,
        mapper5113_5115_5117_andSPR3_untouched=True,borrowedZP80_89_restored=True,
        bothpasses_all23296_payload_bytes=True,bank2_BSS_restore_owned_by_resident=True,
        scope='Actual6502 kernel, buffered PPUDATA via BG512B, mapped8-bank source/destination, two-pass echo and9persistent readback faults. No live NMI or actual resident/cookie constructor qualification.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--prove',action='store_true')
    args=ap.parse_args();raw=Z.ROM.read_bytes();payload=raw[2006032:2030608]
    import compose_cf_lossless_art_1214 as Art
    payload,body,shot,cookie,art_proof=Art.build(payload)
    image=layout(payload,args.output)
    result={k:v for k,v in image.items()if k not in('archive','prefix','streams')}
    result.update(passed=True,source_SHA256=H(Path(__file__).read_bytes()),
        stream_SHA256=list(map(H,image['streams'])),stream_bytes=list(map(len,image['streams'])),
        archive_base64=base64.b64encode(image['archive']).decode(),
        mounted_ABI='JSRA000 performsbank1/2/3 write+verify, restoresentryCshadow/5116 andZP80..89, returnsCsuccess;Awindow2 unchanged. ResidentrestoresFF C000..C4FF andpublishesheader.',
        actual_PPU_decoder_qualified=False,ROM_files=0,Mesen=False)
    result.update(new_cookie=cookie.hex(),art_source_SHA256=H(Path(Art.__file__).read_bytes()))
    if args.prove:
        result['actual_PPU_decoder']=prove(image,payload)
        result['actual_PPU_decoder_qualified']=True
    path=args.output/'receipt.json';outer=json.loads(path.read_text());outer['CF_ZX02_stream_1214']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print(json.dumps({k:result[k]for k in('kernel_bytes','stream_bytes','used_archive_bytes','spare_bytes','archive_SHA256')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
