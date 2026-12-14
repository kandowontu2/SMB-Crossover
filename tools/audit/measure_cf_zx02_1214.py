"""Pinned ZX02 compressor and independent real6502 decoder measurement.

No ROM/CHR mutation. Temporary compiler/input/output files are removed; the
existing one-file renderer aggregate receives the small receipt. The codec
proof is flat memory, not a grant or a mapped cold-loader qualification.

6502 decoder adapted from dmsc/zx02, (c)2022 DMSC, MIT License:
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the Software), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions: The above copyright
notice and this permission notice shall be included in all copies or
substantial portions of the Software. THE SOFTWARE IS PROVIDED AS IS, WITHOUT
WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE
LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE
SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import urllib.request

import compose_shared_metasprite_loop_1129 as Base

COMMIT='7ffa0e782c9f5718a8d77ba021c6babc78c7fe19'
UPSTREAM='https://github.com/dmsc/zx02'
URL='https://raw.githubusercontent.com/dmsc/zx02/'+COMMIT+'/'
SOURCES=('src/zx02.h','src/memory.h','src/memory.c','src/optimize.c','src/compress.c','src/zx02.c')
GCC=Path('C:/Strawberry/c/bin/gcc.exe')
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
H=lambda data:sha256(data).hexdigest()

# Same ROM-safe algorithm as upstream6502/zx02-small.asm. Labels and syntax
# are made explicit for the existing in-memory assembler; ZP80..89 only.
DECODER='''
Init:
 .byte 0,0,128,0,128,0,32
Decode:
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
 beq Exit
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
GetByte:
 lda ($87,x)
 inc $87,x
 bne Exit
 inc $88,x
Exit:
 rts
PutByte:
 stx $89
PutLoop:
 ldx $89
 jsr GetByte
 ldx #254
 sta ($85,x)
 inc $83
 bne PutNext
 inc $84
PutNext:
 dey
 bne PutLoop
 asl $82
 rts
'''


def fetch(name):
    request=urllib.request.Request(URL+name,headers={'User-Agent':'SMBCrossoverCodecAudit'})
    return name,urllib.request.urlopen(request,timeout=30).read()


def decoder_proof(packed,expected):
    text=DECODER.replace('Init:\n .byte 0,0,128,0,128,0,32\n','')
    body,labels=Base.Asm.assemble(text,0x607,{'Init':0x600})
    code=bytes((0,0,128,0,128,0,32))+body
    assert len(code)==121,len(code)
    class Memory(bytearray):
        def __setitem__(self,key,value):
            if isinstance(key,int)and getattr(self,'watch',False):self.writes.append((key,value))
            return super().__setitem__(key,value)
    m=Memory((0x5a,)*65536);m[0x600:0x600+len(code)]=code
    assert 0x2000+len(packed)<0x8000
    m[0x2000:0x2000+len(packed)]=packed
    c=Base.NesMPU(memory=m,pc=labels['Decode']);c.a,c.x,c.y,c.p,c.sp=83,71,109,0x31,224
    c.stPushWord(0x5aff);m.writes=[];m.watch=True;minimum=c.sp
    for steps in range(8000000):
        if(c.pc,c.sp)==(0x5b00,224):break
        minimum=min(minimum,c.sp)
        assert m[c.pc]and c.disassemble[m[c.pc]][0]!='???',('ZX02 opcode',hex(c.pc))
        c.step()
    else:raise AssertionError(('ZX02 bound',hex(c.pc)))
    assert bytes(m[0x8000:0x8000+len(expected)])==expected,'Real6502 roundtrip'
    output=[at for at,_ in m.writes if at>=0x8000]
    assert output==list(range(0x8000,0x8000+len(expected)))
    assert all(0x80<=at<=0x89 or 0x100<=at<0x200 or 0x8000<=at<0x8000+len(expected)for at,_ in m.writes)
    assert bytes(m[0x600:0x600+len(code)])==code,'Decoder ROM-safe'
    return dict(passed=True,decoder_bytes=len(code),decoder_SHA256=H(code),cycles=c.processorCycles,
        steps=steps,minimum_SP=minimum,output_bytes=len(output),exact_output=True,
        output_once_in_order=True,ZP_half_open=[0x80,0x8a],ROM_safe=True,
        scope='Isolated actual6502 execution with direct contiguous source/destination. No actual MMC5 mapping, PPU streaming, readback or audio bank claim.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--keep-tool',action='store_true')
    args=ap.parse_args();root=args.output.resolve();before={p.resolve()for p in root.iterdir()if p.is_file()}
    path=root/'receipt.json';assert path.exists()
    executable=root/'zx02_audit.exe';input_path=root/'zx02_input.bin';output_path=root/'zx02_packed.bin'
    for p in(executable,input_path,output_path):assert not p.exists()
    raw=ROM.read_bytes();payload=raw[1048592+935*1024:1048592+959*1024]
    assert len(payload)==24576
    try:
        with ThreadPoolExecutor(max_workers=6)as workers:sources=dict(workers.map(fetch,SOURCES))
        # One C translation unit, piped into GCC, avoids a compiler/source tree.
        amalgam='\n'.join(re.sub(r'^#include "(?:zx02|memory)\.h"\s*$','',sources[name].decode(),flags=re.M)for name in SOURCES)
        env=dict(os.environ,TEMP=str(root),TMP=str(root))
        built=subprocess.run([str(GCC),'-pipe','-O3','-DNDEBUG','-x','c','-','-o',str(executable)],
            input=amalgam,text=True,capture_output=True,env=env,timeout=60)
        assert built.returncode==0,built.stderr[-3000:]
        rows=[]
        for name,data in[('all24K',payload),*((str(index)+'_8K',payload[index*8192:(index+1)*8192])for index in range(3))]:
            input_path.write_bytes(data)
            run=subprocess.run([str(executable),'-f',str(input_path),str(output_path)],capture_output=True,text=True,timeout=300)
            assert run.returncode==0,(name,run.stderr[-2000:])
            packed=output_path.read_bytes();proof=decoder_proof(packed,data)
            rows.append(dict(name=name,raw_bytes=len(data),packed_bytes=len(packed),packed_SHA256=H(packed),
                input_SHA256=H(data),compressor_result=run.stdout.splitlines()[-1],decoder=proof))
            print('ZX02_CASE '+json.dumps(dict(name=name,packed=len(packed),decode_cycles=proof['cycles'])),flush=True)
        result=dict(passed=True,parent_SHA256=H(raw),CF_raw_SHA256=H(payload),upstream=UPSTREAM,commit=COMMIT,
            source_bindings={name:H(data)for name,data in sources.items()},decoder_source_SHA256=H(DECODER.encode()),
            cases=rows,independent_three_bank_bytes=sum(row['packed_bytes']for row in rows[1:]),
            source_SHA256=H(Path(__file__).read_bytes()),ROM_files=0,Mesen=False,
            compiler_executable_SHA256=H(executable.read_bytes()),compiler_executable=str(executable),
            note='Pool935..958 is not exclusive: Bowser cold physical943 alias must first redirect to byte-identical925 before any overwrite. No current carrier mutation.')
        outer=json.loads(path.read_text());outer['CF_ZX02_measurement_1214']=result
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        print('ZX02_RESULT '+json.dumps(dict(all24K=rows[0]['packed_bytes'],independent8K=result['independent_three_bank_bytes'],
            decoder_bytes=rows[0]['decoder']['decoder_bytes'],receipt_SHA256=H(path.read_bytes()))),flush=True)
    finally:
        for p in root.iterdir():
            resolved=p.resolve()
            if p.is_file()and resolved not in before:
                assert resolved.is_relative_to(root)
                if args.keep_tool and resolved==executable.resolve():continue
                p.unlink()
        assert {p.resolve()for p in root.iterdir()if p.is_file()}==before|({executable.resolve()}if args.keep_tool else set())


if __name__=='__main__':main()
