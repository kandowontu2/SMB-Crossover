"""One separate same-page literal batching layout/positive study only."""
from pathlib import Path
from hashlib import sha256
import argparse,json,time
import compose_music_literal_inline_1221 as Parent

F,Pin=Parent.Frozen,Parent.Frozen.Pin
S=F.S
H=lambda b:sha256(b).hexdigest()


def program():
    before=Parent.program()['after'];text=Parent.program()['source'];replace=S.Token.Reader.L.replace
    text=replace(text,'''Fetch:
 lda $da26
 beq CheckHigh
ReadByte:
 dec $da26
 lda $2007
 rts
CheckHigh:
 lda $da27
 bne BorrowHigh
RefillCall:
 jsr $d9e1
 rts
BorrowHigh:
 dec $da27
 jmp ReadByte
''','''Fetch:
 lda $da26
 bne ReadByte
CheckHigh:
 lda $da27
 beq RefillCall
BorrowHigh:
 dec $da27
ReadByte:
 dec $da26
 lda $2007
 rts
RefillCall:
 jmp $d9e1
''')
    text=replace(text,'''ReadSite1:
 lda $da26
 beq LiteralCold
 dec $da26
 lda $2007
LiteralReady:
 sta ($00),y
 iny
 dex
 bpl Lit
 bmi Advance
''','''ReadSite1:
 txa
 cmp $da26
 bcs LiteralSlow
 eor #$ff
 adc $da26
 sta $da26
LiteralFast:
 lda $2007
 sta ($00),y
 iny
 dex
 bpl LiteralFast
 bmi Advance
LiteralSlow:
 jsr Fetch
 sta ($00),y
 iny
 dex
 bpl LiteralSlow
 bmi Advance
''')
    text=replace(text,'LiteralCold:\n jsr Fetch\n jmp LiteralReady\n','')
    text=replace(text,'''Copy:
 lda ($02),y
 sta ($00),y
 iny
 dex
 beq Advance
 lda ($02),y
 sta ($00),y
 iny
 dex
 bne Copy
''','''Copy:
 lda ($02),y
 sta ($00),y
 iny
 dex
 bne Copy
''')
    after=S.Token.Reader.L.W.Routes.S.M.assemble(text,{'HOOK':(0xa2ec,660),'EXT':(0xda2c,466),'AUX':(0xd767,25)})
    sizes={k:len(v)for k,v in after['images'].items()};assert sizes=={'HOOK':660,'EXT':465,'AUX':24},sizes
    assert before['images']['HOOK']==after['images']['HOOK']and before['images']['AUX']==after['images']['AUX']
    for name in('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert before['symbols'][name]==after['symbols'][name],name
    z=after['symbols'];fast=[r for r in after['instructions']if z['LiteralFast']<=r['pc']<z['LiteralSlow']]
    assert[(r['op'],r['mode'],r.get('operand'))for r in fast]==[
        ('LDA','abs',0x2007),('STA','iny',0),('INY','imp',None),('DEX','imp',None),
        ('BPL','rel',z['LiteralFast']),('BMI','rel',z['Advance'])]
    tail=[r for r in after['instructions']if r['pc']==z['RefillCall']];assert tail[0]['op']=='JMP'
    after['images']['EXT']=after['images']['EXT'].ljust(466,b'\0')
    at,_,old=Parent.program()['record'];new=(after['images']['EXT']+after['images']['AUX'].ljust(25,b'\0')[::-1]).ljust(512,b'\0')
    return dict(before=before,after=after,source=text,sizes=sizes,record=(at,old,new))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();start=time.monotonic()
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    p=program();at,old,new=p['record'];assert raw[at:at+512]==old
    image=raw[:at]+new+raw[at+512:];seal=json.loads((Pin.ROOT/'docs/qa/music-literal-inline-qualification-1221.json').read_bytes())['source_seal']['sources']
    for source,digest in seal.items():assert H((Pin.ROOT/source).read_bytes())==digest
    run=F.runner();rows=[];P=S.Token.Reader.L.Profile
    with P.T.context():
        for target in range(16):
            for warm in(False,True):
                left,before=run(raw,p['before'],target,warm,True);right,after=run(image,p['after'],target,warm,True)
                assert left==right,('Literalbatch publicstate',target,warm,[k for k in left if left[k]!=right[k]])
                rows.append(dict(target=target,warm=warm,parent=before,child=after,saved_cycles=before['cycles']-after['cycles']))
                print('LITERAL_BATCH_POSITIVE',target,warm,rows[-1]['saved_cycles'],flush=True)
    for source,digest in seal.items():assert H((Pin.ROOT/source).read_bytes())==digest
    q=dict(passed=True,positive_only=True,source_qualified=False,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),sizes=p['sizes'],rows=rows,
        every_cold_target_positive=all(r['saved_cycles']>0 for r in rows if not r['warm']and r['target']),
        layout='Literal25→36(+11), Copy16→8(-8), Fetch27→23(-4): EXT466→465,pad1 within466. HOOK660/AUX25/publicentries literal.',
        private_proof='CMP token<low proves fastC0; EORFF/ADC low subtracts token+1 once. Fast literal instruction census contains onlyLDA2007/STA00Y/INY/DEX/BPLfast/BMIAdvance, no counterreader or callback. Advance TYA/CLC/ADC00 overwritesC/V before any later conditional/data use. Fast C/V and intermediateDA26 intentionally private, not projected publicABI.',
        exact='All32publicAXYP/SP/liveSMC+stack/ZP/all8RAM/logicalSMC/maps/PPU/CHR/IO/readcount equal. Tailcallbackframe/public SP verified by wholeconstructors; no primitive/IRQ/failure qualification claimed.',
        unchanged_sealed_sources=seal,source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()),
        seconds=round(time.monotonic()-start,3))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_literal_batch_positive_1221']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/music-literal-batch-positive-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('LITERAL_BATCH_COMPLETE',q['every_cold_target_positive'],q['candidate_SHA256'],q['seconds'],flush=True)


if __name__=='__main__':main()
