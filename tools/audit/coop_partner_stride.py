"""Private co-op motion on existing 4- and 6-piece layouts."""
import coop_partner_ring as ring
from coop_partner_ring import CHR,H,read,QA,bodies

HEROES=('DONKEY KONG JR','SHINOBI','THOMAS','METAL STORM')


def bank_track(text,marker):
    return bodies.skin.prior.banks(text,marker).replace(
        'qm.pagesLive[0],qm.pagesLive[7],r(0x73e0),r(0x147),r(0x73e7),r(0x14e)',
        'qm.pagesLive[0],qm.pagesLive[4] or -1,qm.pagesLive[5] or -1,qm.pagesLive[7],r(0x73e0),r(0x147),r(0x73e4),r(0x14b)')


def banks(image):
    for name in HEROES:
        tag='stride-banks-'+bodies.runs.slug(name)
        bodies.runs.mini.observe(image,name,tag,transform=bank_track)
        print(name,read(tag)['checks']['motion'][:5],flush=True)

# Tick numbers refer to the lead's real controller sequence in each pair.
SOURCES={
    'DONKEY KONG JR':((31,51,55,57),(0,1,2,3,0,0,0)),
    'SHINOBI':((31,59,131,143),(0,1,0,2,3,3,0)),
    'THOMAS':((31,53,59),(0,1,2,0,1,1,0)),
    'METAL STORM':((53,55,59,63,143),(0,1,2,3,4,4,0)),
}


