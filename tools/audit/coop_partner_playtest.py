"""Private partner milestone. Only the new routes are qualified here."""
import json
from pathlib import Path
from coop_local_playtest import audit, read
from coop_menu_matrix import check
from coop_private_probe import check_forms, check_swimming
from roster_madeline_1226 import roster

def run():
    base=audit.N.Lives.T.B.ROM.read_bytes()
    image=audit.M.compose(audit.K.probe(base))
    digest=audit.N.H(image)
    report=check(image,roster(audit.C.source_parent(base)))
    pending=check(image,roster(audit.C.source_parent(base)),pending_status=True)
    assert pending==report
    report['pending_status_checks']=2*pending['accepted']
    import coop_camera as camera
    report['camera_decisions']=camera.check_scroll(image)
    report['rescue_scroll']=camera.check_rescue_scroll(image)
    for key in ('camera','camera-reverse'):
        data=read(key)
        assert data['candidate_SHA256']==digest and data['passed'] and data.get('scope')
    from coop_partner_pose import compile_poses
    poses,split=compile_poses(image)
    assert set(poses).isdisjoint(split)
    assert set(poses)|set(split)==set(roster(audit.C.source_parent(base)))-set(report['partners'])
    report['uninstalled_preview_analysis']=dict(single_page=sorted(poses),multiple_pages=split,
        packed_bytes=sum(map(len,poses.values())),scope='Recorded menu poses only. No runtime partner or palette qualification.')
    import coop_rejoin as lives
    report['movement_allocation']=lives.allocation(base,image)
    report['reserve_accounting']=lives.check(image)
    report['rejoin_paths']=lives.check_worker(image)
    assert report['rejoin_paths']==188
    from coop_land_compact import measure
    report['movement_compaction']=measure()
    assert report['movement_compaction']['saved_bytes']==67
    compact=read('land-compact')
    assert compact['cases']==12000 and compact['compact_sha256']==report['movement_compaction']['compact_sha256']
    lift=read('droplift')
    from coop_lift_checks import fixture as lift_fixture
    assert lift['passed'] and lift['candidate_SHA256']==audit.N.H(lift_fixture(image,'droplift'))
    from coop_lift_checks import verify as verify_lift
    verify_lift(lift,'droplift')
    for key in ('borrow','lead-borrow','continue'):
        for suffix in ('','-mirror'):
            data=read(key+suffix)
            assert data['candidate_SHA256']==audit.N.H(lives.fixture(image,key)) and data['passed']
            assert set(data['rows'])=={'MARIO','LUIGI'}
            if key=='continue':lives.verify_continue(data,'coop-'+key+suffix+'.json')
            else:lives.verify_borrow(data,'coop-'+key+suffix+'.json',lead=key=='lead-borrow')
    for key in ('lead-loss','rejoin','wipe'):
        proof=read(key)
        assert proof['candidate_SHA256']==digest and proof['passed']
        assert set(proof['rows'])=={'MARIO','LUIGI'}
        if key=='wipe':lives.verify_wipe(proof,'coop-wipe.json')
        else:lives.verify(proof,'coop-'+key+'.json',lead=key=='lead-loss')
    from coop_motion_checks import check_bump
    report['block_arguments']=check_bump(image)
    assert report['block_arguments']==4096
    assert len(report['duplicate_picks'])==46 and report['accepted']==4692
    report['P2_form_cases']=check_forms(image,True)
    report['swim_cases']=check_swimming(image)
    assert report['P2_form_cases']==4968 and report['swim_cases']==540
    growth=read('natural')
    assert growth['candidate_SHA256']==digest and growth['natural_checks_passed']
    from coop_natural import check_life
    seed=bytes.fromhex('a9 00 2c a9 02 2c a9 03')
    assert image.count(seed)==1
    fixture=audit.N.H(image.replace(seed,b'\xa9\x03'+seed[2:]))
    for suffix in ('','-p1','-mirror','-p1-mirror'):
        life=read('extra-life'+suffix)
        assert life['candidate_SHA256']==fixture
        assert life['passed'] and set(life['rows'])=={'MARIO','LUIGI'}
        check_life(life,'coop-extra-life'+suffix+'.json')
    report['pickup_scope']='Natural growth and brick break in both brother orders. Each player collects the fixture 1-Up in all four brother pairings.'
    for key,name,ident in [('celeste','CELESTE MARIO',18),('madeline','MADELINE',20)]:
        for prefix in ('twins','p2','stage'):
            data=read(prefix+'-'+key)
            assert data['passed'] and data['candidate_SHA256']==digest
            assert set(data['rows'])==({name} if prefix=='twins' else {'MARIO','LUIGI'})
            for row in data['rows'].values():
                q=row['receipt']['qm']
                assert row['passed']
                if prefix=='stage':
                    assert q['pole']<q['finished'] and q['reentry'][1]==ident
                    assert q['returnPages']=={str(760-ident):True}
                else:
                    assert q['pages']=={str(760-ident):True}
                    assert len(q['pose'])==121 and all(p[0]==ident for p in q['pose'].values())
    report['native_scope']='Celeste Mario and Madeline duplicate openings and 1-1 as P2 with each brother. Shared P2 movement. Special abilities unqualified.'
    target=Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes')
    assert not target.is_symlink() and target.resolve().parent==Path.cwd()/'build'/'coop-physics'
    if target.exists():
        assert audit.N.H(target.read_bytes()) in (digest,'bef9f3878fd941b178f9bd6f78f7d79a0b1811409ee45d7dcc45bf8f39afa373')
    target.write_bytes(image)
    assert target.read_bytes()==image
    Path('docs/qa/coop-partner-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(target,digest)

if __name__=='__main__':
    run()
