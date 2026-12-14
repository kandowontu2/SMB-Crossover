"""Compare installed music ranges, including the actual cold-loaded players."""
import json
import audit_music_driver_duplicates_1213 as old
from shared_decode_music_1214 import S,A,PIN
OUT=S.ROOT/'build/installed-drivers-1214'
def doc(name):
    return json.loads((S.ROOT/name).read_bytes())

def cold(image):
    obj=S.assemble(extend=A.extend)
    hook=obj['images']['HOOK']
    pos=S.M.off(14,S.START)
    assert image[pos:pos+len(hook)]==hook
    assert image[S.EXT:S.EXT+512]==obj['images']['EXT'].ljust(512,b'\0')
    m=S.D.Bus(image,image[S.CHR+743*1024:S.CHR+756*1024])
    list.__setitem__(m,slice(S.START,S.START+len(hook)),hook)
    m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
    m.ram[5][:],m.ram[6][:]=S.originals(image)
    for tag,name,bank in ((1,'Contra Force',6),(2,'Mini',5),(3,'CV3',5),
                          (4,'CV3',5),(5,'CV3',5),(6,'Celeste',6),(7,'Arthur',5)):
        c=S.D.NesMPU(memory=m,pc=obj['symbols']['Route'])
        c.a=tag
        c.sp=0xd7
        c.stPushWord(0x7aff)
        for _ in range(3000000):
            if c.pc==0x7b00:break
            c.step()
        assert c.pc==0x7b00 and c.sp==0xd7 and m.low==0 and m.c==4
        assert m[0xdff0]==(S.TAGS+(90,71))[tag]
        blob=bytes(m.ram[bank])
        if tag==1:
            core=doc('docs/qa/cf-component-1214.json')['layout']['CF_CORE']
            data=blob[0x810:0x810+core['bytes']]
            assert data.count(bytes.fromhex('2000dd'))==1
            assert S.H(data.replace(bytes.fromhex('2000dd'),bytes.fromhex('2014ec')))==core['SHA256']
        yield name,bank,blob

def audit(image):
    assert S.H(image)==PIN
    base=doc('docs/qa/music-driver-duplicates-1213.json')
    sunny,zelda=old.archives(image,doc)
    bodies={}
    ranges={}
    occupied={}
    def add(name,space,bank,pc,data):
        assert data
        if space=='PRG':
            start=S.M.off(bank,pc)
            end=start+len(data)
            for (a,b),other in occupied.items():
                assert end<=a or b<=start,(other,name)
            occupied[start,end]=name
        bodies.setdefault(name,[]).append(data)
        ranges.setdefault(name,[]).append([space,bank,pc,len(data),S.H(data)])
    for row in base['inventory']:
        name=row['name']
        if name in ('Metroid 15','Metroid 16','MM3','Sunny','Zelda II'):continue
        name=name.removesuffix(' candidate').replace('Proto MM3','MM3 + Proto')
        for cap in row['capsules']:
            b,a,n=cap['bank'],cap['CPU'],cap['bytes']
            if name=='Parodius':
                # PC_CORE starts after the stream pool. C000 aliases Kung Fu.
                a=0xc819
            if name=='WWF':
                pos=S.CHR+b*1024
                space='CHR'
            else:
                pos=S.M.off(b,a)
                space='PRG'
            add(name,space,b,a,image[pos:pos+n])
    for pc,blob in sunny[:4]:add('Sunny','WRAM',4,pc,blob)
    for bank,pc,blob in zelda:
        if bank==7:add('Zelda II','WRAM',bank,pc,blob)
    for name,b,start,end in [('Prince',11,0xa000,0xb349),('Prince',11,0xb400,0xb500),
                             ('Bubble Bobble',15,0xb000,0xbfef),('Metal Storm',16,0xd000,0xdf05),
                             ('Metal Storm',16,0xdf3c,0xe000),('Karnov',17,0xa48b,0xaff8),
                             ('Karnov',114,0xdeac,0xdf1d)]:
        pos=S.M.off(b,start)
        add(name,'PRG',b,start,image[pos:pos+end-start])
    for name,b,blob in cold(image):
        if name in bodies:
            assert name=='CV3' and bodies[name]==[blob]
        else:add(name,'WRAM',b,0xc000,blob)
    exact=old.exact_screen(bodies)
    moved=old.rebased_screen(bodies)
    assert len(bodies)==42
    largest=max((h['largest'][0][0],h['left'],h['right']) for h in exact['hits'])
    assert largest==(256,'Sunny','Celeste')
    table=bodies['Sunny'][0][420:676]
    assert table==bodies['Celeste'][0][2503:2759]
    for i in range(16):
        row=table[i*16:i*16+16]
        assert row==bytes(sorted(row)) and row[-1]==i
    assert len({tuple(map(S.H,parts)) for parts in bodies.values()})==len(bodies)
    assert exact['engine_capsule_pairs']==moved['engine_capsule_pairs']==len(bodies)*(len(bodies)-1)//2
    print(len(bodies),len(exact['hits']),moved['matched_pairs'])
    return dict(parent=PIN,ranges=ranges,exact=exact,relocated=moved,
                distinct_range_sets=len(bodies),verified_reclaimable_bytes=0,
                largest_exact='Sunny and Celeste share a 16 by 16 table with ascending rows capped at 0 through 15.',
                corrections=['Parodius core begins at C819 in PRG42. C000 included Kung Fu.',
                             'Contra Force core starts at C810 in RAM6. RAM5 contains score data.',
                             'Metroid now uses PRG17. MM3 and Proto share PRG64.'],
                scope='Current code-bearing ranges, including embedded data. Excludes dispatch-only glue and independent score banks. No equivalence or safe deletion implied.')
if __name__=='__main__':
    result=audit(S.ROM.read_bytes())
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
