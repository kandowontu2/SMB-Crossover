"""Focused private land-physics build. Full roster gate remains separate."""
from pathlib import Path
from coop_local_playtest import audit, read
from coop_land_native import check
from coop_menu_matrix import check as menu
from roster_madeline_1226 import roster


def run():
    base=audit.N.Lives.T.B.ROM.read_bytes()
    image=audit.M.compose(audit.K.probe(base))
    digest=audit.N.H(image)
    proof=read('alias-scope')
    assert audit.N.H(base)==proof['parent'] and digest==proof['candidate']
    matrix=menu(image,roster(audit.C.source_parent(base)))
    assert len(matrix['partners'])==44
    def verified(key):
        data=read(key)
        assert data['passed'] and data['candidate_SHA256']==digest,key
        return data
    from coop_sky import check_partners
    from coop_nmi import verify
    from coop_guests import VEHICLES
    from coop_lift_checks import check as lifts
    assert lifts(image)==774
    from coop_lift_checks import fixture as lift_fixture, verify as verify_lift
    from coop_active_lifts import check as active_lifts
    assert active_lifts(image)==3096
    for mode in ('carry','pairlift','rightlift','droplift'):
        result=read(mode)
        test_image=lift_fixture(image,mode)
        assert len(test_image)==len(image) and result['candidate_SHA256']==audit.N.H(test_image)
        verify_lift(result,mode)
    assert check_partners(image)==258
    print(verify(base,image))
    sky=verified('sky')
    assert set(sky['rows'])==set(VEHICLES+('KIRBY',))
    for row in sky['rows'].values():
        route=row['receipt']['qm']['route']
        assert min(p[3] for p in route)==0 and route[-1][3]>=40
        assert all(p[4:]==[1,8] for p in route)
    areas=bytes.fromhex('25 29 c0 26 60 28 29 01 27 62')
    assert image.count(areas)==1
    fixture=audit.N.H(image.replace(areas,areas[2:3]+areas[1:]))
    for key,names in [('warp',('KIRBY',)),('warp-ships',VEHICLES)]:
        warp=read(key)
        assert warp['passed'] and warp['candidate_SHA256']==fixture and set(warp['rows'])==set(names)
        for row in warp['rows'].values():
            q=row['receipt']['qm']
            riding=[p for p in q['lifts'] if p[4]==38 and p[5]==2476
                    and p[5]-12<=p[2]<p[5]+46 and abs(p[3]+16-p[6])<=1]
            assert any(b[0]-a[0]>=10 and a[3]>b[3] for a in riding for b in riding)
            assert any(2576<=p[4]<2700 and p[5]==16 for p in q['route'])
            assert q['crossed']<q['warped'][0] and q['warped'][1]==1
            assert q['route'][-1][6:8]==[3,1]
            assert any(p[1]>2500 and p[2]==0 and p[8]==82 for p in q['route'])
    assert set(verified('camera-ships')['rows'])==set(VEHICLES)
    cursor=verified('cursor')
    assert cursor['cursor_passed'] and 'MR GIMMICK' in cursor['rows']
    for mode in ('native','walk'):
        check(verified('physics-'+mode),None,mode)
    assert len(verified('solo-native')['rows'])==14
    assert verified('alias-sound')['receipt']['deferred_music']['wrap']==73
    assert verified('private-probe')['synthetic_swim_checks']==516
    for key in ('camera','camera-reverse','mirror','p2-toad','p2-peach','p2-tank','p2-sunny'):
        assert set(verified(key)['rows'])=={'MARIO','LUIGI'}
        if key=='p2-tank':
            for row in verified(key)['rows'].values():
                q=row['receipt']['qm']
                assert q['tankDual'] and len(q['pose'])==121 and q['pages']=={'14':True}
    for key in ('stage','mirror-stage','stage-toad','stage-peach','stage-tank','stage-sunny'):
        rows=verified(key)['rows']
        for lead,owner in [('MARIO',0),('LUIGI',8)]:
            q=rows[lead]['receipt']['qm']
            other={'stage':8-owner,'mirror-stage':owner,'stage-toad':10,
                   'stage-peach':12,'stage-tank':14,'stage-sunny':16}[key]
            if key=='stage-tank':
                assert q['tankAtlas']==32 and q['returnPages']=={'14':True}
            assert q['pole']<q['finished'] and q['reentry']==[owner,other,owner//8]
            assert q['route'][-1][5:10]==[8,1,194,other,194]
    target=Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes')
    assert not target.is_symlink() and target.resolve().parent==Path.cwd()/'build'/'coop-physics'
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(image)
    assert target.read_bytes()==image
    print(target.resolve(),digest)


if __name__=='__main__':
    run()
