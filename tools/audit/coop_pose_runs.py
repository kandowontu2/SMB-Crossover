"""Fit P2 movement sequences by encoding consecutive native tile runs."""
from unittest.mock import patch
import coop_mini_walk as mini
from coop_mini_walk import CHR,PAGES,QA,H,START,walk,read
from coop_multibody_sources import STATES,mirror

def slug(name):
    return name.lower().replace(' ','-')

def track(text,marker):
    return text.replace(marker,marker+"""
   local p1,p2={},{}
   local ox,oy=nil,nil
   for j=0x200,0x2fc,4 do
    local y,t,attr,x=r(j),r(j+1),r(j+2),r(j+3)
    if y<224 and y>32 then
     if t&193==193 then
      table.insert(p2,t&62)
     elseif math.abs(x-(r(0x75)-r(0x71f))%256)<24 then
      ox=ox or x
      oy=oy or y
      local k=(t>>6)+4*(t&1)
      local page=r(0x147+k)+256*(r(0x73e0+k)&3)
      if k==4 and r(0x7e05)~=0 then page=r(0x7e06)+256*(r(0x73ec)&3) end
      table.insert(p1,table.concat({page,t,attr,y-oy,x-ox},'/'))
     end
    end
   end
   qm.motion=qm.motion or {}
   local key=table.concat(p1,',')..'|'..table.concat(p2,',')
   if key~=qm.lastKey and #qm.motion<90 then
    table.insert(qm.motion,{update,r(0xdc),r(0xdd),r(0x5d9f),r(0x14e)+256*(r(0x73e7)&3),key})
    qm.lastKey=key
   end
""")

def collect(image,names,kind='source'):
    for name in names:
        mini.observe(image,name,'runs-'+kind+'-'+slug(name),transform=track)

# Source update numbers are keyed to real P1 movement in matching-pair tests.
# Walking, rise and fall retain B-held movement like the small SMB3 bodies.
FRAMES={
    'BUB':(51,59,137,51,143,171,51),
    'BOB':(51,59,137,51,143,171,51),
    'KAMIKAZE MARIO':(30,51,52,88,56,56,30),
    'KARNOV':(31,51,55,63,143,143,31),
    'SUPERMAAA MARIO':(30,51,52,88,56,56,30),
}

def parts(name):
    row=read('runs-source-'+slug(name))
    assert row['candidate_SHA256']==mini.CHILD and row['name']==name
    return {r[0]:[tuple(map(int,p.split('/'))) for p in r[-1].split('|')[0].split(',')] for r in row['checks']['motion']}

def poses(image,*args,**kwargs):
    from coop_multibody_sources import Atlas
    atlas=Atlas(image)
    reference=prior(image,*args,**kwargs)
    for name,times in FRAMES.items():
        profile=reference['profiles'][name]
        rows=parts(name)
        frames={}
        for state,n in zip(STATES,times):
            pieces=rows[n]
            if name in ('BUB','BOB'):
                pieces=sorted(pieces,key=lambda p:-p[4])
                assert len(pieces)==2 and all(p[0]==441 and p[2]==64 for p in pieces)
            elif name=='SUPERMAAA MARIO':
                # Use the native eleven-pixel torso spacing on every pose.
                # The common partner renderer has no separate extension timer.
                assert len(pieces)==5 and pieces[-1][1]==0
                pieces=[(p,t,a,dy,x) for (p,t,a,y,x),dy in zip(pieces,(0,0,11,11,4))]
            page=pieces[0][0]
            assert all(p[0]==page for p in pieces)
            data=bytearray((len(pieces)*4,))
            for _,t,a,y,x in pieces:
                data.extend((t,a,y&255,x&255))
            record=atlas.pack(data,[page]*8)
            assert record[0]+256*(record[1]>>6)==page
            frames[state,0]=record
            frames[state,1]=mirror(record)
        profile.update(frames=frames,animated=True,run_button=True,
                       scope='P1 movement tiles from matching controller inputs')
    return reference

prior=mini.poses
def worker(*args,**kwargs):
    with patch.object(mini,'poses',poses):
        return mini.worker(*args,tile_runs=True,**kwargs)

