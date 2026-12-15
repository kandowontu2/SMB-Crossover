"""Lossless typed Huffman text in the existing Music Test metadata lease.

Its finite tree and relocated9B restore tail remain in the original UI pool;
the unchanged native Line finish completes both renderers.
No musical row, cue, variant, driver, RAM or CHR resource changes.
"""
from collections import Counter
from hashlib import sha256
from unittest.mock import patch
import heapq
import component_bgm_ui_text_1214 as Five

Prior=Five.Prior
H=lambda b:sha256(b).hexdigest()
off=Prior.off
TREE=Prior.STOP-54
FINISH=TREE-9
FINISH_BYTES=bytes.fromhex('6885086885064c63a4')
assert len(FINISH_BYTES)==9


def tree_for(rows,music):
    texts=list(dict.fromkeys(text.rstrip(b'\x24')for text in([r['name']for r in rows]+[c[2]for r in rows for key in('common','native')for c in r[key]]+list(music[1]))))
    weights=Counter(b''.join(texts));assert set(weights)==set(Five.GLYPHS)
    heap=[(weight,glyph,glyph)for glyph,weight in sorted(weights.items())];heapq.heapify(heap);serial=256
    while len(heap)>1:
        a,b=heapq.heappop(heap),heapq.heappop(heap)
        heapq.heappush(heap,(a[0]+b[0],serial,(a[2],b[2])));serial+=1
    table=bytearray();codes={}
    def visit(node,bits=0,length=0):
        if isinstance(node,int):codes[node]=(bits,length);return 128|node
        at=len(table);table.extend((0,0))
        table[at]=visit(node[0],bits,length+1)
        table[at+1]=visit(node[1],bits|(1<<length),length+1)
        return at
    assert visit(heap[0][2])==0 and len(table)==54
    return bytes(table),codes


def encode(text,codes):
    text=bytes(text).rstrip(b'\x24');assert 0<len(text)<=24
    bits=length=0
    for glyph in text:
        value,n=codes[glyph];bits|=value<<length;length+=n
    return bytes(((len(text)<<3)|(bits&7),))+(bits>>3).to_bytes((max(0,length-3)+7)//8,'little')


def is_huffman(raw):return Prior.Old.chunk(raw,0xa49a,3)==b'\x4c'+FINISH.to_bytes(2,'little')


def label(raw,pc,width):
    if not is_huffman(raw):return Five.label(raw,pc,width)
    first=Prior.Old.chunk(raw,pc,1)[0];n=first>>3;assert 0<n<=width
    table=Prior.Old.chunk(raw,TREE,54);byte=first&7;available=3;pc+=1;result=[]
    for _ in range(n):
        node=0
        for _depth in range(28):
            if not available:byte=Prior.Old.chunk(raw,pc,1)[0];pc+=1;available=8
            child=table[node+(byte&1)];byte>>=1;available-=1
            if child&128:
                result.append(child&127);break
            assert child<54 and child%2==0
            node=child
        else:raise AssertionError('Bounded Huffman tree depth')
    return bytes(result).ljust(width,b'\x24')


def semantic(raw):
    if is_huffman(raw):
        with patch.object(Prior,'label',label):return tuple(Prior.read_rows(raw)),Prior.music(raw)
    return Five.semantic(raw)


def read_rows(raw):return list(semantic(raw)[0])
def music(raw):return semantic(raw)[1]


GLYPH=f'''PackedGlyph:
 txa
 pha
 ldx #0
PackedBit:
 lda R3
 bne PackedHaveByte
 ldy #0
 lda (R0),y
 sta R4
 inc R0
 bne PackedReadReady
 inc R1
PackedReadReady:
 lda #8
 sta R3
PackedHaveByte:
 lsr R4
 dec R3
 bcc PackedLeft
 inx
PackedLeft:
 lda ${TREE:04x},x
 bmi PackedLeaf
 tax
 jmp PackedBit
PackedLeaf:
 and #$7f
 tay
 pla
 tax
 tya
 clc
 rts
'''


def text_source():
    source=Prior.TEXT
    start=source.index('PackedFinish:');stop=source.index('.segment "MUSIC_LOOKUP"')if '.segment "MUSIC_LOOKUP"'in source else len(source)
    assert source.count('PackedGlyph:')==1 and start<source.index('PackedGlyph:')
    return source[:start]+f'PackedFinish:\n jmp ${FINISH:04x}\n'+GLYPH+source[stop:]


def classic(raw):
    raw=bytes(raw)
    if not is_huffman(raw):return Five.classic(raw)
    rows,music_data=semantic(raw)
    with patch.object(Prior,'music',lambda _:music_data):built=Prior.make(raw,rows)
    old=Prior.apply(raw,built['records']);assert Five.bank_hash(old)==Five.PARENT_BANK
    expected,_=tree_for(*Five.semantic(old))
    assert Prior.Old.chunk(raw,TREE,54)==expected
    return old


def build(raw):
    raw=classic(raw);rows,music_data=Five.semantic(raw);table,codes=tree_for(rows,music_data)
    with patch.object(Prior,'encode',lambda text:encode(text,codes)),patch.object(Prior,'TEXT',text_source()):built=Prior.make(raw,rows)
    assert built['metadata']['data_end']<=FINISH
    data=next(r for r in built['records']if r['PC']==Prior.START)
    assert Prior.Old.chunk(raw,0xa463,12)==bytes.fromhex('e8e8e88eae04a9009daf0460'),'Unchanged native Line finish ABI'
    blob=bytearray(data['after']);blob[FINISH-Prior.START:FINISH-Prior.START+9]=FINISH_BYTES;blob[TREE-Prior.START:TREE-Prior.START+54]=table;data['after']=bytes(blob)
    image=Prior.apply(raw,built['records'])
    assert semantic(image)==(rows,music_data)and classic(image)==raw
    return dict(records=built['records'],metadata=dict(built['metadata'],tree_PC=TREE,tree_bytes=54,
        relocated_finish_PC=FINISH,relocated_finish_bytes=9,funded_free_start=built['metadata']['data_end'],
        funded_free_end_exclusive=FINISH,funded_free_bytes=FINISH-built['metadata']['data_end'],
        maximum_code_bits=max(n for value,n in codes.values()),glyphs=len(codes),
        all_semantic_models_exact=True,old_playback_rows=len(rows),new_RAM=0,new_CHR=0,new_PRG_banks=0))


def compose(raw):
    raw=bytes(raw)
    if is_huffman(raw):classic(raw);return raw
    return Prior.apply(raw,build(raw)['records'])


def inverse(raw):return classic(raw)
