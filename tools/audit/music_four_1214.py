"""Four-driver MMC5 music staging using the two authenticated graphics repacks."""
from pathlib import Path
import json
from unittest.mock import patch
import music_dual_1214 as D
from music_dual_1214 import S, G, A, I, Host, Jay, Art
import mega_music_repack_1214 as Mega
import silius_events_1214 as Events
import music_chain_1214 as Chain

OUT=S.ROOT/'build/music-four-1214'
NAMES=('GETSU FUMA','SHINOBI','JAY MCCRAY','STEVE HERMANN')


def mount(image,z):
    src=f"""
.segment "GATE"
 cpx #9
 bcs New
 jmp {z['ArthurEntry']}
New:
 bne Solo
 jsr $c4d5
 beq Old
 adc #$62
 bne Match
Solo:
 txa
 adc #$56
Match:
 ldx $0771
 dex
 bne Old
 ldx #4
 stx $5116
 cmp $dff0
 bne Old
 and #1
 adc #4
 sta $5116
 jmp $db00
Old:
 lda #$a6
 jmp $9a06
.segment "MIKE"
 beq $c4e3
 lda $730b
 and #96
 beq End
 lsr
 lsr
 lsr
 lsr
 lsr
End:
 rts
"""
    images=S.M.assemble(src,{'GATE':(0xa140,58),'MIKE':(0xc4d3,16)})['images']
    data=bytearray(image)
    for bank,pc,old,new in [(50,0xc13b,b'\x08',b'\x0b'),
            (50,0xc150,b'\xf0\xdd\x4c',bytes((16,42,36))),
            (50,0xc4d3,b'\xea'*16,images['MIKE']),
            (14,0xa140,b'\x4c'+z['ArthurEntry'].to_bytes(2,'little'),images['GATE'])]:
        pos=S.M.off(bank,pc)
        assert image[pos:pos+len(old)]==old
        data[pos:pos+len(new)]=new
    return bytes(data)


def build(raw):
    OUT.mkdir(exist_ok=True)
    assert S.H(raw)==Jay.receipt('silius-package')['parent']
    with patch.object(G,'OUT',OUT):
        base=G.prior(raw)
    art,special=Art.build(raw)
    art,mega=Mega.build(art,parent_sha=special['candidate'])
    image=bytearray(art)
    pages=list(map(tuple,Jay.receipt('silius-package')['pages']))
    pages.extend(tuple(x) for x in Jay.receipt('music-small-probe')['accepted'] if tuple(x) not in pages)
    pages.extend((p,0) for p in Art.FREED+Mega.FREED)
    assert len({p for p,_ in pages})==len(pages)
    spans=[(p,s,1024) for p,s in sorted(pages,key=lambda pair:pair[1])]
    scores={name:Host.component(name)[0] for name in Host.TRACKS}
    ev=Jay.receipt('silius-events')
    scores[NAMES[2]]=Events.component(Path('C:/NES/Journey to Silius (USA).nes').read_bytes(),ev)
    assert list(map(S.H,scores[NAMES[2]]))==ev['hashes']
    dirs={}
    report={}
    for name in NAMES:
        dirs[name],parts=Chain.store(image,spans,scores[name])
        del spans[:len(parts)]
        p,start,length=parts[-1]
        rest=(start+length+4+31)//32*32
        if rest<1024:spans.insert(0,(p,rest,1024))
        report[name]=dict(parts=parts)
    obj=A.routes(dirs,transform=Chain.linked)
    with patch.object(I,'PIN',S.H(image)):
        image,z=G.R.L.build(bytes(image),obj)
    rows,extra=A.P.proposed(base)
    active=rows+[r for r in extra if A.P.label(r) in scores]
    assert tuple(map(A.P.label,active[-4:]))==NAMES
    image=bytes(A.P.M.apply(image,A.P.M.make(image,active)['records']))
    assert list(A.P.M.read_rows(image))==active
    image=mount(image,z)
    m=I.machine(image,obj)
    for i in (0,1,2,3,0):
        result=I.run(m,8+i)
        banks=scores[NAMES[i]]
        assert result['banks'][5:5+len(banks)]==list(map(S.H,banks))
        report[NAMES[i]]['cycles']=result['cycles']
    return image,dict(parent=S.H(raw),image=S.H(image),tracks=report,remaining=spans,
        scope='Combined cold load test. Native playback and repacked graphics pending.')


if __name__=='__main__':
    image,report=build(S.ROM.read_bytes())
    print(report['image'],report['remaining'])
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
