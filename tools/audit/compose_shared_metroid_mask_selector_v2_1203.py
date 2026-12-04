"""Second62B layout: retains the published default-handler RTS atC97:D4EE.

The rejected first constructor/finite evidence is retained unchanged. This
constructor emits no files and requires its own fresh qualification.
"""
from pathlib import Path
import compose_shared_metroid_mask_selector_1203 as Old

ROOT,PARENT,CURRENT_PARENT=Old.ROOT,Old.PARENT,Old.PARENT
BANK,START,END,STATE,CHANNEL=Old.BANK,Old.START,Old.END,Old.STATE,Old.CHANNEL
H,off,QUALIFIED=Old.H,Old.off,False
OLD=Old.OLD
CANDIDATE='b278486be532090feee6920b094e021a90a78b06692aff19e1d443d375f01cd8'
SOURCE=Old.SOURCE.replace('Exit:\n pla\n rts\nFound:',
    'Zero:\n ldy #16\n sec\n nop\n nop\nExit:\n pla\nDefaultHandler:\n rts\nFound:').replace('Zero:\n ldy #16\n sec\n bne Exit\n','')
assert SOURCE!=Old.SOURCE and SOURCE.count('Zero:')==1


def program():
    q=Old.Parent.Layout.K.Base.Frozen.assemble(SOURCE,{'MASK':(START,END-START)})
    code=q['images']['MASK'];assert len(code)==62 and code[0xd4ee-START]==0x60
    return dict(source=SOURCE,code=code,labels=q.get('labels',{}))


def compose(raw):
    raw=bytes(raw);assert H(raw)==PARENT
    at=off(BANK,START);assert raw[at:at+62]==OLD
    result=bytearray(raw);result[at:at+62]=program()['code'];result=bytes(result)
    if CANDIDATE:assert H(result)==CANDIDATE
    assert result[:at]==raw[:at]and result[at+62:]==raw[at+62:]
    return result


def inverse(image,expected_parent=PARENT):
    image=bytes(image);at=off(BANK,START)
    if CANDIDATE:assert H(image)==CANDIDATE
    assert image[at:at+62]==program()['code']
    result=bytearray(image);result[at:at+62]=OLD;result=bytes(result)
    assert H(result)==expected_parent==PARENT and compose(result)==image
    return result


def static_extents():
    return [dict(bank=BANK,PC=START,bytes=62,old=OLD.hex(),new=program()['code'].hex())]


def describe(raw):
    image=compose(raw);assert inverse(image)==bytes(raw)
    return dict(parent_SHA256=PARENT,candidate_SHA256=H(image),extents=static_extents(),
        no_new_RAM=True,all_original_data_views_preserved=True,published_D4EE_RTS_preserved=True,
        source_runtime_qualified=False,source_SHA256=H(Path(__file__).read_bytes()))
