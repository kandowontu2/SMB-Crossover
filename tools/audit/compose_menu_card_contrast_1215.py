"""Two palette bytes distinguish all101 opaque feet from the menu card.

Compose after the frozen blue-floor child; undo this child first. Character
palettes, art, OAM positions, menu code and every other data byte stay literal.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_menu_preview_floor_1214 as Floor
import qualify_menu_preview_alignment_1214 as Q

H=lambda b:sha256(b).hexdigest()
AT=Floor.PALETTE_AT
OFFSETS=(AT+6,AT+13)
BEFORE=bytes.fromhex('0f0010300f3021300f2828280f211121')
AFTER=bytes.fromhex('0f0010300f3031300f2828280f311121')
SHADE=0x31


def transform(raw,reverse=False):
    raw=bytes(raw);out=bytearray(raw)
    assert raw[Floor.RUN_AT]==0x26,'Frozen blue floor must precede this child'
    before,after=(AFTER,BEFORE)if reverse else(BEFORE,AFTER)
    actual=raw[AT:AT+16]
    if actual==after:return raw
    assert actual==before,('Exact current SelectPalette',H(actual),H(before))
    for at in OFFSETS:out[at]=after[at-AT]
    assert {i for i,(a,b)in enumerate(zip(raw,out))if a!=b}==set(OFFSETS)
    return bytes(out)


def compose(raw):return transform(raw)


def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def background_indices(raw,nt):
    bg=raw[Floor.S.CHR+4096:Floor.S.CHR+8192]
    for y in range(240):
        for x in range(256):
            tile=nt[y//8*32+x//8];a=nt[960+y//32*8+x//32]
            pal=a>>((y//16%2)*4+(x//16%2)*2)&3
            at=tile*16+(y&7);bit=7-(x&7)
            code=(bg[at]>>bit&1)|((bg[at+8]>>bit&1)<<1)
            yield x,y,pal*4+code if code else 0


def ownership(raw):
    # The original, bound RLE stream is restored only in an in-memory view.
    nt=bytearray(Floor.S.nametable(Floor.old_view(raw)))
    nt[780:788]=bytes([0x26])*8
    uses={6:[],13:[]}
    for x,y,index in background_indices(raw,nt):
        if index in uses:uses[index].append((x,y))
    assert uses[13]==[(x,y)for y in range(160,192)for x in range(96,160)]
    assert uses[6]==[(x,y)for y in range(192,200)for x in range(96,160)]
    return {str(k):dict(pixels=len(v),bounds=[min(x for x,y in v),min(y for x,y in v),max(x for x,y in v),max(y for x,y in v)])for k,v in uses.items()}


def sprite_pixels(m,image):
    p=Q.I.pixel_summary(m);pixels={}
    for part in reversed(p['parts']):
        attr=part['attributes'];x=part['X'];y=part['OAM_Y']
        at=1048592+part['physical_CHR']*1024+part['CHR_tile_offset']
        data=image[at:at+32]
        for dy in range(16):
            sy=15-dy if attr&128 else dy;top=0 if sy<8 else 16;row=sy&7
            for dx in range(8):
                bit=dx if attr&64 else 7-dx
                code=(data[top+row]>>bit&1)|((data[top+row+8]>>bit&1)<<1)
                if code and x+dx<256 and y+1+dy<240:
                    pixels[x+dx,y+1+dy]=p['sprite_palette'][(attr&3)*4+code]
    return p,pixels


def visible_bottom(pixels,shade):
    black={13,14,15,29,30,31,45,46,47,61,62,63}
    points=[(x,y)for(x,y),c in pixels.items()if(c!=shade if 96<=x<160 and 160<=y<200 else c not in black)]
    return max(y for x,y in points)


def qualify(output):
    C,I,F,T,N=Q.C,Q.I,Q.F,Q.T,Q.N
    aligned=C.compose(C.Budget.compose(I.ROM.read_bytes()))
    raw=Floor.compose(aligned);image=compose(raw)
    assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    assert raw[1048592:]==image[1048592:]
    path=output/'receipt.json';outer=json.loads(path.read_bytes())
    prior=outer['Menu_card_contrast_1215'];assert prior['passed']and len(prior['rows'])==101
    assert prior['aligned_source_SHA256']==H(aligned)and prior['preferred_passes_all101']
    result=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),changes=[dict(file_offset=at,before=0x21,after=SHADE)for at in OFFSETS],
        background_ownership=ownership(raw),rows={})
    outer['Menu_card_contrast_child_1215']=result
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    groups={}
    for name,row in Q.inventory()['rows'].items():groups.setdefault(row['slot'],[]).append((row['select_cycle'],name))
    Bus,CPU=Q.models(raw,image)
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for slot,names in sorted(groups.items()):
            a,b=[Q.full_menu(data,slot)for data in(raw,image)]
            F.P.normal_nmi(a);F.P.normal_nmi(b)
            for cycle,name in sorted(names):
                calls=[]
                for m in(a,b):
                    calls.append(T.Q.P.O.UI.key(m,32)if cycle else N.invoke(m,'QueueSelection'))
                    assert T.Q.P.O.UI.menu_name(m)[0]==name
                    F.P.normal_nmi(m)
                assert[calls[0][k]for k in('A','X','Y','P')]==[calls[1][k]for k in('A','X','Y','P')],name
                old,op=sprite_pixels(a,raw);new,np=sprite_pixels(b,image)
                assert old==new and op==np and old['pixel_bounds']['bottom_inclusive']==199,name
                assert visible_bottom(np,SHADE)==199,name
                assert tuple(map(bytes,a.ram))==tuple(map(bytes,b.ram)),('All8 WRAM',name)
                assert(a.rawtags,a.low_bank,a.upper,a.chr_latches)==(b.rawtags,b.low_bank,b.upper,b.chr_latches),name
                assert Q.audio(a)==Q.audio(b),('Ordered APU',name)
                differences={i for i,(x,y)in enumerate(zip(a.vram,b.vram))if x!=y}
                assert differences=={0x3f06,0x3f0d},('Only two PPU colors',name,differences)
                for x,y,index in background_indices(image,b.vram[0x2000:0x2400]):
                    if index in(6,13):assert 96<=x<160 and 160<=y<200,('Dynamic background ownership',name,x,y,index)
                before=T.peek(a,0,0x2000);after=T.peek(b,0,0x2000)
                changes={i for i,(x,y)in enumerate(zip(before,after))if x!=y}
                allowed=set(range(0x100,0x1e1))|set(range(0x4af,0x526))
                assert changes<=allowed,('Persistent native state',name,sorted(changes-allowed))
                result['rows'][name]=dict(passed=True,slot=slot,cycle=cycle,opaque_bottom=199,visible_bottom=199,
                    authored_pixels_SHA256=old['normalized_indexed_pixels_SHA256'],old_visible_bottom=visible_bottom(op,0x21),
                    only_PPU_palette_entries_06_0D_changed=True,public_AXYP_all_actor_music_maps_APU_exact=True)
            save();print('MENU_CARD_CHILD_SLOT',slot,len(result['rows']),flush=True)
    assert len(result['rows'])==101
    result.update(passed=True,source_qualified=True,ordering='Floor FIRST, Contrast SECOND; inverse Contrast FIRST. No code, RAM, CHR, art, character palette or OAM change.',
        scope='Normal initialized all101 character-select producers. Exactly2560 static card/floor pixels may change background RGB before sprite occlusion; all dynamic other background pixels and every indexed character pixel remain exact. Native examples separate.')
    save();print('MENU_CARD_CHILD_QUALIFIED',H(image),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);args=p.parse_args();qualify(args.output)
