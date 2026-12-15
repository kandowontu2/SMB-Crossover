"""Extend the selected-character blue card through the former white floor.

Two current menu data bytes; existing solid-code2 tile26 and a text-unused
BGpalette1 shade. Apply after the frozen silhouette layer; undo before it.
No CHR bytes, text positions, sprites, code or gameplay resources change.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_menu_right_silhouettes_1214 as S

H=lambda b:sha256(b).hexdigest()
ROM=S.ROM
PALETTE_AT=544283
RUN_AT=S.STREAM_AT+353
PALETTE_OLD=bytes.fromhex('0f0010300f3030300f2828280f211121')


def old_view(raw):
    out=bytearray(raw)
    assert out[PALETTE_AT+6]in(0x30,0x21)and out[RUN_AT]in(0xfe,0x26)
    out[PALETTE_AT+6]=0x30;out[RUN_AT]=0xfe
    assert bytes(out[PALETTE_AT:PALETTE_AT+16])==PALETTE_OLD
    return bytes(out)


def transform(raw,reverse=False):
    base=old_view(raw);nt=S.nametable(base)
    assert raw[S.CHR+4096+0x26*16:S.CHR+4096+0x27*16]==bytes(8)+bytes([255])*8
    assert list(nt[780:788])==[254]*8
    out=bytearray(raw)
    for at,before,after in((PALETTE_AT+6,0x30,0x21),(RUN_AT,0xfe,0x26)):
        if reverse:before,after=after,before
        if out[at]==after:continue
        assert out[at]==before
        out[at]=after
    return bytes(out)


def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def review(raw):
    base=old_view(raw);nt=S.nametable(base);image=compose(raw);bg=raw[S.CHR+4096:S.CHR+8192]
    assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    def values(tile):return {((bg[tile*16+y]>>(7-x))&1)|(((bg[tile*16+y+8]>>(7-x))&1)<<1)for y in range(8)for x in range(8)}
    # Every dynamic101-name letter/digit/space stays white. The existing
    # marker glyph63 usescode3 and the static cursorFD also usescode3.
    assert all(values(t)<={0,1}for t in range(37))
    assert 2 not in values(63)and 2 not in values(253)
    for p,t in enumerate(nt[:960]):
        y,x=divmod(p,32);a=nt[960+y//4*8+x//4]
        palette=a>>((y%4//2)*4+(x%4//2)*2)&3
        if palette==1 and not 780<=p<788:assert 2 not in values(t),('Other current palette1 code2 user',p,t)
    # The RLE source byte must publish exactly these eight floor cells.
    stream=base[S.STREAM_AT:S.STREAM_AT+S.STREAM_BYTES];at=0;origins=[]
    while stream[at]:
        n=stream[at];at+=1
        if n<128:origins.extend([at]*n);at+=1
        else:origins.extend(range(at,at+n-128));at+=n-128
    assert [i for i,v in enumerate(origins)if v==353]==list(range(780,788))
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),changes=[dict(file_offset=PALETTE_AT+6,before=0x30,after=0x21,role='SelectPalette BGpalette1 shade2'),
            dict(file_offset=RUN_AT,before=254,after=38,role='Only row24 cols12..19 floor RLE run')],
        existing_solid_code2_tile=38,new_CHR_bytes=0,new_pages=0,frame_bounds=dict(left=96,right_inclusive=159,top=160,bottom_inclusive=199),
        dynamic_font0_36_marker63_cursor253_color2_unused=True,all_other_current_palette1_cells_color2_unused=True,
        all_other_pattern_and_nametable_cells_and_sprite_palettes_exact=True,
        ordering='Apply frozen Facing/UI first, thenFloor/Layout. ReverseFloor beforeFacing; no full-stream commutation claim.',native_pending=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();q=review(ROM.read_bytes())
    path=a.output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Menu_preview_blue_floor_1214']=q
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n');print('MENU_PREVIEW_BLUE_FLOOR',q['candidate_SHA256'],flush=True)
