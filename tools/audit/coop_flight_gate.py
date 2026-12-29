"""Retest flight without attributing parent-only results to the child."""
from coop_local_playtest import audit, read
from coop_menu_matrix import check
from coop_private_probe import check_forms, check_swimming
from roster_madeline_1226 import roster


def qualify(parent,ground):
    import coop_kirby_flight as flight
    import coop_kirby_native as native
    import coop_rejoin as lives
    from coop_cursor import verify as cursor
    from coop_stage import check as stage
    work=bytearray(parent)
    patch=flight.install(work)
    image=bytes(work)
    digest=audit.N.H(image)
    assert patch['candidate_SHA256']==digest
    assert patch['parent_SHA256']==ground['candidate_SHA256']==audit.N.H(parent)
    for record in reversed(patch['journal']):
        pos=record['offset']
        old,new=map(bytes.fromhex,(record['before'],record['after']))
        assert len(old)==len(new) and work[pos:pos+len(new)]==new
        work[pos:pos+len(old)]=old
    assert work==parent
    original=audit.N.Lives.T.B.ROM.read_bytes()
    report=check(image,roster(audit.C.source_parent(original)))
    assert report==check(image,roster(audit.C.source_parent(original)),pending_status=True)
    assert report['accepted']==4794 and len(report['duplicate_picks'])==47
    report.update(parent_SHA256=patch['parent_SHA256'],round_trip=True,
                  parent_gate='coop-partner-gate.json',flight=flight.check(image),
                  rejoin_paths=lives.check_worker(image),swim_cases=check_swimming(image),
                  P2_form_cases=check_forms(image,True),native={})
    for key in ('rejoin_paths','swim_cases','P2_form_cases'):
        assert report[key]==ground[key]
    assert report['flight']['motion_cases']==2208 and report['flight']['ceiling_y']==160
    for key in ('up-p2-kirby','up-kirby-pair','flight-p2-kirby','flight-kirby-pair',
                'flight-lead-loss','flight-rejoin','flight-stage-kirby','flight-cursor'):
        data=read(key)
        filename='coop-'+key+'.json'
        assert data['passed'] and data['candidate_SHA256']==digest,filename
        assert all(row['passed'] and row['receipt']['ROM_SHA256']==digest
                   for row in data['rows'].values()),filename
        if key=='flight-cursor':
            assert list(data['rows'])==['MR GIMMICK']
            cursor(data,filename)
        elif key=='flight-stage-kirby':
            stage(data,False,filename,partner='kirby')
        elif key in ('flight-lead-loss','flight-rejoin'):
            assert set(data['rows'])=={'MARIO','LUIGI'}
            lives.verify(data,filename,lead=key=='flight-lead-loss')
        else:
            validate=native.check_flight if key.startswith('up-') else native.check
            validate(data,'kirbypair' if key.endswith('-pair') else 'kirby',filename)
        report['native'][filename]=list(data['rows'])
    alias=read('alias-scope')
    assert alias['candidate']==digest and len(alias['single'])==14
    for key in ('alias-sound','solo-native'):
        data=read(key)
        assert data['passed'] and data['candidate_SHA256']==digest
    report['solo_regressions']=alias['single']
    report['sound_test_rows']=read('alias-sound')['receipt']['deferred_music']['wrap']
    report['native_scope']=('P2 Up flight and release with Mario, Luigi, Kirby and Meta Knight leading, '
        '1-1 as Kirby with both brothers leading, complete P2 cursor tour, protected rejoin in both '
        'brother orders, selected solo starts and sound menu wrap. The ceiling collision check is simulated. '
        'No inhale, copy abilities, full pairwise gameplay or hardware qualification.')
    return image,report
