"""Static low-CHR gap screen, linked records only; no emulator or allocator."""
from pathlib import Path
from hashlib import sha256
import re,json
from collections import defaultdict
from screen_music_suffixes_1214 import source,record,values,number
from special_music_repack_1214 import positions
import music_gaps_1214 as G

ROOT=Path(__file__).resolve().parents[2]
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
CHR=1048592
ROLES=(('bass_metasprites.inc','XgBASS'),('ryu_metasprites.inc','XgRYU'),
 ('sophia_metasprites.inc','XgSOPHIA'),('lance_metasprites.inc','RgLANCE'),
 ('bill_metasprites.inc','RgBILL'),('link_metasprites.inc','RgLINK'),
 ('simon_metasprites.inc','RgSIMON'),('rygar_metasprites.inc','XgRYGAR'),
 ('luigi_metasprites.inc','XgLUIGI'),('pit_metasprites.inc','XgPIT'),
 ('bass_special_poses.inc','SsBass'),('megaman_special_poses.inc','SsMega'),
 ('scrooge_metasprites.inc','XgSCROOGE'))
H=lambda b:sha256(b).hexdigest()


def resolve(text,name):
    for _ in range(16):
        m=re.search('^'+re.escape(name)+r'\s*=\s*(\w+)\s*$',text,re.M)
        if not m:return name
        name=m[1]
    raise ValueError('Alias cycle')


def bind(raw,file,prefix):
    text=source(file);banks=bytes(map(number,values(text,prefix+'Banks')));n=len(banks)
    labels={side:[resolve(text,s[1:])for s in values(text,prefix+side+'Lo')]
            for side in ('Left','Right')}
    assert all(len(ls)==n for ls in labels.values())
    candidates=[]
    for table in positions(raw,banks):
        pointer=table-4*n;physical=(table-16)//8192
        if pointer<16+physical*8192:continue
        for base in (0xa000,0xc000,0xe000):
            rows=[]
            for side,index in (('Left',0),('Right',2)):
                for i,label in enumerate(labels[side]):
                    data=record(text,label)
                    pc=raw[pointer+index*n+i]|raw[pointer+(index+1)*n+i]<<8
                    at=16+physical*8192+pc-base
                    if not base<=pc<base+8192 or raw[at:at+len(data)]!=data:break
                    if data[0]%4 or len(data)!=1+data[0]:break
                    rows.append((banks[i],label,at,data))
                else:continue
                break
            if len(rows)==2*n:candidates.append((table,physical,base,rows))
    assert len(candidates)==1,(prefix,'linked table candidates',[(a,b,c)for a,b,c,_ in candidates])
    table,physical,base,rows=candidates[0]
    return rows,dict(file=file,prefix=prefix,table=table,bank=physical,cpu_base=base,
        entries=n,records=len(rows),source=H((ROOT/'src'/file).read_bytes()))


