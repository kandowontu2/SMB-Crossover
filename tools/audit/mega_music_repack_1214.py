"""Repack the 24 active original Mega Man body pages into seven pages.

The existing physical-page map remains the only publisher. This does not add
a CHR window, move hurt/death/private art, or modify source actor behavior.
"""
from pathlib import Path
from hashlib import sha256
import json,re
from py65.devices.mpu6502 import MPU
from screen_music_suffixes_1214 import source,values,number,record
from special_music_repack_1214 import CHR,H,positions,unique

ROOT=Path(__file__).resolve().parents[2]
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
MIRRORS=(43,109,110,119,120,125,127)
GROUPS=((64,65,69),(67,70,66),(72,74,78),(75,76,77,81),
        (71,87,68,79),(82,84,85,86),(88,80,83))
KEEP=(53,56,61,64,60,71,77)
ACTIVE=tuple(p for p in range(53,78)if p!=62)
FREED=tuple(p for p in ACTIVE if p not in KEEP)
ID=145
READER=bytes.fromhex('b93e05c902b011bddeb37dd6b58503bddab469008504d00abddeb38503bddab48504')


def linked(raw):
    text=source('megaman_metasprites.inc')
    names=re.findall(r'^MetaspriteData [^,]+, (\w+), (\w+)',text,re.M)[:68]
    banks=bytes(map(number,values(text,'MegaManSpriteBanks')))
    assert len(names)==len(banks)==68
    for physical in MIRRORS:
        at=16+physical*8192+0xef
        assert raw[at:at+68]==banks,(physical,'MegaManSpriteBanks')
    prg4=16+4*8192
    reader=prg4+0x3f1
    assert raw[reader:reader+len(READER)]==READER
    lo,hi,delta=(prg4+pc-0xa000 for pc in (0xb3de,0xb4da,0xb5d6))
    span=16+12*8192;cursor=span;rows=[]
    for i,pair in enumerate(names):
        left=raw[lo+ID+i]|raw[hi+ID+i]<<8
        assert 0xc000<=left<0xe000
        for side,label in zip(('Left','Right'),pair):
            data=record(text,label)
            assert data[0]%4==0 and len(data)==1+data[0]
            assert raw[cursor:cursor+len(data)]==data,(label,'literal source record')
            pointer=left+(raw[delta+ID+i]if side=='Right'else 0)
            assert cursor==span+pointer-0xc000,(label,'actual linked pointer')
            if side=='Left':assert raw[delta+ID+i]==len(data)
            rows.append((i,banks[i],side,cursor,data));cursor+=len(data)
    # Execute the actual direction-to-pointer prefix to establish its carry
    # contract. Stop before any private native actor-pointer override.
    m=MPU();m.memory[0xa000:0xc000]=raw[prg4:prg4+8192]
    cases=0
    for i in range(68):
        for facing in (0,1,2):
            m.pc=0xa3f1;m.x=ID+i;m.y=0;m.memory[0x53e]=facing
            for _ in range(20):
                if m.pc==0xa413:break
                m.step()
            else:raise AssertionError('Linked pointer prefix did not return')
            expected=rows[2*i+(facing<2)][3]-span+0xc000
            assert m.memory[3]|m.memory[4]<<8==expected
            cases+=1
    return banks,rows,dict(first_id=ID,poses=68,records=len(rows),
        first=span,last=cursor,left_low=lo,left_high=hi,right_delta=delta,
        reader=reader,direction_cases=cases,source_span_hash=H(raw[span:cursor]))


