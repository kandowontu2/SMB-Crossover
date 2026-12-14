"""Deduplicate existing special-weapon patterns; return an in-memory cartridge.

No emulator, source build, ROM writer or general CHR ownership grant. All
linked source records, three selectors and the Water Shield fast path are
bound to literal preimages before changing their physical page selection.
"""
from pathlib import Path
from hashlib import sha256
import json
from screen_music_suffixes_1214 import source,values,number,record

ROOT=Path(__file__).resolve().parents[2]
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
CHR=1048592
GROUPS=((0,1),(2,3),(4,11),(5,12),(6,7),(8,9),(10,13),(14,15))
KEEP=(169,173,177,179,181,185,189,197)
FREED=(171,175,183,187,191,193,195,199)
H=lambda b:sha256(b).hexdigest()


def positions(raw,needle,lo=16,hi=CHR):
    result=[];at=lo
    while True:
        at=raw.find(needle,at,hi)
        if at<0:return result
        result.append(at);at+=1


def unique(raw,needle,lo=16,hi=CHR):
    found=positions(raw,needle,lo,hi)
    assert len(found)==1,(needle.hex(),found)
    return found[0]


def physical(raw,pair):
    bank,pc=pair
    base=0xa000 if bank in (10,60,61)else 0xc000
    assert base<=pc<base+8192
    return 16+bank*8192+pc-base


def alias_inventory(raw,table):
    text=source('chr_map_mmc5.inc')
    other={name:bytes(map(number,values(text,name)))for name in
           ('SmWeaponPhysicalBanks','AvPhysicalBanks','InvHudPhysicalBanks')}
    assert set(FREED).isdisjoint(other['InvHudPhysicalBanks'])
    assert set(FREED).isdisjoint(x|1 for key in ('SmWeaponPhysicalBanks','AvPhysicalBanks')for x in other[key])
    # Bind the actual readers as well as the source tables. Table addresses can
    # move within their existing physical bank; actual published values cannot.
    bound={}
    for name,bank in (('SmWeaponPhysicalBanks',10),('AvPhysicalBanks',61)):
        sites=[]
        for at in range(16+bank*8192,16+(bank+1)*8192-5):
            if raw[at]==0xbd and raw[at+3:at+5]==b'\x09\x01':
                pc=int.from_bytes(raw[at+1:at+3],'little')
                if not 0xa000<=pc<0xc000:continue
                pos=physical(raw,(bank,pc))
                if raw[pos:pos+len(other[name])]==other[name]:sites.append((at,pos))
        assert len(sites)==1,(name,sites)
        bound[name]=dict(reader=sites[0][0],table=sites[0][1],pages=[x|1 for x in other[name]])
    legacy=[]
    for bank in (43,109,110,119,120,125,127):
        at=16+8192*bank+0xe36;data=raw[at:at+256]
        assert len(data)==256 and set(FREED).isdisjoint(data)
        legacy.append(dict(bank=bank,offset=at,hash=H(data)))
    # The 34 native Giant pages are even. All pages retired here are odd.
    assert all(p&1 for p in FREED)
    assert 201 in bound['AvPhysicalBanks']['pages']
    return dict(other=bound,legacy=legacy,shared_page_201_untouched=True,
        scope='Named installed legacy, Samus, remaining-weapon and Giant selectors. Normal initialized families; no corrupted selector tuples.')


