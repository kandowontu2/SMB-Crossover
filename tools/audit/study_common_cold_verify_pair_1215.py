"""Same139B common raw worker: source-funded two-byte verify prototype.

Source-only positive study. No production composer or resource grant is
inferred. Current descriptors/map/art/headers/callers remain literal.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import sys,argparse,json

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
import sonic_sms_compact_cold_worker_1110 as Source
import check_sonic_compact_cold_worker_1110 as Common
import qualify_prince_cold_bit_reader_1215 as Arena
import qualify_prince_cold_bit_reader_faults_1215 as Fields

H=lambda b:sha256(b).hexdigest()
AT=16+123*8192+0xf40
PARENT='b27a46ed9d378f2d48e7b42f559d6546bda590f59937874c21f1082287147b61'


def program():
    parent=Source.build()['new'];text=Source.worker_source(compact=True)
    old=''' lda #2
 sta CurrentBankC
 sta $5116
 lda #$c0
 sta R1
 ldy #2
 lda (R3),y
 tax
 ldy #0
 sty R0
BbColdZeroPage:
 lda #0
BbColdZeroByte:'''
    new=''' ldy #2
 sty CurrentBankC
 sty $5116
 lda (R3),y
 tax
 lda #$c0
 sta R1
 ldy #0
 sty R0
 tya
BbColdZeroPage:
BbColdZeroByte:'''
    text=Source.one(text,old,new)
    start=text.index('BbColdCopyRow:\n');end=text.index(' jsr BbColdMapRow',start)
    text=text[:start]+'''BbColdCopyRow:
 ldx #3
 lda R2
 iny
 cmp (R3),y
 bcc BbColdCodeRow
 dex
 sbc (R3),y
 ora #4
BbColdCodeRow:
 asl
 asl
 ora #$c0
 sta R1
BbColdMapped:
 stx CurrentBankC
 stx $5116
'''+text[end:]
    # Actual immutable row indices0..8 make mapper ADC(row*2+4) carry0.
    # No subsequent copy instruction changes carry, so SBC#3 with that C0
    # has exactly the old SEC/SBC#4 result including N/Z/C/V.
    text=Source.one(text,' lda R1\n sec\n sbc #4\n sta R1',' lda R1\n sbc #3\n sta R1')
    loop='''BbColdVerifyByte:
 lda $2007
 cmp (R0),y
 bne BbColdNo
 iny
 bne BbColdVerifyByte'''
    pair='''BbColdVerifyByte:
 lda $2007
 cmp (R0),y
 bne BbColdNo
 iny
 lda $2007
 cmp (R0),y
 bne BbColdNo
 iny
 bne BbColdVerifyByte'''
    text=Source.one(text,loop,pair)
    first=Source.assemble(text,Source.LAYOUT);no=first['symbols']['BbColdNo']
    assert no<=0xafc9,('Existing139B fit',hex(no))
    text=Source.one(text,'BbColdNo:\n clc',' nop\n'*(0xafc9-no)+'BbColdNo:\n clc')
    built=Source.assemble(text,Source.LAYOUT)
    assert built['symbols']['BbColdNo']==0xafc9 and built['symbols']['BbColdMainEnd']==0xafcb
    old=parent['images']['BB_COLD_PROPOSAL'][:139];new=built['images']['BB_COLD_PROPOSAL'][:139]
    assert parent['images']['BB_COLD_MAP']==built['images']['BB_COLD_MAP']
    return old,new,built,dict(envelope=139,failure=0xafc9,reclaimed_padding=0xafc9-no,
        funded_by=['Bank2 setup uses initialY2 and one TYA zero before all zero pages',
            'Single shared destination math and X3/DEX bank selector',
            'Typed row-loop Y0 permits INY instead of LDY1',
            'Actual unchanged mapper returns carry0; copy preserves it; SBC3 replaces SEC/SBC4'],
        verify='Two byte-ordered fresh PPUDATA reads per loop. Each byte compares and branches to original failure before next byte is read; no deferred mismatch check.')


def run(output):
    raw=Arena.T.ROM.read_bytes();assert H(raw)==PARENT
    old,new,built,fit=program();assert raw[AT:AT+139]==old
    image=raw[:AT]+new+raw[AT+139:]
    assert len(image)==len(raw)and raw[:AT]==image[:AT]and raw[AT+139:]==image[AT+139:]
    T,N,W=Arena.T,Arena.N,Arena.W
    q=dict(passed=False,source_only=True,source_qualified=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),prototype_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        old_hex=old.hex(),new_hex=new.hex(),fit=fit,rows=[])
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Common_cold_verify_pair_study_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    with T.context(),patch.object(W,'ControllerBus',Arena.Bus),patch.object(N,'Bus',Arena.Bus),patch.object(N,'NesMPU',Arena.CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',Arena.CPU),patch.object(T.B.Profile,'normal_nmi',Arena.Profile.normal_nmi):
        for owner,pointer in((37,0xafd2),(43,0xaffa)):
            machines=[];rows=[]
            for code in(raw,image):
                m=N.fresh(dict(W.Symbols.bundle(),raw=code));Fields.fields(m,owner)
                m[6],m[7]=pointer&255,pointer>>8
                Common.O.clear_logs(m);reads=m.ppu_reads
                row=Common.invoke(m,0xaf40,bank=0xfb)
                row['PPU_reads']=m.ppu_reads-reads
                assert row['P']&1 and len(m.ram)==8
                machines.append(m);rows.append(row)
            a,b=machines
            assert all(rows[0][v]==rows[1][v]for v in('A','X','Y','P','minimum_SP','PPU_reads')),('Public worker',rows)
            assert a.ram==b.ram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
            assert a.ppu_log==b.ppu_log and a.ppu_reads==b.ppu_reads and a.vram==b.vram and a.ppuctrl==b.ppuctrl
            assert a.ram_writes==b.ram_writes and not a.blocked and not b.blocked
            assert bytes(a[:0x17b])==bytes(b[:0x17b])and bytes(a[0x101+224:0x8000])==bytes(b[0x101+224:0x8000])
            delta=rows[0]['CPU']-rows[1]['CPU'];assert delta>0
            q['rows'].append(dict(owner=owner,actual_descriptor_pointer=pointer,parent=rows[0],prototype=rows[1],
                whole_worker_cycles_saved=delta,full8WRAM_maps_CHR_PPU_ordered_writes_public_exact=True))
            save();print('COMMON_COLD_PAIR_POSITIVE',owner,delta,rows[0]['CPU'],rows[1]['CPU'],flush=True)
    q.update(passed=True,scope='Whole actual common139B worker plus unchanged mapper, two current immutable resident descriptors, current8-bank initialized forced-blank arena and normal Safecall transport. All source rereads, byte order, final state/maps/hardware/ordered writes/public result exact. This is a positive prototype measurement only; broader callers/failures/IRQ/NMI and typed carry/Y induction remain unqualified.')
    save();print('COMMON_COLD_PAIR_STUDY_PASSED',fit,flush=True);return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
