"""Private combined candidate for Getsu Fuma and Jay. No installed ROM writes."""
import json
from pathlib import Path
from unittest.mock import patch
import music_shared_host_1214 as Host
import silius_dispatch_1214 as Jay
import special_music_repack_1214 as Art
from pack_ready_music_1214 import S,G,I,A
from pack_music_suffixes_1214 import place

OUT=S.ROOT/'build/music-dual-1214'
NAMES=('GETSU FUMA','JAY MCCRAY')


def mount(image,z):
    src=f"""
.segment "GATE"
 cpx #9
 bcs New
 jmp {z['ArthurEntry']}
New:
 lda $0771
 cmp #1
 bne Old
 cpx #10
 beq Getsu
 lda $730b
 and #96
 cmp #32
 bne Old
 ldy #{I.EXTRA[1]}
 bne Check
Getsu:
 ldy #{I.EXTRA[0]}
Check:
 lda #4
 sta $5116
 cpy $dff0
 bne Old
 lda #6
 sta $5116
 jmp $db00
Old:
 lda #$a6
 jmp $9a06
"""
    code=S.M.assemble(src,{'GATE':(0xa140,58)})['images']['GATE']
    data=bytearray(image)
    for bank,pc,old,new in [(50,0xc13b,b'\x08',b'\x0a'),(50,0xc150,b'\xf0\xdd',bytes((16,42))),
                            (14,0xa140,b'\x4c'+z['ArthurEntry'].to_bytes(2,'little'),code)]:
        pos=S.M.off(bank,pc)
        assert image[pos:pos+len(old)]==old
        data[pos:pos+len(new)]=new
    return bytes(data)


def build(raw):
    OUT.mkdir(exist_ok=True)
    assert S.H(raw)==Jay.receipt('silius-package')['parent']
    with patch.object(G,'OUT',OUT):
        base=G.prior(raw)
    image,meta=Art.build(raw)
    small=Jay.receipt('music-small-probe')['accepted']
    pages=list(map(tuple,Jay.receipt('silius-package')['pages']))
    pages.extend(tuple(x) for x in small if tuple(x) not in pages)
    assert (786,960) in pages
    pages.remove((786,960))
    layout={NAMES[0]:[(p,0) for p in meta['freed_pages']]+[(786,960)],NAMES[1]:pages}
    banks=Jay.package(Path('C:/NES/Journey to Silius (USA).nes').read_bytes(),Jay.receipt('silius-state'))
    scores=Jay.embed({NAMES[1]:banks})
    scores[NAMES[0]]=Host.component(NAMES[0])[0]
    dirs={}
    report={}
    for name,parts in layout.items():
        payload=b''.join(S.encode(b) for b in scores[name])
        image=place(image,parts,payload)
        dirs[name]=(2,parts)
        report[name]=dict(size=len(payload),free=sum(1024-s for p,s in parts)-len(payload))
    obj=A.routes(dirs)
    with patch.object(I,'PIN',S.H(image)):
        image,z=G.R.L.build(bytes(image),obj)
    rows,extra=A.P.proposed(base)
    active=rows+[r for r in extra if A.P.label(r) in scores]
    image=bytes(A.P.M.apply(image,A.P.M.make(image,active)['records']))
    assert list(A.P.M.read_rows(image))==active
    image=mount(image,z)
    m=I.machine(image,obj)
    for i in (0,1,0):
        result=I.run(m,8+i)
        name=NAMES[i]
        assert result['banks'][5:7]==list(map(S.H,scores[name]))
        report[name]['cycles']=result['cycles']
    return image,dict(parent=S.H(raw),image=S.H(image),layout=layout,tracks=report,
                      scope='Cold loads only. Pending live audio and repacked sprite tests.')


if __name__=='__main__':
    image,report=build(S.ROM.read_bytes())
    print(report,flush=True)
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
