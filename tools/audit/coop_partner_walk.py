"""Private co-op SMB3 small-body animation in the existing RAM12 prefix."""
import json
from unittest.mock import patch
import coop_star_flash as f
from coop_star_flash import geometry,H,QA,CHR,PAGES
from coop_multibody_sources import Atlas,STATES,mirror

FAMILY={'SMB3 MARIO':539,'SMB3 LUIGI':539,'SMB3 PEACH':1009,'SMB3 TOAD':984}

original=geometry.REFERENCE_COMPILE

def poses(image,*args,**kwargs):
    reference=original(image,*args,**kwargs)
    profiles=reference['profiles']
    atlas=Atlas(image)
    for name,page in FAMILY.items():
        profile=profiles[name]
        frames={}
        bindings=[]
        for state,i in zip(STATES,(62,63,62,63,64,64,62)):
            pose,binding=atlas.bind('src/smb3_mario_art.inc',f'M3Frame{i:02X}Right',[page])
            assert binding['exact_PRG_record'] and len(pose)==8
            # Match the menu's right-column-first draw order.
            pose=pose[:2]+pose[5:]+pose[2:5]
            frames[state,0]=pose
            frames[state,1]=mirror(pose)
            bindings.append(binding)
        assert frames['idle',0]==profile['frames']['idle',0]
        assert len(set(frames.values()))==6
        profile.update(frames=frames,animated=True,run_button=True,bindings=bindings,
                       scope='Small idle, walk, jump and fall. B preserves movement.')
    return reference

def compact(*args,**kwargs):
    with patch.object(geometry,'REFERENCE_COMPILE',poses):
        return f.compact(*args,relative=True,**kwargs)

def compose(parent,raw):
    assert H(parent)==f.CHILD
    old=f.compact(raw,all_partners=True)
    new=compact(raw,all_partners=True)
    assert new['names']==old['names']
    for name in set(old['names'])-FAMILY.keys():
        assert old['profiles'][name]==new['profiles'][name]
    assert new['bytes']<=old['bytes']==0x8b7
    packet=new['blob'].ljust(old['bytes'],b'\xea')
    image=bytearray(parent)
    for i,p in enumerate(PAGES[:3]):
        pos=CHR+p*1024
        chunk=slice(i*1024,(i+1)*1024)
        end=pos+len(packet[chunk])
        assert image[pos:end]==old['blob'][chunk]
        image[pos:end]=packet[chunk]
    return bytes(image)

def build():
    return compose(f.build(),f.raw_input())

CHILD='76597937d736308a6676121a2e387b44a99b90d211890afeb3da7ea3c26807d6'

def native(image,names=FAMILY,held=False):
    import coop_private_probe as probe
    import coop_quick_isolation as quick
    import coop_expansion_native as n
    assert H(image)==CHILD
    route=n.route
    def observe(*args):
        text=route(*args)
        if held:
            assert 'right=n>=70' in text
            text=text.replace('right=n>=70','b=n>=69 and n<104,right=n>=70')
        marker='qm.bodyChecks=(qm.bodyChecks or 0)+1'
        assert marker in text
        return text.replace(marker,marker+"""
   local tiles={}
   for j=0x210,0x2fc,4 do
    if r(j)<240 and r(j+1)&193==193 then tiles[#tiles+1]=r(j+1)&62 end
   end
   qm.poses=qm.poses or {}
   local key=table.concat(tiles,',')
   qm.poses[key]=(qm.poses[key] or 0)+1
   if r(0xdd)&64~=0 then
    qm.held=qm.held or {}
    qm.held[key]=(qm.held[key] or 0)+1
   end
""")
    isolate=quick.apply
    def extend(parent,meta):
        _,info=isolate(parent,meta)
        return image,dict(info,candidate_SHA256=CHILD)
    results={}
    with patch.object(quick,'apply',extend),patch.object(n,'route',observe):
        for name in names:
            receipt='coop-walk-'+('held-' if held else '')+name.split()[-1].lower()+'.json'
            run=probe.native.verify_game
            def separate(candidate,**kw):
                assert H(candidate)==CHILD
                kw['receipt_name']=receipt
                return run(candidate,**kw)
            with patch.object(probe.native,'verify_game',separate):
                q=probe.run(expansion=name,fleet='quick',mirror=False)
            assert q['candidate']==CHILD
            print(name,q.get('poses'),q.get('held'))
            results[name]={k:q[k] for k in ('script','emulator','readback','cookie','pages','origin','jump',
                'landing','bodyChecks','poses','held') if k in q}
            (QA/receipt).write_text(json.dumps(dict(candidate_SHA256=CHILD,name=name,checks=results[name]),indent=1)+'\n')

def validate():
    from coop_expanded_checks import check_mount
    from coop_expanded_gate import read
    from coop_edn8_pair import PIN
    parent=f.build()
    raw=f.raw_input()
    image=compose(parent,raw)
    assert H(image)==CHILD and H(parent)==read('flash-gate')['candidate_SHA256']
    assert check_mount(image)==read('wall-gate')['bootstrap']
    with patch.object(geometry,'compile_worker',compact):
        renderer=geometry.check(raw,all_partners=True)
    packet=b''.join(image[CHR+p*1024:CHR+(p+1)*1024] for p in PAGES)
    assert renderer['cases']==24840 and H(packet[:renderer['bytes']])==renderer['compact_SHA256']
    checks=f.cases(parent,image,animated=FAMILY)
    assert checks['cases']==3060 and checks['low_sp']>=192
    proof=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),private_only=True,mapper_SHA256=PIN,
               assembled=checks,renderer=renderer['cases'],prefix=renderer['bytes'])
    print(proof)
    return proof

def qualify():
    from coop_expanded_gate import read
    proof=validate()
    leo=read('rygar-walk-leo')
    assert leo['passed'] and leo['candidate_SHA256']==CHILD
    assert leo['trace']==read('rygar-reach-base')['trace'] and len(leo['trace'])==147
    proof['leo_rygar_samples']=len(leo['trace'])
    stage=read('walk-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    opening=read('walk-opening')
    assert opening['candidate_SHA256']==CHILD and set(opening['rows'])=={'QUICK MAN','VIC VIPER','DONKEY KONG'}
    proof['poses']={}
    for name,page in FAMILY.items():
        for kind in ('','held-'):
            row=read('walk-'+kind+name.split()[-1].lower())
            assert row['candidate_SHA256']==CHILD and row['name']==name
            data=row['checks']
            assert data['pages']=={str(page):True} and data['readback']==6144
            assert data['origin'][1]==data['landing'][1]>data['jump'][1]
            assert set(data['poses'])=={'0,2','4,6','24,26'}
            if kind:assert {'0,2','24,26'}<=data['held'].keys()
            proof['poses'][kind+name]=data['held' if kind else 'poses']
    proof.update(scope='Small P2 bodies in 1-1 openings. Stage transitions with brothers. No hardware test.')
    (QA/'coop-walk-gate.json').write_text(json.dumps(proof,indent=2)+'\n')

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import read,TARGET
    proof=read('walk-gate')
    assert proof['private_only'] and proof['candidate_SHA256']==CHILD
    assert proof['parent_SHA256']==f.CHILD and len(proof['poses'])==8
    assert proof['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    image=build()
    assert H(image)==CHILD and H(TARGET.read_bytes()) in (f.CHILD,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
