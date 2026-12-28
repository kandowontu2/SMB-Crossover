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
    assert len(report['duplicate_picks'])==46 and report['accepted']==4692
    report['P2_form_cases']=check_forms(image,True)
    report['swim_cases']=check_swimming(image)
    assert report['P2_form_cases']==3312 and report['swim_cases']==540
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
        assert audit.N.H(target.read_bytes()) in (digest,'899f7ff5b7bcfd43ad4daf6b7dc91191ba53c82265b8e511dac13d74714a3f59')
    target.write_bytes(image)
    assert target.read_bytes()==image
    Path('docs/qa/coop-partner-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(target,digest)

if __name__=='__main__':
    run()
