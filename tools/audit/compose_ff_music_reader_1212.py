"""Held in-memory FF reader experiment; no file output or gameplay changes.

The dedicated outer FF bridge owns and restores DE..EB. A new Play epilogue
restores E3/E4 from the unchanged imported JZpImage before its next publication.
Exported reader starts, writers, tables, dispatch and all other banks stay fixed.
This constructor is not a native-delivery qualification.
"""
from functools import lru_cache
import compose_ff_class_music_1211 as C

PARENT='a5679b5b48adc0c550122fae9a4bc7c10521b04b5c3ddbbaab87b068b85e2fa3'
ROOT,H,off=C.ROOT,C.H,C.off


@lru_cache(None)
def program():
    p=C.program();s=p['core']['symbols'];source=p['sources']['core']
    rows=[]
    for ptr,end in ((0x10,'FfRead18'),(0x18,'FfWrite4000')):
        name=f'FfRead{ptr:02X}'
        start=s[name];stop=s[end]
        original=name+':'+source.split(name+':',1)[1].split(end+':',1)[0]
        head=' lda $e3\n pha\n lda $e4\n pha\n'
        tail=' pla\n sta $e4\n pla\n sta $e3\n'
        assert original.count(head)==original.count(tail)==1
        body=original.replace(head,'',1).replace(tail,'',1)
        text='.setcpu "6502"\nFfTables=$%04x\n.segment "READER"\n'%s['FfTables']+body
        a=C.Core.assemble(text,{'READER':(start,stop-start)})
        blob=a['images']['READER'];assert len(blob)==stop-start-12
        blob+=bytes((0xea,))*(stop-start-len(blob))
        before=p['core']['images']['FF_CORE'][start-0xc000:stop-0xc000]
        assert len(before)==len(blob)
        rows.append(dict(name=name,PC=start,stop=stop,before=before,after=blob,
                         source=text,assembled=a))
    # The first experiment correctly restored native ZP but changed the bridge's
    # persistent imported ZP image. Restore those two imports before publication.
    pc=p['selector_pc']+len(p['selector']['images']['FF_CLASS'])
    fields=p['symbols'];assert fields['JZpImage']==0x7322
    text='''.setcpu "6502"
.segment "FAST_PLAY"
FfFastPlay:
 jsr $%04x
 php
 pha
 lda $7327
 sta $e3
 lda $7328
 sta $e4
 pla
 plp
 rts
'''%s['FfPB099']
    a=C.Core.assemble(text,{'FAST_PLAY':(pc,0xc800-pc)})
    blob=a['images']['FAST_PLAY'];at=off(C.CORE_BANK,pc)
    pool=C.Parent.authority()['packing']['remaining_free_fragments']
    assert any(r['span'][0]<=at<at+len(blob)<=r['span'][1] for r in pool)
    before=C.Joint.source_music(at,len(blob))
    rows.append(dict(name='FfFastPlay',PC=pc,stop=pc+len(blob),before=before,after=blob,source=text,assembled=a))
    start=s['FfPB000'];before=bytes((0x4c,))+s['FfPB099'].to_bytes(2,'little')
    assert p['core']['images']['FF_CORE'][start-0xc000:start-0xc000+3]==before
    rows.append(dict(name='FfPlayTrampoline',PC=start,stop=start+3,before=before,
                     after=bytes((0x4c,))+pc.to_bytes(2,'little'),source='JMP FfFastPlay',assembled={}))
    return tuple(rows)


def compose(raw):
    assert H(raw)==PARENT
    image=bytearray(raw)
    for r in program():
        at=off(C.CORE_BANK,r['PC'])
        assert raw[at:at+len(r['before'])]==r['before']
        image[at:at+len(r['after'])]=r['after']
    return bytes(image)


def inverse(image):
    raw=bytearray(image)
    for r in program():
        at=off(C.CORE_BANK,r['PC'])
        assert raw[at:at+len(r['after'])]==r['after']
        raw[at:at+len(r['before'])]=r['before']
    raw=bytes(raw)
    assert H(raw)==PARENT and compose(raw)==image
    return raw