def build(raw,*,parent_sha=None):
    if parent_sha is not None:assert H(raw)==parent_sha,'Unexpected explicit parent'
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    text=source('special_art.inc')
    families=bytes(map(number,values(text,'SsArtFamilies')))
    assert len(families)==115 and set(families)==set(range(17))
    start=16+13*8192
    family_at=unique(raw,families,start,start+8192)
    tables=family_at-4*115
    banks=raw[family_at+115:family_at+230]
    assert set(banks)=={13,20}
    old=bytes(range(168,202,2))
    select=unique(raw,old,16+60*8192,16+61*8192)
    select_pc=0xa000+(select-16)%8192
    selectors=[]
    for bias,op in ((0,0xbd),(4,0xad)):
        needle=bytes([op])+(select_pc+bias).to_bytes(2,'little')+b'\x09\x01'
        selectors+=positions(raw,needle,16+60*8192,16+61*8192)
    assert len(selectors)==3,selectors
    aliases=alias_inventory(raw,select)
    source_art=(ROOT/'chr/characters/special-weapons-mmc5.chr').read_bytes()
    for page in range(169,201,2):
        at=CHR+page*1024
        off=(page-168)*1024
        assert raw[at:at+1024]==source_art[off:off+1024],page
    linked=[];pixels={f:set()for f in range(17)};oldslots={f:set()for f in range(17)}
    for i,family in enumerate(families):
        for side,index in (('Left',0),('Right',2)):
            pc=raw[tables+index*115+i]|raw[tables+(index+1)*115+i]<<8
            at=physical(raw,(banks[i],pc))
            expected=record(text,f'SsArt{i}{side}')
            assert raw[at:at+len(expected)]==expected,(i,side,hex(pc))
            assert expected[0]%4==0 and len(expected)==expected[0]+1
            linked.append((i,family,side,at,expected))
            for tile in expected[1::4]:
                window=(tile>>6)+4*(tile&1)
                if window!=4:continue
                slot=tile&62;oldslots[family].add(slot)
                p=CHR+(169+2*family)*1024+16*slot
                pixels[family].add(raw[p:p+32])
    out=bytearray(raw);maps={};used=[];destinations={16:201}
    for group,page in zip(GROUPS,KEEP,strict=True):
        patterns=[]
        for family in group:
            destinations[family]=page
            for slot in sorted(oldslots[family]):
                at=CHR+(169+2*family)*1024+16*slot
                image=raw[at:at+32]
                if image not in patterns:patterns.append(image)
                maps[family,slot]=patterns.index(image)*2
        assert len(patterns)<=32,(group,len(patterns))
        at=CHR+1024*page;out[at:at+1024]=b''.join(patterns).ljust(1024,b'\0')
        used.append(dict(page=page,families=list(group),patterns=len(patterns)))
    for page in FREED:
        at=CHR+1024*page;out[at:at+1024]=bytes(1024)
    changed_cells={}
    for i,family,side,at,data in linked:
        if family==16:continue
        for offset in range(1,len(data),4):
            tile=data[offset]
            if (tile>>6)+4*(tile&1)!=4:continue
            value=maps[family,tile&62]|1
            if at+offset in changed_cells:assert changed_cells[at+offset]==value
            changed_cells[at+offset]=value;out[at+offset]=value
    for family,page in destinations.items():out[select+family]=page-1
    # Water's direct immediate and its precompiled eight-part tile table are
    # separate from SsArt. They must receive exactly the same slot mapping.
    water_tiles=bytes((59,57,59,57,63,61,63,61))
    water_at=unique(raw,water_tiles,16+60*8192,16+61*8192)
    for j,tile in enumerate(water_tiles):out[water_at+j]=maps[4,tile&62]|1
    water_code=unique(raw,bytes.fromhex('a9399d010260'),16+60*8192,16+61*8192)
    out[water_code+1]=maps[4,56]|1
    # Prove every linked sprite's complete 8x16 source pixels and its remaining
    # bytes. This includes transparent patterns and both facings.
    sprites=0
    for i,family,side,at,data in linked:
        assert out[at]==data[0]
        for offset in range(1,len(data),4):
            before=data[offset];after=out[at+offset]
            assert out[at+offset+1:at+offset+4]==data[offset+1:offset+4]
            if (before>>6)+4*(before&1)!=4:
                assert before==after;continue
            old_at=CHR+(169+2*family)*1024+(before&62)*16
            new_at=CHR+(out[select+family]|1)*1024+(after&62)*16
            assert out[new_at:new_at+32]==raw[old_at:old_at+32],(i,side,offset)
            sprites+=1
    for before,after in zip(water_tiles,out[water_at:water_at+8]):
        old_at=CHR+177*1024+(before&62)*16
        new_at=CHR+177*1024+(after&62)*16
        assert raw[old_at:old_at+32]==out[new_at:new_at+32]
    assert out[CHR+201*1024:CHR+202*1024]==raw[CHR+201*1024:CHR+202*1024]
    assert out[CHR+512*1024:]==raw[CHR+512*1024:]
    prg_allowed=set(changed_cells)|set(range(select,select+17))|set(range(water_at,water_at+8))|{water_code+1}
    assert all(a in prg_allowed for a,(x,y)in enumerate(zip(raw[:CHR],out[:CHR]))if x!=y)
    affected=set(KEEP)|set(FREED)
    assert all((a-CHR)//1024 in affected for a in range(CHR,len(raw))if raw[a]!=out[a])
    result=bytes(out)
    return result,dict(parent=H(raw),candidate=H(result),groups=used,
        freed_pages=list(FREED),freed_bytes=1024*len(FREED),physical_table=select,
        families_table=family_at,pointer_tables=tables,selector_readers=selectors,
        records=len(linked),sprite_parts=sprites,remapped_cells=len(changed_cells),
        water_tiles=water_at,water_immediate=water_code+1,aliases=aliases,
        scope='Static linked-record and source-pixel preservation with actual selector aliases and both Water fast paths. No emulator or full runtime producer qualification.')


if __name__=='__main__':
    _,report=build(ROM.read_bytes())
    print(report['freed_pages'],report['sprite_parts'],report['remapped_cells'],flush=True)
    out=ROOT/'build/special-music-repack-1214/proof.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