def frames(name):
    times,order=SOURCES[name]
    tag=bodies.runs.slug(name)
    src=read('runs-stride2-'+tag)
    banks=read('stride-banks-'+tag)
    assert all(row['candidate_SHA256']==ring.CHILD and row['name']==name for row in (src,banks))
    rows={r[0]:r[-1].partition('|')[0] for r in src['checks']['motion']}
    result=[]
    for tick in times:
        pieces=[tuple(map(int,s.split('/'))) for s in rows[tick].split(',')]
        pages={p for p,t,a,y,x in pieces}
        assert len(pages)==1 and all(a<4 for p,t,a,y,x in pieces)
        page=pages.pop()
        latch=1 if pieces[0][1]&1 else 0
        # Slot 4 uses the native DK Jr remapper. The time series for
        # both even-tile leads has a one-update mapper delay.
        live={int(row[1].split(',')[latch]) for row in banks['checks']['motion']}
        if name==HEROES[0]:
            assert page==791 and live=={959}
            page=959
        assert page in live
        left=min(t[4] for t in pieces)
        width=max(t[4] for t in pieces)-left
        feet=max(t[3] for t in pieces)
        parts=sorted((t&62,feet-y,x-left+4-width//2) for p,t,a,y,x in pieces)
        if name=='METAL STORM':
            parts.sort(key=lambda t:(-t[1],t[2]))
        result.append((page,parts))
    return result,order


def record(image,page,parts):
    # Existing shared layouts, with no changes to the renderer.
    k={(4,0):16,(4,16):15,(6,16):38,(6,32):43}[len(parts),parts[0][1]]
    table=image[CHR+990*1024:CHR+991*1024]+image[CHR+993*1024:CHR+994*1024]
    y=800+table[436+k]
    x=963+table[499+k]
    for j,(tile,dy,dx) in enumerate(parts):
        assert (dy,dx&255)==(table[y+j],table[x+j])
    tiles=bytes(t for t,_,_ in parts)
    if all(t==tiles[0]+2*j for j,t in enumerate(tiles)):
        tiles=bytes([(tiles[0]-4)&255|1])
    return bytes([page&255,(page>>8)*64+k])+tiles


def compose(parent):
    assert H(parent)==ring.CHILD
    out=bytearray(parent)
    head=CHR+990*1024
    # Thomas and Ted's retired previews previously occupied eleven bytes.
    other=CHR+993*1024+0x393
    assert out[other:other+11]==bytes.fromhex('be8f0db26c0a0806040200')
    assert out[ring.BASE+677:ring.BASE+768]==bytes([255])*91
    data=bytearray()
    for name in HEROES:
        n=bodies.registry(True).index(name)
        assert out[head+381+n]<128
        poses,order=frames(name)
        buf=bytearray()
        offsets=[]
        for p,parts in poses:
            offsets.append(len(buf))
            buf.extend(record(parent,p,parts))
        ptr=0xbc00+677+len(data)
        base=ptr if name=='THOMAS' else ptr+10
        plan=bytes([129,base&255,base>>8]+[offsets[k] for k in order])
        if name=='THOMAS':
            out[other:other+10]=plan
            ptr=0xa793
        else:
            data.extend(plan)
        out[head+326+n],out[head+381+n]=ptr&255,ptr>>8
        data.extend(buf)
    assert len(data)<=91,len(data)
    out[ring.BASE+677:ring.BASE+677+len(data)]=data
    return bytes(out)

CHILD='144a3bb7ad75ddb368708362a2d305f6f1aaca89530f8ec1ec3169f791ea35c1'


def pose(pad,speed,phase):
    if speed:return 4 if speed>=128 else 5
    return (1,2,3,2)[(phase>>2)&3] if pad&3 else 0


def render(parent,image):
    profiles={n:frames(n) for n in HEROES}
    def check(name,left,x,slots,pad,speed,phase,old,new):
        if name not in HEROES:
            assert old==new,name
            return
        plans,order=profiles[name]
        page,parts=plans[order[pose(pad,speed,phase)]]
        assert new[:2]==(page&255,128+(page>>8)),(name,new[:2],page)
        expected=bytearray(bytes((48,2,3,8))*64)
        for j in range(slots):expected[16+j*4]=248
        for k,(t,dy,dx) in zip(range(16,16+slots*4,4),parts):
            sx=x+(8-dx if left else dx)
            sy=192-dy
            if not 0<=sx<256:sx=sy=248
            expected[k:k+4]=bytes((sy,t|193,1+left,sx))
        assert new[2]==expected,(name,left,x,slots,pad,speed,phase,new[2][16:52].hex(),expected[16:52].hex())
    return bodies.skin.prior.render_checks(parent,image,changed=check,body_page=934)


def openings(image,same):
    def track(text,marker):
        # Give double picks a full grounded cycle before the jump. Their
        # retained OAM frames can hide the first stride in a ten-tick run.
        if same:
            assert 'right=n>=70' in text
            text=text.replace('right=n>=70','right=n>=62')
        return bodies.track(text,marker)
    for name in HEROES:
        tag='stride-'+bodies.runs.slug(name)+('-double' if same else '')
        bodies.runs.mini.observe(image,name,tag,mirror=same,transform=track,
                                 expected_pages=sorted({page for page,_ in frames(name)[0]}))


def native(image):
    assert H(image)==CHILD
    for same in (False,True):
        openings(image,same)
    aim=ring.prev.prev.aim
    aim.rapid.base.rygar(image,'stride')
    w=aim.walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='stride')

def build():
    return compose(ring.build())


def verify(name,same):
    tag='stride-'+bodies.runs.slug(name)+('-double' if same else '')
    row=read(tag)
    assert row['candidate_SHA256']==CHILD and row['name']==name
    q=row['checks']
    assert q['bodyChecks']>=70 and q['cookie']==165 and q['readback']==6144
    assert q['origin'][1]==q['landing'][1]>q['jump'][1]
    seen=set()
    plans,order=frames(name)
    for tick,pad,speed,phase,face,page,record,xpos in q['motion']:
        k=order[pose(pad,speed,phase)]
        seen.add((k,face))
        src,parts=plans[k]
        assert page==src
        actual=[tuple(map(int,v.split('/'))) for v in record.split(',')]
        expected=[(t,y,8-x if face else x,1+face) for t,y,x in parts]
        expected=[p for p in expected if 0<=xpos+p[2]<256]
        assert actual==expected,(tag,tick,k,actual,expected)
    assert {k for k,_ in seen}==set(order) and {f for _,f in seen}=={0,64},(name,seen)
    return dict(redraws=q['bodyChecks'],changes=len(q['motion'])-1,combinations=sorted(seen))


def qualify():
    import json
    from coop_edn8_pair import PIN
    original=ring.prev.build()
    parent=ring.compose(original)
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('ring-gate')['candidate_SHA256']
    motions={name:[verify(name,same) for same in (False,True)] for name in HEROES}
    for pose_name in ('standing','duck'):
        row=read('rygar-stride-'+pose_name)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-ring-'+pose_name)['trace']
    stage=read('stride-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,render_checks=render(parent,image),openings=motions,
        bootstrap=ring.loader_checks(image),bowser=ring.bowser(original,image),
        scope='Mario lead and matching partners. Opening controller inputs, both facings and all selected poses. Shared palette. Thomas reuses a stride in air, Metal Storm uses single-page substitutes at idle and in air. No hardware test.')
    (QA/'coop-stride-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (ring.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
