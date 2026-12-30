"""Read paired body tiles from the live co-op renderer during controller play."""
from unittest.mock import patch
import json
import coop_bass_aim as aim
from coop_bass_aim import H,walk,g
from coop_machine_pair import compact,CHR,PAGES,START,QA
from coop_expanded_gate import read

def observe(image,name,receipt,mirror=True,held=False,*,transform=None,expected_pages=None,lead=None):
    import coop_private_probe as probe
    import coop_quick_isolation as quick
    import coop_expansion_native as n
    route=n.route
    def track(*args):
        text=route(*args)
        if held:text=text.replace('right=n>=70','b=n>=69 and n<104,right=n>=70')
        marker='qm.bodyChecks=(qm.bodyChecks or 0)+1'
        assert marker in text
        if transform:return transform(text,marker)
        return text.replace(marker,marker+"""
   local p1,p2={},{}
   for j=0x200,0x2fc,4 do
    local y,t,attr,x=r(j),r(j+1),r(j+2),r(j+3)
    if y<224 and y>32 then
     if t&193==193 then
      table.insert(p2,t&62)
     else
      table.insert(p1,t..'/'..attr..'/'..x)
     end
    end
   end
   qm.motion=qm.motion or {}
   local key=table.concat(p1,',')..'|'..table.concat(p2,',')
   if key~=qm.lastKey then
    table.insert(qm.motion,{update,r(0xdc),r(0xdd),r(0x9f),r(0x5d9f),key})
    qm.lastKey=key
   end
""")
    isolate=quick.apply
    def extend(parent,meta):
        _,info=isolate(parent,meta)
        if expected_pages:
            info=dict(info,pages={**info['pages'],name:expected_pages})
        return image,dict(info,candidate_SHA256=H(image))
    run=probe.native.verify_game
    def separate(candidate,**kw):
        assert H(candidate)==H(image)
        kw['receipt_name']='coop-'+receipt+'.json'
        return run(candidate,**kw)
    with patch.object(quick,'apply',extend),patch.object(n,'route',track),patch.object(probe.native,'verify_game',separate):
        q=probe.run(expansion=name,fleet='quick',mirror=mirror,expanded_lead=lead)
    assert q['candidate']==H(image)
    checks={k:q[k] for k in ('script','emulator','readback','cookie','pages','origin','jump','landing','bodyChecks','motion') if k in q}
    print(name,len(checks['motion']),flush=True)
    (QA/('coop-'+receipt+'.json')).write_text(json.dumps(dict(candidate_SHA256=H(image),name=name,checks=checks),indent=1)+'\n')

previous=walk.poses

def poses(image,*args,**kwargs):
    from coop_multibody_sources import STATES,mirror
    result=previous(image,*args,**kwargs)
    profile=result['profiles']['MINI MARIO']
    idle=profile['frames']['idle',0]
    assert idle==bytes.fromhex('c8c1000004')
    frames={}
    for state,tile in zip(STATES,(1,7,5,3,11,11,1)):
        record=idle[:2]+bytes([tile&62])+idle[3:]
        frames[state,0]=record
        frames[state,1]=mirror(record)
    profile.update(frames=frames,animated=True,run_button=True,
                   scope='Small form movement and jump from matching Mini opening')
    return result

def worker(*args,**kwargs):
    with patch.object(walk,'poses',poses):
        return compact(*args,short_scan=True,**kwargs)

def compose(parent,raw):
    assert H(parent)==aim.CHILD
    old=compact(raw,all_partners=True)
    new=worker(raw,all_partners=True)
    assert new['names']==old['names']
    assert [name for name in new['names'] if new['profiles'][name]!=old['profiles'][name]]==['MINI MARIO']
    assert new['bytes']<=old['bytes']==START-0xa000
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
    return compose(aim.build(),walk.f.raw_input())

CHILD='dcd2a9ab832450722c0533965a70c42cb6a71323cb387f251603e868e0830939'

def native(image):
    assert H(image)==CHILD
    observe(image,'MINI MARIO','mini-twins')
    observe(image,'MINI MARIO','mini-held',False,True)
    aim.rapid.base.rygar(image,'tiny')
    w=walk.f.star.base.pair.warp.pipe
    w.pole.native('stage',builder=lambda:image,prefix='tiny')
    w.wall.partners(builder=lambda:image,digest=CHILD,receipt='coop-tiny-opening.json')

def cpu(parent,image,raw):
    from coop_expanded_checks import check_mount
    assert H(parent)==aim.CHILD and H(image)==CHILD
    assert check_mount(image)==read('wall-gate')['bootstrap']
    with patch.object(walk.geometry.Original,'compile_worker',worker):
        r=walk.geometry.Original.check(raw,all_partners=True,palette_map=(1,1,1,1))
    assert r['cases']==25110 and r['bytes']==2096
    data=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    assert data[:2096]==worker(raw,all_partners=True)['blob']
    render=walk.f.render
    def standing(data,case,*args):
        return render(data,case,*args,body_height=int(case[0]=='RYGAR'))
    with patch.object(walk.f,'render',standing):
        sprites=walk.f.cases(parent,image,animated=('MINI MARIO',),parent_flashes=True)
    assert sprites['cases']==3060 and sprites['low_sp']>=192
    return dict(sprites=sprites,rendered=r['cases'],prefix=r['bytes'])

def qualify():
    from coop_edn8_pair import PIN
    parent=aim.build()
    raw=walk.f.raw_input()
    image=compose(parent,raw)
    assert read('seven-gate')['candidate_SHA256']==H(parent)
    proof=cpu(parent,image,raw)
    prior=read('mini-source')
    assert prior['candidate_SHA256']==H(parent) and prior['name']=='MINI MARIO'
    frames=set()
    for row in prior['checks']['motion']:
        left,right=row[5].split('|')
        assert right=='0'
        frames.add(int(left.split('/')[0])&62)
    assert frames=={0,2,4,6,10}
    for kind in ('twins','held'):
        run=read('mini-'+kind)
        assert run['candidate_SHA256']==CHILD and run['name']=='MINI MARIO'
        q=run['checks']
        assert q['pages']=={'968':True} and q['readback']==6144 and q['bodyChecks']>=150
        assert q['origin'][1]==q['landing'][1]>q['jump'][1]
        seen={int(r[5].split('|')[1]) for r in q['motion']}
        assert seen==frames
        assert any(r[4]>=128 and r[5].endswith('|10') for r in q['motion'])
        if kind=='held':
            assert {2,4,10}<={int(r[5].split('|')[1]) for r in q['motion'] if r[2]&64}
        proof[kind]=dict(tiles=sorted(seen),checks=q['bodyChecks'])
    for pose in ('standing','duck'):
        row=read('rygar-tiny-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-seven-'+pose)['trace'] and len(row['trace'])==147
    stage=read('tiny-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('tiny-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof.update(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
                 scope='P2 Mini uses the five base tiles observed on P1. Shared animation timing, movement and shot handling. Matching Mini and Mario/Mini openings, Leo/Rygar, brothers through 1-1 and three matching openings. No hardware test.')
    (QA/'coop-tiny-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(proof)

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    proof=read('tiny-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==aim.CHILD and proof['rendered']==25110
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (aim.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
