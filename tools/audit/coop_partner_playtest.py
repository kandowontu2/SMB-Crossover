"""Private partner milestone. Only the new routes are qualified here."""
import json
from pathlib import Path
from coop_local_playtest import audit, read
from coop_menu_matrix import check
from coop_private_probe import check_forms, check_swimming
from roster_madeline_1226 import roster

PREVIOUS='8e658df4703798e7e8da65054909fa94998c96b2aa96d43c855f7a2c7e42f720'


def check_extension(base,image,report):
    from coop_partner_extension import install
    from coop_pose_checks import check as compare
    from coop_shared_pose import check as scan
    from coop_kirby_partner import check as kirby
    from coop_kirby_native import check as check_kirby
    from coop_stage import check as check_stage
    from coop_contact_checks import check_direct,check_native_poses
    old=audit.M.compose(audit.K.probe(base),expanded=False)
    assert audit.N.H(old)==PREVIOUS
    copy=bytearray(old)
    patch=install(copy)
    assert copy==image and patch['candidate_SHA256']==report['candidate_SHA256']
    for part in (patch,patch['kirby'],patch['shared']):
        for record in reversed(part['journal']):
            at=record['offset']
            before,after=map(bytes.fromhex,(record['before'],record['after']))
            assert len(before)==len(after) and copy[at:at+len(after)]==after
            copy[at:at+len(before)]=before
    assert copy==old
    report['sprite_repack']=dict(reference=PREVIOUS,round_trip=True,
        unchanged_header_and_CHR=image[:16]==old[:16] and image[1048592:]==old[1048592:],
        original_record_checks=check_direct(old)+check_native_poses(old),
        released=patch['shared']['released'],reader=scan(),callers=compare(old,expanded=True),
        kirby=kirby(image))
    details=report['sprite_repack']
    assert details['unchanged_header_and_CHR'] and details['original_record_checks']==756
    assert details['callers']['candidate_SHA256']==report['candidate_SHA256']
    assert details['reader']['cases']==3600 and details['callers']['cases']==1143
    assert details['kirby']['cases']==504
    checks={}
    for key in ('pit-pair','cd-pair','js-pair','p2-nana','p2-leo','p2-imajin','p2-s2peach',
                'p2-bill','p2-mega','p2-proto','p2-kirby','kirby-pair','stage-kirby'):
        data=read(key)
        assert data['passed'] and data['candidate_SHA256']==report['candidate_SHA256'],key
        assert len(data['rows'])==2 and all(row['passed'] for row in data['rows'].values()),key
        filename='coop-'+key+'.json'
        if key in ('p2-kirby','kirby-pair'):
            check_kirby(data,'kirbypair' if key=='kirby-pair' else 'kirby',filename)
        elif key=='stage-kirby':
            check_stage(data,False,filename,partner='kirby')
        else:
            mode={'pit-pair':'pitpair','cd-pair':'cdpair','js-pair':'jspair'}.get(key,key[3:])
            from coop_mega_probe import check as opening
            if mode=='nana':from coop_ice_native import check_opening as opening
            if mode=='leo':from coop_turtles import check_opening as opening
            if mode in ('imajin','s2peach'):from coop_smb2 import check_opening as opening
            opening(data,mode,filename)
        checks[key]=list(data['rows'])
    report['renderer_native_tests']=checks


def qualify_ground():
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
    assert len(report['duplicate_picks'])==47 and report['accepted']==4794
    report['P2_form_cases']=check_forms(image,True)
    report['swim_cases']=check_swimming(image)
    assert report['P2_form_cases']==5076 and report['swim_cases']==552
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
    check_extension(base,image,report)
    report['native_scope']='Kirby, Celeste Mario and Madeline duplicate openings and 1-1 as P2 with each brother. Shared P2 movement. Special abilities unqualified. Selected reader regressions only. No full pairwise gameplay or physical console claim.'
    return image,report


def run():
    from coop_flight_gate import qualify
    parent,ground=qualify_ground()
    image,report=qualify(parent,ground)
    digest=report['candidate_SHA256']
    target=Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes')
    assert not target.is_symlink() and target.resolve().parent==Path.cwd()/'build'/'coop-physics'
    if target.exists():
        assert audit.N.H(target.read_bytes()) in (digest,report['parent_SHA256'],PREVIOUS)
    target.write_bytes(image)
    assert target.read_bytes()==image
    Path('docs/qa/coop-partner-gate.json').write_text(json.dumps(ground,indent=2)+'\n')
    Path('docs/qa/coop-flight-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(target,digest)

if __name__=='__main__':
    run()