def compose(parent,raw):
    assert H(parent)==mini.CHILD
    old=mini.worker(raw,all_partners=True)
    new=worker(raw,all_partners=True)
    assert new['names']==old['names']
    assert {n for n in new['names'] if new['profiles'][n]!=old['profiles'][n]}==set(FRAMES)
    assert new['bytes']<=old['bytes']==2096
    packet=new['blob'].ljust(old['bytes'],b'\xea')
    out=bytearray(parent)
    for j,page in enumerate(PAGES[:3]):
        p=CHR+page*1024
        chunk=slice(1024*j,1024*(j+1))
        end=p+len(packet[chunk])
        assert out[p:end]==old['blob'][chunk]
        out[p:end]=packet[chunk]
    return bytes(out)

def build():
    return compose(mini.build(),walk.f.raw_input())

def pages(profile):
    return sorted({r[0]+256*(r[1]>>6) for r in profile['frames'].values()})

def openings(image,names):
    profiles=worker(image,all_partners=True)['profiles']
    for name in names:
        mini.observe(image,name,'runs-test-'+slug(name),transform=track,expected_pages=pages(profiles[name]))

CHILD='9df0d2cc5d89cd1677c3f5cc5f605d3e0d9547531f888435d4d4fac8c4efd75a'

def cpu(parent,image,raw):
    from coop_expanded_checks import check_mount
    assert H(parent)==mini.CHILD and H(image)==CHILD
    assert check_mount(image)==read('wall-gate')['bootstrap']
    with patch.object(walk.geometry.Original,'compile_worker',worker):
        r=walk.geometry.Original.check(raw,all_partners=True,palette_map=(1,1,1,1))
    data=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    module=worker(raw,all_partners=True)
    assert r['cases']==26460 and r['bytes']==1965 and data[:1965]==module['blob']
    render=walk.f.render
    def standing(data,case,*args):
        return render(data,case,*args,body_height=int(case[0]=='RYGAR'))
    allowed={name:pages(module['profiles'][name]) for name in FRAMES}
    with patch.object(walk.f,'render',standing):
        sprites=walk.f.cases(parent,image,animated=FRAMES,changed_poses=allowed,parent_flashes=True)
    assert sprites['cases']==3060 and sprites['low_sp']>=192
    return dict(sprites=sprites,rendered=r['cases'],prefix=r['bytes'],pages=allowed)

def native(image):
    assert H(image)==CHILD
    openings(image,FRAMES)
    mini.aim.rapid.base.rygar(image,'runs')
    w=walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='runs')
    w.wall.partners(builder=lambda:image,digest=CHILD,receipt='coop-runs-opening.json')

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=mini.build()
    raw=walk.f.raw_input()
    image=compose(parent,raw)
    assert H(parent)==read('tiny-gate')['candidate_SHA256']
    proof=cpu(parent,image,raw)
    profiles=worker(raw,all_partners=True)['profiles']
    proof['poses']={}
    for name in FRAMES:
        row=read('runs-test-'+slug(name))
        assert row['candidate_SHA256']==CHILD and row['name']==name
        q=row['checks']
        assert q['readback']==6144 and q['cookie']==165 and q['bodyChecks']>=75
        assert set(map(int,q['pages']))==set(proof['pages'][name])
        assert q['origin'][1]==q['landing'][1]>q['jump'][1]
        def key(state):
            record=profiles[name]['frames'][state,0]
            return record[0]+256*(record[1]>>6),tuple(t&62 for t in record[2::3])
        actual={(r[4],tuple(map(int,r[5].split('|')[1].split(',')))) for r in q['motion']}
        assert {key('idle'),key('rise'),key('fall')}<=actual<={key(s) for s in STATES}
        assert len(actual)>=4
        proof['poses'][name]=len(actual)
    for pose in ('standing','duck'):
        row=read('rygar-runs-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-tiny-'+pose)['trace'] and len(row['trace'])==147
    stage=read('runs-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('runs-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof.update(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
                 scope='Five matching pair openings. P1 base movement tiles with shared P2 timing and palette, fixed Supermaaa torso. No ability parity or hardware test. Brothers through 1-1, Leo/Rygar standing and low attacks.')
    (QA/'coop-runs-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    proof=read('runs-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==mini.CHILD and proof['rendered']==26460
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (mini.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
