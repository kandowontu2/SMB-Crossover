"""Unqualified25B changed-row proposal in existing Options code envelopes.

No ROM output/installation/native execution. Exactcurrent full-page producer
andcursorleafretained; actualpartial-return lifetimes remain an explicitgate.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
from verify_native_relocation import NesMPU
import plan_celeste_dmc_entry_1225 as Asm
import study_card_music_bpl_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
PARENT='4d9a296b983a9c87cd25ead15cad8a97029dd835c6139d1694c125423d4c7967'
KEY='Options_changed_row_25B_proposal_1225'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)
WRITER='''
FullEntry:
 clc
Row0:
 lda #$21
 sta $04
 lda #$65
 sta $03
 ldy $7eb8
 beq Row0Ready
 ldy #22
Row0Ready:
 jsr $bc92
 bcs $bc7c
Row1:
 lda #$22
 sta $04
 lda #$05
 sta $03
 ldy #44
 lda $7fe1
 beq Row1Ready
 ldy #66
Row1Ready:
 jsr $bc92
 bcs $bc7c
Cursor:
 lda #4
 sta $07
'''
TOGGLE='''
 lda $7308
 and #$b3
 beq $a75d
 lda $7eb9
 beq Outline
 cmp #3
 beq $a760
 cmp #2
 beq $a78a
 lda $7fe1
 eor #1
 sta $7fe1
 lda #$15
 bne Changed
Outline:
 lda $7eb8
 eor #1
 sta $7eb8
 lda #1
Changed:
 sec
 sta $016c
 lda #1
 sta $0104
 sta $016a
 lda #$bc
 sta $016d
 lda #$94
 jsr $015a
'''


def local_records(raw):
    writer,w=Asm.assemble(WRITER,0xbc00);toggle,t=Asm.assemble(TOGGLE,0xa71d)
    assert len(writer)==47 and(w['Row0'],w['Row1'],w['Cursor'])==(0xbc01,0xbc15,0xbc2b)
    assert len(toggle)==64 and t['Changed']==0xa747
    nav=raw[off(66,0xa6fb):off(66,0xa6fb)+34]
    expected=bytes.fromhex('adb97eae0873e008f008186901c9044c10a738e90129038db97ea928d02f')
    assert nav[:30]==expected
    at=nav.index(bytes.fromhex('a928'));after=nav[:at+1]+bytes.fromhex('2b')+nav[at+2:]
    spans=[]
    for bank,pc,data,role in((20,0xbc00,writer,'Existing47B QueueOptionsprefix'),
        (66,0xa71d,toggle,'Existing41B toggle+23B sharedcallunion'),(66,0xa6fb,after,'Existing34B deliverednavigation')):
        a=off(bank,pc);spans.append(dict(offset=a,before=raw[a:a+len(data)],after=data,role=role))
    return spans,dict(writer=w,toggle=t)


def apply(raw,spans,reverse=False):
    image=bytearray(raw)
    for r in spans:
        a,b=(r['after'],r['before'])if reverse else(r['before'],r['after']);at=r['offset']
        assert image[at:at+len(a)]==a and len(a)==len(b);image[at:at+len(a)]=b
    return bytes(image)


def unit(raw,pc,values,p=0x30,y=103):
    m=bytearray(65536);m[0xa000:0xc000]=raw[off(20,0xa000):off(20,0xa000)+8192]
    for a,v in values.items():m[a]=v
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=91,57,y,p,224;c.stPushWord(0x5aff)
    for _ in range(3000):
        if(c.pc,c.sp)==(0x5b00,224):return m,(c.a,c.x,c.y,c.p,c.sp),c.processorCycles
        c.step()
    raise AssertionError(('Queueunitbound',hex(c.pc)))


def packet(m):
    n=m[0x4ae];assert n<=84 and m[0x4af+n]==0
    data=bytes(m[0x4af:0x4af+n+1]);out=[];i=0
    while data[i]:
        count=data[i+2];assert 0<count<64
        out.append((data[i]*256+data[i+1],data[i+3:i+3+count]));i+=3+count
    assert i==n
    return data,out


def proof(raw,image):
    before=raw[off(20,0xbc92):off(20,0xbc92)+44]
    rows=Asm.instructions(before,0xbc92)
    forbidden={'ADC','SBC','CMP','CPX','CPY','ASL','LSR','ROL','ROR','CLC','SEC','PLP','RTI'}
    assert not any(r['op']in forbidden for r in rows),'BC92mustpreserveC'
    leaf=0
    for y in(0,22,44,66):
        for offset in(0,5,59):
            for flags in range(256):
                m,r,cycles=unit(image,0xbc92,{3:0x65,4:0x21,0x4ae:offset},flags,y=y)
                assert r[3]&1==flags&1;leaf+=1
    full=partial=0;first_delta=None
    for focus in range(4):
        for outlines in(0,1):
            for behavior in(0,1):
                for flags in(0x20,0x21,0x64,0xff):
                    values={0x7eb9:focus,0x7eb8:outlines,0x7fe1:behavior}
                    a,ar,ac=unit(raw,0xbc00,values,flags);b,br,bc=unit(image,0xbc00,values,flags)
                    assert ar==br and a[:0x180]==b[:0x180]and a[0x200:0x8000]==b[0x200:0x8000]
                    assert packet(a)[0]==packet(b)[0]and len(packet(b)[0])==71
                    full+=1
                    if focus<2:
                        c,cr,cc=unit(image,0xbc01 if focus==0 else 0xbc15,values,flags|1)
                        p,cmd=packet(c);old,allcmd=packet(a)
                        assert len(p)==26 and len(cmd)==1 and cmd[0]==allcmd[focus]
                        assert cr[0]==0 and cr[3]&1
                        if first_delta is None:first_delta=dict(focus=focus,full=ar,partial=cr,
                            scratch={f'{i:02X}':[a[i],c[i]]for i in(3,4,5,7)if a[i]!=c[i]})
                        partial+=1
    return dict(BC92_C_preservation=dict(instruction_count=len(rows),forbidden_C_writers=0,all256_status_cases=leaf),
        FullEntry_cases=full,FullEntry_exact_AXYP_SP_scratch_queue=True,initial_full_packet_bytes=70,
        partial_cases=partial,partial_packet_bytes=25,partial_selected_row_exact=True,
        raw_first_partial_return_delta=first_delta,
        pending='PartialX/Y/R0/R1/R4first-useandIRQ/NMIlifetimes, actualMain/PPUproducerhistoryandnativecycleacceptance. NoleafABImaskorsavingsclaim.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PARENT
    spans,labels=local_records(raw);image=apply(raw,spans);assert apply(image,spans,True)==raw
    assert image[off(20,0xbc2f):off(20,0xbc2f)+191]==raw[off(20,0xbc2f):off(20,0xbc2f)+191]
    q=dict(source_only=True,proposal_only=True,qualified=False,native_qualified=False,installed=False,Mesen=False,ROM_files=0,new_allocation=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=PARENT,candidate_SHA256=H(image),labels=labels,
        budgets=dict(writer=47,toggle_and_existing_shared_call=64,navigation=34),exact_inverse=True,
        cursor_BC2F_and_line_BC92_and_text_literal=True,templates=dict(writer=WRITER,toggle=TOGGLE),
        unit=proof(raw,image),records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in spans])
    with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('OPTIONS_CHANGED_ROW_PROPOSAL',H(image),H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
