"""Separate paired-copy child of frozenbc1c: layout/data proofs only.

No6502 instructions execute. This retains every predecessor identity and
uses only the same scoped A14/source512/C108206 records.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
from py65.devices.mpu6502 import MPU
import study_music_c108_pulse_alternative_1225 as B
import analyze_music_ram6_staging_1215 as Streams

H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_paired_speed_layout_1225'
BASE_SOURCE='d3b530b1116537021070c004dd3fca3add2942f2bf5bfcd7e0f4ccc8cfa2bd42'
BASE_IMAGE='bc1c87a07acca526c37ffd1527a5681fa936700c3a7c4584ceb5d07d192546f9'


def replace(text,old,new):
    assert text.count(old)==1,(old,text.count(old))
    return text.replace(old,new,1)


def program():
    assert H(Path(B.__file__).read_bytes())==BASE_SOURCE
    before=B.program();text=before['source']
    text=replace(text,'More:\n pha\n lda #0\n sta $dff0\n','More:\n pha\n lda #0\n sta $dff0\n sta $04\n')
    text=replace(text,' lda #$1e\n sta $2006\n ldx #0\n stx $2006\n',' lda #$1e\n sta $2006\n inx\n stx $2006\n')
    text=replace(text,'OldDecode:\n sta $0145\n sta $5115\n lda #0\n sta $04\n','OldDecode:\n sta $0145\n sta $5115\n')
    text=replace(text,'''Copy:
 lda ($06),y
 sta ($04),y
 iny
 dex
 bne Copy
''','''Copy:
 lda ($06),y
 sta ($04),y
 iny
 dex
 beq Advance
 lda ($06),y
 sta ($04),y
 iny
 dex
 bne Copy
''')
    restore=' lda #$8e\n sta $0145\n sta $5115\n'
    text=replace(text,' cmp #$c0\n bne Next\n'+restore+' rts',' cmp #$c0\n bne Next\n rts')
    text=replace(text,' jsr MusicExit\n stx $5115\nLoaded:\n',' jsr MusicExit\nLoaded:\n'+restore)
    text=replace(text,'BlockingExit:\n ldx #$8e\n stx $0145\n rts','BlockingExit:\n rts')
    asm=B.A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble;obj=asm(text,before['layout']);z=obj['symbols']
    sizes={k:len(v)for k,v in obj['images'].items()}
    assert sizes['EXT']==464 and sizes['LOAD']==250 and sizes['HELPER']==119
    assert sizes['AUX']==24 and sizes['SPLIT']==19
    for label in('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert z[label]==before['obj']['symbols'][label],label
    assert z['Pulse']>>8==z['Fetch']>>8 and(z['Pulse']&255)!=(z['Fetch']&255)
    assert z['MusicPrepare']==0xaf32 and z['MusicGate']+45==0xaf32+119
    return dict(parent=before['parent'],obj=obj,source=text,layout=before['layout'],sizes=sizes,before=before)


def zero_low_data(raw,p):
    obj=p['obj'];z=obj['symbols'];images=obj['images']
    def take(label,n,segment,origin):return list(images[segment][z[label]-origin:z[label]-origin+n])
    lower=take('Lower',24,'EXT',0xda2c);meta=take('Meta',24,'AUX',0xd767);starts=take('StreamStart',10,'SPLIT',0xd943)
    pages=take('Pages',3,'SPLIT',0xd943);high=take('High',3,'SPLIT',0xd943);low=take('Low',3,'SPLIT',0xd943)
    rows=[]
    for tag in range(1,16):
        if tag>=6:s=Streams.Stream(raw,lower,meta,starts[tag-6]&127)
        else:s=Streams.Stream(raw,linear=(111 if tag==2 else 308 if tag==1 else 476)*1024)
        banks=(5,6)if tag in(1,3,4,5)or(tag>=6 and starts[tag-6]&128)else(5,)
        for bank in banks:
            if bank==6 and tag in(3,4,5):s.linear=(pages[tag-3]+256)*1024+high[tag-3]*256+low[tag-3]
            out=bytearray();lo=0;hi=0xa0;tokens=0;zero_counts=0
            while len(out)<8192:
                token=s.read()
                if token<128:
                    length=token+1;out.extend(s.read()for _ in range(length))
                else:
                    offset=s.read();distance=4096-(token&15)*256-offset;length=(token>>4)-5
                    if length==10:
                        length=s.read()
                        if not length:zero_counts+=1;length=256
                    assert 0<distance<=len(out),(tag,bank,len(out),distance)
                    for _ in range(length):out.append(out[-distance])
                assert len(out)<=8192 and 0<length<256,(tag,bank,length,zero_counts)
                total=lo+length;lo=total&255;hi+=total>>8;tokens+=1
                assert (hi-0xa0)*256+lo==len(out)
            assert lo==0 and hi==0xc0 and len(out)==8192
            rows.append(dict(tag=tag,bank=bank,tokens=tokens,output_bytes=8192,final_low=lo,final_high=hi,
                zero_count256_tokens=zero_counts,output_SHA256=H(out)))
    assert len(rows)==26
    return dict(passed=True,banks=len(rows),rows=rows,
        scope='Pure immutable archive parse and destination arithmetic, noCPU. Every token has length1..255, never overshoots, and advances actual low/high by its length; each exact8192B output therefore exits04=0/05=C0. Malformed archives and interrupt clobbers excluded.')


def static_contracts(raw,p):
    obj=p['obj'];z=obj['symbols'];instructions=obj['instructions']
    calls=[r for r in instructions if r['op']in('JSR','JMP')and r.get('operand')==z['Route']]
    assert len(calls)==1 and calls[0]['op']=='JSR'
    assert ' ldx #7\nSaveZ:\n lda $00,x\n pha\n dex\n bpl SaveZ\n tya\n jsr Route\n'in p['source']
    route=p['source'].split('Route:\n',1)[1].split('PageOne:',1)[0]
    assert route.startswith(' beq RestoreSunny\nMore:\n pha\n lda #0\n sta $dff0\n sta $04\n')
    assert route.count(' inx\n')==1 and 'ldx'not in route
    refs=[]
    for r in instructions:
        operand=r.get('operand')
        if 0xda2c<=r['pc']<0xdbfe and operand is not None and 0xa000<=operand<0xc000:
            refs.append(r)
            assert (r['op']=='JSR'and operand in(z['MusicPrepare'],z['MusicExit']))or(r['op']=='LDA'and operand==z['Tags'])
    assert len(refs)==3
    loaded=[r for r in instructions if z['Loaded']<=r['pc']<z['Fetch']]
    assert [(r['op'],r.get('operand'))for r in loaded[:5]]==[('LDA',0x8e),('STA',0x145),('STA',0x5115),('PLA',None),('TAX',None)]
    assert loaded[5]['op']=='LDA'and loaded[5]['operand']==z['Tags']
    after_exit=p['source'].split(' jsr MusicExit\n',1)[1].split(' lda Tags,x\n',1)[0]
    assert after_exit=='Loaded:\n lda #$8e\n sta $0145\n sta $5115\n pla\n tax\n'
    helper_exit=p['source'].split('MusicExit:\n',1)[1].split('MusicGate:',1)[0]
    assert 'BlockingExit:\n rts\n'in helper_exit and '$0145'not in helper_exit and 'ldx'not in helper_exit
    # The complete native reader is literal in the original1KiB prefix.
    base=1048592+743*1024;code=raw[base+0x1e1:base+0x226];assert len(code)==69 and code[:3]==bytes.fromhex('ad26da')
    cpu=MPU();sizes=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
    at=0;reader=[]
    while at<len(code):
        op,mode=cpu.disassemble[code[at]];n=sizes[mode];operand=code[at+1]if n==2 else code[at+1]|code[at+2]<<8 if n==3 else None
        assert mode not in('abs','abx','aby','ind')or not 0xa000<=operand<0xc000
        assert not(op in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')and mode in('zpg','zpx','zpy')and operand==4)
        reader.append(dict(pc=0xd9e1+at,op=op,mode=mode,operand=operand));at+=n
    assert at==len(code)
    return dict(passed=True,Route_JSR_PC=calls[0]['pc'],Awindow_refs=refs,native_reader_SHA256=H(code),native_reader_instructions=reader,
        X_FF='Sole compiled RouteJSR is after LDX7/SaveZ DEX/BPL exitsFF; TYA and every instruction through More source setup leaveX unchanged until INX. INX FF->0 matches oldLDX0 flags and value. Full external/indirect caller closure remains the scoped parent contract.',
        later_decodes='No A14 read between banks: only C4 instructions/state/SPLIT tables and D9E1 reader; the reader neither accessesA000..BFFF nor writesZP04. Each valid prior output exits04=0; nextOldDecode only replaces05=A0.',
        Loaded='Every code/data A14 reference inEXT is the final Tags read after Loaded LDA8E/STA0145/STA5115. Helpercalls explicitly mapA108. AfterMusicExit noX use until targetTAX and noA use beforeLDA8E.',
        helper_exit='CurrentBankEC/physicalA108 remain coherent through helperRTS. Loaded restores fromC4; all transient interrupt behavior still requires new tests.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==B.A.PIN
    p=program();before_records,_=B.local_records(raw,p['before']);baseline=B.apply(raw,before_records);assert H(baseline)==BASE_IMAGE
    data=zero_low_data(raw,p);contracts=static_contracts(raw,p)
    records,grant=B.local_records(raw,p);image=B.apply(raw,records);assert B.apply(image,records,True)==raw
    at,end=grant['file_half_open'];bank=16+108*8192
    assert image[bank:at]==raw[bank:at]and image[end:bank+8192]==raw[end:bank+8192]
    z=p['obj']['symbols'];q=dict(source_only=True,layout_only=True,source_qualified=False,native_qualified=False,installed=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),separate_scalar_candidate_SHA256=BASE_IMAGE,candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),frozen_scalar_source_SHA256=BASE_SOURCE,sizes=p['sizes'],
        EXT_unused=466-p['sizes']['EXT'],helper_unused=206-p['sizes']['HELPER'],source_used=510,
        exact_preimage_and_local_inverse=True,C108_core_and_raw_page_literal=True,A62_and_D800_literal=True,
        static_contracts=contracts,zero_output_low_proof=data,
        helper_hex=p['obj']['images']['HELPER'].hex(),images_SHA256={k:H(v)for k,v in p['obj']['images'].items()},
        symbols={k:z[k]for k in('More','Route','SaveZ','PageOne','OldDecode','Copy','Advance','Loaded','Pulse','Fetch','MusicPrepare','MusicExit','BlockingExit','MusicGate')},
        source=p['source'],pending=['Root layout review before anyCPU execution; bc1c and its prior32/foreign/cadence receipts remain frozen.',
            'New complete public cold/warm and actual foreign caller equivalence; exact output-low entry/exit and all phased map/state paths.',
            'Admitted actualStart10/11, nativeNMI/IRQ preservation of04..07 between banks, token rearm bound and physicalmask/cadence.',
            'Refreshed child reader closure, failures/retries, native visibility/playback/delivery. No production grant.'])
    path=a.output/'receipt.json';old=path.read_bytes();outer=json.loads(old);assert KEY not in outer
    end=old.rfind(b'}');extra=json.dumps(KEY).encode()+b':'+json.dumps(q,separators=(',',':')).encode()
    new=old[:end]+b','+extra+old[end:];temp=path.with_name('receipt.speed.tmp');temp.write_bytes(new);temp.replace(path)
    assert H(Path(B.__file__).read_bytes())==BASE_SOURCE
    print('C108_PAIRED_SPEED_LAYOUT',H(image),p['sizes'],len(data['rows']),contracts['Route_JSR_PC'],flush=True)


if __name__=='__main__':main()