def build(raw,*,parent_sha=None):
    if parent_sha is not None:assert H(raw)==parent_sha,'Unexpected explicit parent'
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    banks,rows,bindings=linked(raw)
    map_at=16+127*8192+0xe36;legacy=raw[map_at:map_at+256]
    assert len(legacy)==256
    assert list(legacy[64:89])==list(range(53,78))
    assert all([i for i,p in enumerate(legacy)if p==page]==[page+11]for page in ACTIVE)
    # Source CHR closure: these are exactly the original 25-page Mega Man
    # body pool. The inactive historical hurt page62 stays untouched.
    art=(ROOT/'chr/characters/crossover-megaman-mmc5.chr').read_bytes()
    for page in ACTIVE:
        at=CHR+page*1024;offset=(page-53)*1024
        assert raw[at:at+1024]==art[offset:offset+1024],page
    map_offsets=[]
    for bank in MIRRORS:
        at=16+bank*8192+0xe36
        assert raw[at:at+256]==legacy,(bank,'CHR map mirror')
        map_offsets.append(at)
    assert positions(raw,legacy)==map_offsets
    # None of the physical special/Samus/remaining/HUD selectors can address
    # pages53..77. The native Giant art pool is even168..214; private character
    # pools begin at256, and current hurt244/245 and death91 remain excluded.
    physical=source('chr_map_mmc5.inc')
    aliases={n:list(map(number,values(physical,n)))for n in
        ('SsPhysicalBanks','SmWeaponPhysicalBanks','AvPhysicalBanks','InvHudPhysicalBanks')}
    assert all(set(FREED).isdisjoint(v)and set(FREED).isdisjoint(x|1 for x in v)for v in aliases.values())
    excluded=[62,91,117,118,119,244,245,246]
    out=bytearray(raw);dest={};slotmap={};packed=[]
    for group,page in zip(GROUPS,KEEP,strict=True):
        patterns=[]
        for logical in group:
            dest[logical]=page
            for i,b,side,at,data in rows:
                if b!=logical:continue
                for tile in data[1::4]:
                    if (tile>>6)+4*(tile&1)!=0:continue
                    p=CHR+legacy[logical]*1024+(tile&62)*16
                    pixels=raw[p:p+32]
                    if pixels not in patterns:patterns.append(pixels)
                    slotmap[logical,tile&62]=2*patterns.index(pixels)
        assert len(patterns)<=32,(group,len(patterns))
        p=CHR+page*1024;out[p:p+1024]=b''.join(patterns).ljust(1024,b'\0')
        packed.append(dict(page=page,logical_banks=list(group),patterns=len(patterns)))
    assert set(dest)==set(range(64,89))-{73}
    changed={}
    for i,b,side,at,data in rows:
        if b not in dest:continue
        for offset in range(1,len(data),4):
            tile=data[offset]
            if (tile>>6)+4*(tile&1)!=0:continue
            value=slotmap[b,tile&62]
            assert at+offset not in changed
            changed[at+offset]=value;out[at+offset]=value
    for at in map_offsets:
        for logical,page in dest.items():out[at+logical]=page
    for page in FREED:
        at=CHR+page*1024;out[at:at+1024]=bytes(1024)
    sprites=0
    for i,b,side,at,data in rows:
        assert out[at]==data[0]
        for offset in range(1,len(data),4):
            tile=data[offset];new=out[at+offset]
            assert out[at+offset+1:at+offset+4]==data[offset+1:offset+4]
            if b not in dest or (tile>>6)+4*(tile&1)!=0:
                assert new==tile;continue
            a=CHR+legacy[b]*1024+(tile&62)*16
            z=CHR+out[map_at+b]*1024+(new&62)*16
            assert raw[a:a+32]==out[z:z+32],(i,side,offset)
            sprites+=1
    # Linked pointer bytes, direction arithmetic, private/hurt/death/normal
    # buster sources, all other PRG and all other CHR stay literal.
    for page in excluded:
        at=CHR+page*1024;assert out[at:at+1024]==raw[at:at+1024]
    permitted=set(changed)|{at+logical for at in map_offsets for logical in dest}
    assert all(i in permitted for i,(a,b)in enumerate(zip(raw[:CHR],out[:CHR]))if a!=b)
    assert all((i-CHR)//1024 in ACTIVE for i in range(CHR,len(raw))if raw[i]!=out[i])
    for at in map_offsets:assert out[at:at+256]==out[map_at:map_at+256]
    result=bytes(out)
    return result,dict(parent=H(raw),candidate=H(result),groups=packed,
        freed_pages=list(FREED),freed_bytes=1024*len(FREED),excluded_pages=excluded,
        map_offsets=map_offsets,linked=bindings,sprite_parts=sprites,
        remapped_cells=len(changed),aliases=aliases,
        scope='Static original linked body pixels, seven legacy map mirrors and actual compact right-pointer prefix. No emulator, foreign producer or complete gameplay qualification.')


if __name__=='__main__':
    import special_music_repack_1214 as Special
    original=ROM.read_bytes()
    special,first=Special.build(original,parent_sha=H(original))
    combined,report=build(special,parent_sha=first['candidate'])
    assert all(not any(combined[CHR+p*1024:CHR+(p+1)*1024])for p in Special.FREED)
    report['previous_special']=dict(candidate=first['candidate'],freed_pages=first['freed_pages'],
        unchanged_freed_pages=True)
    print(report['freed_pages'],report['sprite_parts'],report['freed_bytes'],flush=True)
    out=ROOT/'build/mega-music-repack-1214/proof.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
