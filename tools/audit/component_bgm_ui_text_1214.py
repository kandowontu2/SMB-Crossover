"""Lossless five-bit Music Test text in its existing packed UI lease.

The current149 labels need28 glyphs. Three extra decoder bytes exactly fit
the old64-byte reader lease; its dictionary remains inside the original UI
data pool. Stable playback row IDs, cues, variants and all music stay intact.
No output files are written by this component.
"""
from hashlib import sha256
from unittest.mock import patch
import component_music_menu_packed_1213 as Prior

H=lambda b:sha256(b).hexdigest()
BANK=99
PARENT_BANK='5c679d039ce833a3379668af8994807697e8196d09b55a483be244397eda3dd3'
GLYPHS=bytes((3,*range(10,37)))
DICTIONARY=Prior.STOP-len(GLYPHS)
off=Prior.off
bank_hash=lambda raw:H(raw[off(BANK,0xa000):off(BANK,0xa000)+8192])


def encode(text):
    text=bytes(text).rstrip(b'\x24');assert 0<len(text)<=24
    values=tuple(GLYPHS.index(value)for value in text)
    bits=sum(value<<(5*i)for i,value in enumerate(values))
    return bytes(((len(text)<<3)|(bits&7),))+(bits>>3).to_bytes((5*len(text)-3+7)//8,'little')


def label(raw,pc,width):
    if not is_five(raw):return Prior.label(raw,pc,width)
    first=Prior.Old.chunk(raw,pc,1)[0];n=first>>3;assert 0<n<=width
    bits=(first&7)|(int.from_bytes(Prior.Old.chunk(raw,pc+1,(5*n-3+7)//8),'little')<<3)
    dictionary=Prior.Old.chunk(raw,DICTIONARY,len(GLYPHS));assert dictionary==GLYPHS
    data=bytes(dictionary[(bits>>(5*i))&31]for i in range(n))
    return data.ljust(width,b'\x24')


def text_source():
    source=Prior.TEXT
    assert source.count('ldx #6')==1
    source=source.replace('ldx #6','ldx #5')
    before=' lsr a\n lsr a\n tay\n pla\n tax\n tya\n rts'
    after=f' lsr a\n lsr a\n lsr a\n tay\n pla\n tax\n lda ${DICTIONARY:04x},y\n rts'
    assert source.count(before)==1
    return source.replace(before,after)


def is_five(raw):
    return Prior.Old.chunk(raw,DICTIONARY,len(GLYPHS))==GLYPHS


def semantic(raw):
    if is_five(raw):
        with patch.object(Prior,'label',label):return tuple(Prior.read_rows(raw)),Prior.music(raw)
    return tuple(Prior.read_rows(raw)),Prior.music(raw)


def read_rows(raw):
    """Version-aware metadata API; stable original playback IDs are retained."""
    return list(semantic(raw)[0])


def music(raw):return semantic(raw)[1]


def classic(raw):
    """Recreate the exact old producer from either current wire format."""
    raw=bytes(raw)
    if not is_five(raw):
        assert bank_hash(raw)==PARENT_BANK
        return raw
    rows,music=semantic(raw)
    with patch.object(Prior,'music',lambda _:music):built=Prior.make(raw,rows)
    old=Prior.apply(raw,built['records'])
    assert bank_hash(old)==PARENT_BANK
    return old


def build(raw):
    raw=classic(raw);rows,music=semantic(raw)
    original=Prior.make(raw,rows)
    assert all(r['before']==r['after']for r in original['records']), 'Current private UI producer must reproduce every owned byte'
    with patch.object(Prior,'encode',encode),patch.object(Prior,'TEXT',text_source()):
        built=Prior.make(raw,rows)
    assert built['metadata']['data_end']<=DICTIONARY
    data=next(r for r in built['records']if r['PC']==Prior.START)
    replacement=bytearray(data['after']);start=DICTIONARY-Prior.START
    replacement[start:start+len(GLYPHS)]=GLYPHS;data['after']=bytes(replacement)
    image=Prior.apply(raw,built['records'])
    assert semantic(image)==(rows,music),'All rows/cues/labels/variants must decode identically'
    assert classic(image)==raw,'Exact original representation reconstruction'
    return dict(records=built['records'],metadata=dict(built['metadata'],
        parent_data_bytes=original['metadata']['data_bytes'],dictionary_start=DICTIONARY,dictionary_bytes=len(GLYPHS),
        funded_free_start=built['metadata']['data_end'],funded_free_end_exclusive=DICTIONARY,
        funded_free_bytes=DICTIONARY-built['metadata']['data_end'],stable_old_playback_rows=len(rows),
        exact_all_semantic_rows_cues_labels_variants=True,new_PRG_banks=0,new_CHR=0,new_RAM=0))


def compose(raw):
    raw=bytes(raw)
    if is_five(raw):classic(raw);return raw
    return Prior.apply(raw,build(raw)['records'])


def inverse(raw):return classic(raw)
