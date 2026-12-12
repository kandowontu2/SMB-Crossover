"""Leave a playing entrance theme alone when the room requests it again."""
from functools import lru_cache
import compose_wwf_music_1212 as First

H,ROM,ROOT,Packet=First.H,First.ROM,First.ROOT,First.Packet
NAMES,THEMES,ROLES,TRACKS=First.NAMES,First.THEMES,First.ROLES,First.TRACKS
PARENT,DATA=First.PARENT,First.DATA
OLD='9b637a0dc68093a0a5e36c3f31ff2e0ff55ed893016cac9dc3a0254699e3769a'
TABLE=0xa7ac

# CMP survives STA/RTS. The entry sees Z for an unchanged song and can
# check for an actual ending before allowing the native player to restart.
SOURCE=First.SOURCE.replace('bne WfRestart','bne WfCompare').replace(''' sta WfAudioScratch
WfRestart:
 sta WfAudioScratch+1''','''WfCompare:
 cmp WfAudioScratch
 sta WfAudioScratch''').replace(''' bne WfStart''',''' jsr WfPick
 bne WfStart''').replace('''WfStart:
 jsr WfPick''',''' lda WfAudioScratch
WfStart:
 sta WfAudioScratch+1''')


@lru_cache(None)
def program():
    p=First.program()
    symbols={k:p['symbols'][k] for k in First.SYMS}
    symbols['OriginalThemes']=TABLE
    defs='\n'.join('%s=$%04x'%(k,v)for k,v in symbols.items())
    s=dict(First.SLOTS,ENTRY=(0xbfb1,71))
    asm=First.Extent.Imported.Asm.assemble(defs+'\n'+SOURCE,s)
    rows=[]
    for key,(pc,length)in s.items():
        blob=bytes(asm['images'][key])
        assert len(blob)==length,(key,len(blob),length)
        rows.append((pc,Packet.before(pc,length),blob))
    assert TABLE==0xa6fa+0xe900-0xe84e
    assert Packet.before(0xbff2,6)==bytes(THEMES)
    rows.append((TABLE,Packet.before(TABLE,6),bytes(THEMES)))
    return dict(asm,source=SOURCE,rows=tuple(rows))


@lru_cache(None)
def compose(raw):
    assert H(raw)==PARENT and H(First.compose(raw))==OLD
    edits=program()['rows']
    image=Packet.compose(raw,edits)
    assert Packet.plan(raw,edits)==Packet.plan(image,edits)
    assert len(image)==len(raw)==2097168 and image[:16]==raw[:16]
    assert image[DATA+0x1ff8:DATA+0x2000]==raw[DATA+0x1ff8:DATA+0x2000]
    return image


def inverse(image):
    raw=Packet.inverse(image,program()['rows'])
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    image=ROM.read_bytes()
    return image if H(image)==PARENT else inverse(image)


if __name__=='__main__':
    raw=parent()
    image=compose(raw)
    assert inverse(image)==raw
    print(H(image),[(hex(pc),len(new))for pc,old,new in program()['rows']])
