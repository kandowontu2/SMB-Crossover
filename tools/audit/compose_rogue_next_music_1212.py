"""Independent descriptor-copy speedup on exact combined 8929446a; memory only."""
from functools import lru_cache
import compose_rogue_reader_music_1212 as Parent
import compose_shared_metroid_mask_selector_v2_1203 as Frozen

ROOT,H,ROM=Parent.ROOT,Parent.H,Parent.ROM
PARENT='8929446a5d8513f31bab7fdef0cbdd52f3095f5796ed208bf1639de9a0298c92'
BANK,START,END=97,0xd4bd,0xd4fb
off=lambda pc:16+BANK*8192+(pc&8191)


@lru_cache(None)
def program():
    old_source=Frozen.SOURCE
    before=''' ldy #0
Copy:
 lda ($e4),y
 sta $00e0,y
 iny
 cpy #4
 bne Copy
 lda ($e4),y'''
    after=''' ldy #3
Copy:
 lda ($e4),y
 sta $00e0,y
 dey
 bpl Copy
 ldy #4
 lda ($e4),y'''
    source=Parent.Sky.Old.one(old_source,before,after)
    old=Parent.Sky.Old.assemble(old_source,{'MASK':(START,END-START)})
    new=Parent.Sky.Old.assemble(source,{'MASK':(START,END-START)})
    assert len(old['images']['MASK'])==len(new['images']['MASK'])==62
    assert old['symbols']['DefaultHandler']==new['symbols']['DefaultHandler']==0xd4ee
    assert old['images']['MASK'][0xd4ee-START]==new['images']['MASK'][0xd4ee-START]==0x60
    return dict(old=old['images']['MASK'],new=new['images']['MASK'],source=source,
                old_source=old_source,old_assembly=old,new_assembly=new)


def compose(raw):
    assert H(raw)==PARENT
    p=program();at=off(START);assert raw[at:at+62]==p['old']
    return raw[:at]+p['new']+raw[at+62:]


def inverse(image):
    p=program();at=off(START);assert image[at:at+62]==p['new']
    raw=image[:at]+p['old']+image[at+62:]
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    installed=ROM.read_bytes()
    if H(installed)==PARENT:raw=installed
    elif H(installed)==Parent.PARENT:raw=Parent.compose(installed)
    else:raw=inverse(installed)
    assert H(raw)==PARENT
    return raw