def inspect(raw):
    five=json.loads((ROOT/'docs/qa/music-five-1214.json').read_bytes())
    assert H(raw)==five['parent']
    occupied={p for row in five['tracks'].values()for p,a,n in row['parts']}
    exclude=set(G.EXCLUDE)|set(range(0,22))|set(range(53,78))|set(range(168,244))|{110,255}
    exclude.update(range(308,321));exclude.update(occupied)
    maps=raw[16+127*8192+0xe36:16+127*8192+0xe36+256]
    mirrors=[]
    for bank in (43,109,110,119,120,125,127):
        at=16+bank*8192+0xe36
        assert raw[at:at+256]==maps
        mirrors.append(dict(bank=bank,offset=at,hash=H(raw[at:at+256])))
    touched=defaultdict(set);owners=defaultdict(set);bindings=[];failures=[];unsafe=set();overlays=[]
    for file,prefix in ROLES:
        text=source(file);pages={maps[number(x)]for x in values(text,prefix+'Banks')}
        try:rows,binding=bind(raw,file,prefix)
        except (AssertionError,ValueError)as e:
            failures.append(dict(prefix=prefix,why=str(e),pages=sorted(pages)));unsafe.update(pages);continue
        bindings.append(binding)
        for logical,label,at,data in rows:
            page=maps[logical];owners[page].add(prefix)
            for tile in data[1::4]:
                if (tile>>6)+4*(tile&1)==0:touched[page].add((tile&62)//2)
        # Native projectile records can share the body's ordinary window0.
        # Count every source pointer-table target, even when a particular
        # projectile would normally select another publication family.
        extra=set();linked=0
        for name in re.findall(r'^(\w*(?:Weapon|Chain)\w*Lo):',text,re.M):
            for token in values(text,name):
                label=resolve(text,token[1:]);data=record(text,label)
                matches=positions(raw,data,16+binding['bank']*8192,16+(binding['bank']+1)*8192)
                assert matches,(prefix,name,label,'weapon preimage')
                extra.update((tile&62)//2 for tile in data[1::4]if (tile>>6)+4*(tile&1)==0)
                linked+=1
        if extra:
            for page in pages:touched[page].update(extra)
            overlays.append(dict(prefix=prefix,targets=linked,body_slots=sorted(extra)))
    # Lance deliberately shares Bill's ordinary gun sprites. Injury glyphs
    # share the white hurt page and can be produced independently of the body.
    bill=next(row['body_slots']for row in overlays if row['prefix']=='RgBILL')
    for page in owners:
        if 'RgLANCE'in owners[page]:touched[page].update(bill)
    text=source('megaman_injury_art.inc');spark=set()
    for token in values(text,'MmHurtFxLo'):
        data=record(text,resolve(text,token[1:]));assert data in raw[16:CHR]
        spark.update((tile&62)//2 for tile in data[1::4]if (tile>>6)+4*(tile&1)==0)
    touched[245].update(spark)
    overlays.append(dict(prefix='MmHurtFx on Bass hurt',targets=4,body_slots=sorted(spark)))
    # Darkwing's second projectile page is independently published at sprite
    # window5. Bind its entire 30x2 descriptor table and literal publisher.
    dw=source('darkwing_art.inc');labels={side:[s[1:]for s in values(dw,'DwWeapon'+side+'Lo')]
        for side in ('L','R')};n=len(labels['L']);assert n==len(labels['R'])==30
    base=bytes(map(number,values(dw,'DwWeaponBase')))
    starts=positions(raw,base,16+68*8192,16+69*8192);assert len(starts)==1
    pointer=starts[0]-4*n;dw_rows=0
    for side,index in (('L',0),('R',2)):
        for i,label in enumerate(labels[side]):
            pc=raw[pointer+index*n+i]|raw[pointer+(index+1)*n+i]<<8
            at=16+68*8192+pc-0xc000;data=record(dw,label)
            assert 0xc000<=pc<0xe000 and raw[at:at+len(data)]==data
            assert data[0]%4==0 and len(data)==data[0]+1
            touched[303].update((tile&62)//2 for tile in data[1::4]if (tile>>6)+4*(tile&1)==5)
            dw_rows+=1
    publisher=positions(raw,bytes.fromhex('a92fa201a005'));assert publisher==[552023]
    assert raw[CHR+303*1024:CHR+304*1024]==(ROOT/'chr/characters/darkwing.chr').read_bytes()[27*1024:28*1024]
    owners[303].add('Darkwing projectile window5')
    bindings.append(dict(file='darkwing_art.inc',prefix='DwWeapon',table=pointer,bank=68,
        cpu_base=0xc000,entries=n,records=dw_rows,publisher=publisher[0],physical_page=303,window=5))
    spans=[];rejected=[]
    for page,start,end in G.gaps(raw):
        if page>420 or page in exclude or page in unsafe or page not in owners:continue
        available=[slot for slot in range(start//32,end//32)if slot not in touched[page]]
        runs=[]
        for slot in available:
            if runs and runs[-1][1]==slot:runs[-1][1]+=1
            else:runs.append([slot,slot+1])
        for a,b in runs:
            if b-a<2:continue
            a*=32;b*=32
            assert not any(raw[CHR+page*1024+a:CHR+page*1024+b])
            spans.append([page,a,b])
        if len(available)<(end-start)//32:rejected.append([page,start,end,sorted(touched[page]&set(range(start//32,end//32)))])
    # A second logical alias must not bypass the record corpus above.
    bound_logicals={number(x)for file,prefix in ROLES for x in values(source(file),prefix+'Banks')}
    for page,_,_ in spans:
        aliases={i for i,p in enumerate(maps)if p==page}
        assert page==303 or aliases and aliases<=bound_logicals,(page,aliases-bound_logicals)
    return dict(parent=H(raw),five_image=five['image'],spans=spans,total=sum(b-a for p,a,b in spans),
        linked_capacity=sum(b-a-4 for p,a,b in spans),
        page_owners={str(p):sorted(owners[p])for p,_,_ in spans},bindings=bindings,
        map_mirrors=mirrors,projectile_and_injury_overlays=overlays,
        page_hashes={str(p):H(raw[CHR+p*1024:CHR+(p+1)*1024])for p,_,_ in spans},
        rejected_referenced_tiles=rejected,unbound_roles=failures,
        exclusions=sorted(exclude),scope='Installed literal generated bank/pointer records, all listed facings/variants and referenced transparent tiles. No emulator, foreign publisher closure or allocation grant.')


if __name__=='__main__':
    report=inspect(ROM.read_bytes());print('TOTAL',report['total'],report['spans'],flush=True)
    print('UNBOUND',report['unbound_roles'],flush=True)
    out=ROOT/'build/music-gaps-low-1214/proof.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')
