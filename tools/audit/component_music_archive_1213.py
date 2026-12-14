"""Extend the Sunny cold loader after its last score write, before cookie commit.

All construction is memory-only. prepare_parts() accepts the Zelda split
component's real loader chunks, merges adjacent spans and translates WRAM4
A-view addresses to C, and WRAM7 C-view addresses to A. Only the final RAM7
decode aliases compressed input; its unused staging tail is restored to the
current decoded Sunny padding, qualified independently by the CPU checker.
"""
from hashlib import sha256
from pathlib import Path
import study_sunny_music_archive_codec_1212 as Codec
from component_compact_music_menu_1213 import assemble,off
H=lambda b:sha256(b).hexdigest()
PAGES=(519,523,667,735,846,933)
CHR=1048592
COOKIE=bytes([83,89,11,3])
PARENT='60a46a2b1d3ece2bb4fa1e19e7d4c768a90fdda3e4b0d0524e74ae82fe9b0adf'
RAM7_TAIL_FILL=0
BOOT='''
.segment "BOOT"
 ldx #0
 stx $da26
 stx $da27
 lda #7
 sta $da2a
 lda #2
 sta $da2b
Load:
 jsr $d9e1
 sta $db00,x
 inx
 bne Load
 jmp $db00
'''
LOADER='''
.segment "LOAD"
 lda #7
 sta $5115
 lda #0
 sta Row
Next:
 ldx Row
 lda Table,x
 sta $d8cb
 lda Table+1,x
 sta $d8cc
 lda Table+2,x
 sta $d8e7
 lda Table+3,x
 sta $d8e8
 lda Table+4,x
 sta $da28
 lda Table+5,x
 sta $da29
 sec
 lda #0
 sbc $da28
 sta $00
 sta $d8ac
 lda #$80
 sbc $da29
 sta $01
 sta $d8ad
 ldy #0
Copy:
 lda $da26
 ora $da27
 bne Mapped
 ldx PageIndex
 lda Pages,x
 sta $da2a
 lda Pages+1,x
 sta $da2b
 inx
 inx
 stx PageIndex
Mapped:
 jsr $d9e1
 sta ($00),y
 iny
 bne NoCarry
 inc $01
NoCarry:
 lda $da28
 bne Low
 dec $da29
Low:
 dec $da28
 lda $da28
 ora $da29
 bne Copy
 jsr $d800
 lda Row
 clc
 adc #6
 sta Row
 cmp #TableSize
 beq Done
 jmp Next
Done:
TAIL_CLEANUP
 lda #$53
 sta $dff0
 lda #$59
 sta $dff1
 lda #11
 sta $dff2
 lda #3
 sta $dff3
 lda #$be
 sta $5115
 lda #0
 sta $5113
 rts
Row: .byte 0
PageIndex: .byte 0
Pages: .word 523,667,735,846,933
Table:
'''

def prepare_parts(chunks):
    """Merge adjacent real split chunks, returning decoder CPU-address pairs."""
    if isinstance(chunks,dict):chunks=chunks['chunks']
    mapped=[]
    for chunk in chunks:
        bank=chunk['physical_bank'];pc=chunk['origin'];data=bytes(chunk['data'])
        assert data and bank in(4,7)
        assert (bank==4 and 0xa000<=pc<0xc000)or(bank==7 and 0xc000<=pc<0xe000)
        mapped.append((bank,pc+(0x2000 if bank==4 else -0x2000),data))
    mapped.sort(key=lambda row:(row[0],row[1]))
    merged=[]
    for bank,pc,data in mapped:
        if merged and merged[-1][0]==bank:
            prev_bank,prev_pc,prev_data=merged[-1]
            assert prev_pc+len(prev_data)<=pc,'Split chunks overlap'
            if prev_pc+len(prev_data)==pc:
                merged[-1]=(bank,prev_pc,prev_data+data);continue
        merged.append((bank,pc,data))
    assert sum(bank==7 for bank,pc,data in merged)==1,'One final contiguous RAM7 decode is required'
    assert merged[-1][0]==7
    return [(pc,data)for bank,pc,data in merged]


def archive_details(parts):
    if isinstance(parts,dict):parts=prepare_parts(parts)
    else:
        parts=list(parts)
        if parts and isinstance(parts[0],dict):parts=prepare_parts(parts)
    assert parts
    # Only the final decode may write to the scratch bank.
    rows=[];packed=bytearray();entries=[]
    for i,(pc,blob) in enumerate(parts):
        blob=bytes(blob);assert blob
        if i==len(parts)-1:
            assert 0xb0b8<=pc and pc+len(blob)<=0xc000
        else:
            assert any(lo<=pc and pc+len(blob)<=hi for lo,hi in ((0xc56b,0xcd17),(0xdc00,0xdff0)))
        encoded=Codec.encode(blob)
        assert 0<len(encoded)<=3912
        rows.extend((pc,len(blob),len(encoded)))
        packed.extend(encoded)
        entries.append(dict(address=pc,raw=blob,packed=encoded,
                            bank=7 if i==len(parts)-1 else 4,input_CPU=0x8000-len(encoded)))
    # Every compressed input is staged inside the original RAM7 padding.
    # After the last decode, restore its unowned tail; all inputs are consumed.
    cleanup=[' lda #$%02x'%RAM7_TAIL_FILL];at=parts[-1][0]+len(parts[-1][1]);index=0
    while at<0xc000:
        count=min(256,0xc000-at)
        cleanup+=[' ldx #0','ClearTail%d:'%index,' sta $%04x,x'%at,' inx']
        if count<256:cleanup+=[' cpx #%d'%count]
        cleanup+=[' bne ClearTail%d'%index];at+=count;index+=1
    assert len(rows)*2<256
    loader=LOADER.replace('TAIL_CLEANUP','\n'.join(cleanup)if index else'')
    text='TableSize=%d\n'%(len(rows)*2)+BOOT+loader+' .word '+','.join(map(str,rows))+'\n'
    assembly=assemble(text,{'BOOT':(0xd9c2,31),'LOAD':(0xdb00,256)})
    images=assembly['images']
    payload=bytes(images['LOAD']).ljust(256,b'\x00')+packed
    assert len(payload)<=6144,len(payload)
    return dict(boot=bytes(images['BOOT']).ljust(31,b'\xea'),payload=bytes(payload),
                rows=entries,assembly=assembly,parts=parts,
                final_tail_start=parts[-1][0]+len(parts[-1][1]),final_tail_fill=RAM7_TAIL_FILL)


def archive(parts):
    p=archive_details(parts)
    return p['boot'],p['payload']

def apply(raw,parts):
    boot,payload=archive(parts)
    start=CHR+743*1024
    assert H(raw[start:start+13243])=='4f1ff4247380bc8e7e93b7b6e1c517c1c2e8733dd8a0d9cd11f5269a12e6f8ba'
    out=bytearray(raw)
    out[start+0x1c2:start+0x1e1]=boot
    at=off(62,0xa154)
    check=bytes.fromhex('adf2dfc90a')
    assert raw[at:at+289].count(check)==1
    pos=raw.index(check,at,at+289)
    out[pos+4]=COOKIE[2]
    for i,page in enumerate(PAGES):
        data=payload[i*1024:(i+1)*1024]
        addr=CHR+page*1024
        assert raw[addr:addr+1024]==bytes([255 if page==933 else 0])*1024
        out[addr:addr+len(data)]=data
    return bytes(out)
