"""Bind selected 8x16 owner records to the installed cartridge, excluding known aliases."""
import json,re
from shared_decode_music_1214 import S,PIN
OUT=S.ROOT/'build/music-suffixes-1214'

def source(file):
    return (S.ROOT/'src'/file).read_text()
def values(text,name):
    s=re.search(r'^'+name+r':((?:\s*\.byte[^\n]+)+)',text,re.M)[1]
    return [x.strip() for line in s.splitlines() if '.byte' in line for x in line.split('.byte')[1].split(',')]
def number(x):
    return int(x.replace('$','0x'),0)&255
def record(text,name):
    block=re.search('^'+name+r':((?:\s*\.byte[^\n]+)+)',text,re.M)[1]
    block=re.sub(r'MetaspriteVramOffset\{\$(\w+)\}, \{SPRITE_BANK_(\d)\}',
        lambda m:str(int(m[1],16)|((int(m[2])&3)<<6)|(int(m[2])>>2)),block)
    return bytes(map(number,values('record:'+block,'record')))

def check(raw):
    assert S.H(raw)==PIN
    prg=raw[16:S.CHR]
    rows={}
    def verify(p,file,idx,labels,window,start):
        text=source(file)
        art=(S.ROOT/'chr/characters'/idx[0]).read_bytes()
        body=raw[S.CHR+1024*p:S.CHR+1024*(p+1)]
        assert body==art[idx[1]*1024:idx[1]*1024+1024] and not any(body[start:])
        tiles=set()
        for name in sorted(labels):
            b=record(text,name)
            assert len(b)==1+b[0] and not b[0]%4,name
            if b not in prg:
                print('excluded',p,name)
                rows[p]=dict(file=file,bytes=0,unmatched=name)
                return
            tiles.update(x&62 for x in b[1::4] if (x>>6)+4*(x&1)==window)
        limit=max(tiles)*16+32
        assert limit==start,(p,limit,start)
        rows[p]=dict(file=file,record_count=len(labels),window=window,exclusive_end=limit,
                     bytes=1024-limit,art=S.H(body))
    sophia=source('sophia_metasprites.inc')
    labels=set()
    for side in ('Left','Right'):
        for k,v in zip(values(sophia,'XgSOPHIABanks'),values(sophia,'XgSOPHIA'+side+'Lo'),strict=True):
            if number(k)!=173:continue
            label=v[1:]
            for _ in range(8):
                match=re.search('^'+label+r' = (\w+)',sophia,re.M)
                if not match:break
                label=match[1]
            labels.add(label)
    assert labels=={'XgSOPHIA0_DEATH1Left','XgSOPHIA0_DEATH1Right'}
    verify(120,'sophia_metasprites.inc',('crossover-sophia-extra.chr',0),labels,0,480)
    verify(246,'ordinary_body_layout_art.inc',('ordinary-bass-walk.chr',0),
           ['OrdBassWalk1Left','OrdBassWalk1Right'],0,320)
    verify(335,'zelda2_link_items.inc',('zelda2-link-items.chr',0),
           [v[1:] for v in values(source('zelda2_link_items.inc'),'Z2ItemPtrLo')],4,256)
    verify(425,'chip_dale_art.inc',('chip-dale.chr',13),
           ['CdBoxWood','CdBoxMetal','CdBoxApple'],4,320)
    verify(686,'rogue_dawn_art.inc',('rogue-dawn.chr',6),
           ['RdArtRecord'+str(i) for i,v in enumerate(values(source('rogue_dawn_art.inc'),'RdArtRecordPage')) if number(v)==6],0,288)
    verify(689,'rogue_dawn_death_art.inc',('rogue-dawn-death.chr',0),
           ['RdDeathRecordA','RdDeathRecordLeftA'],0,384)
    rc='river_city_shared_palette_art.inc'
    verify(679,rc,('river-city-shared-palette.chr',10),
           [f'RcV{v}Ink{i}{d}' for v in (0,1) for i,t in enumerate(values(source(rc),f'RcV{v}InkPage'))
            if number(t)==167 for d in ('L','R')],1,448)
    for page,pool,index,start in [(849,9,66,448),(855,12,78,160),(858,13,130,320)]:
        name='parodius_art.inc'
        labels={x[1:] for x in values(source(name),f'PnPool{pool}Lo') if x.startswith('<PnRecord')}
        verify(page,name,('parodius.chr',index),labels,6,start)
    ff=source('final_fantasy_art.inc')
    records={name:record(ff,name) for name in re.findall(r'^(FfRecord\d+):',ff,re.M)}
    assert [name for name,b in records.items() if b[0]&31==31]==['FfRecord63']
    b=records['FfRecord63']
    assert b in prg and b[0]&128
    cursor=2
    tiles=set()
    for _ in range(b[1]):
        size=b[cursor]*2
        tiles.update(x&31 for x in b[cursor+1:cursor+1+size:2])
        cursor+=1+size
    assert cursor==len(b) and max(tiles)==10
    page=raw[S.CHR+787*1024:S.CHR+788*1024]
    assert page==(S.ROOT/'chr/characters/final-fantasy.chr').read_bytes()[31*1024:32*1024]
    assert not any(page[352:])
    rows[787]=dict(file='final_fantasy_art.inc',record_count=1,exclusive_end=352,bytes=672,art=S.H(page))
    return dict(parent=PIN,rows=rows,total=sum(r['bytes'] for r in rows.values()),
                scope='Exact named records in PRG and matching source CHR. Does not establish all aliases, overlays or runtime safety.')
if __name__=='__main__':
    q=check(S.ROM.read_bytes())
    print(q['total'])
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(q,indent=2)+'\n')
