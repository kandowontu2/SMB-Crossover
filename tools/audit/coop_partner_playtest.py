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
    import coop_rejoin as lives
    report['reserve_accounting']=lives.check(image)
    report['rejoin_paths']=lives.check_worker(image)
    assert report['rejoin_paths']==180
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
    life=read('extra-life')
    seed=bytes.fromhex('a9 00 2c a9 02 2c a9 03')
    assert image.count(seed)==1
    assert life['candidate_SHA256']==audit.N.H(image.replace(seed,b'\xa9\x03'+seed[2:]))
    assert life['passed'] and set(life['rows'])=={'MARIO','LUIGI'}
    for row in life['rows'].values():
        q=row['receipt']['qm']
        start=q['changedItem'][2]
        assert [x[1] for x in q['lifeEvents']]==[start,start+1]
        assert q['award'][2]==0 and q['award'][0]<q['lifeEvents'][1][0]
    report['pickup_scope']='Natural growth and brick break in both brother orders. 1-Up block fixture tested with the same P2 code.'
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
        assert audit.N.H(target.read_bytes()) in (digest,'2cf4be6e5c3db22dabf0a01fbdfcc5c906d229c07d10f7275716012e64c5e49f')
    target.write_bytes(image)
    assert target.read_bytes()==image
    Path('docs/qa/coop-partner-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(target,digest)

if __name__=='__main__':
    run()
