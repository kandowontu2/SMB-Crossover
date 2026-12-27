"""Materialize only the locally tested two-player image in the bounded playtest folder."""
import json
from pathlib import Path
import coop_alias_checks as audit


def read(name):
    return json.loads(Path('docs/qa',f'coop-{name}.json').read_text())


def run():
    base=audit.N.Lives.T.B.ROM.read_bytes()
    proof=read('alias-scope')
    assert audit.N.H(base)==proof['parent']
    image=audit.M.compose(audit.K.probe(base))
    digest=audit.N.H(image)
    assert digest==proof['candidate']
    assert proof['native_pose_checks']==252
    from coop_contact_checks import check_disc,check
    assert check_disc(image)==396 and check(image)['trajectories']==144
    for name in ('private-probe','stage','stage-gbpit','stage-rygar','pit-pair',
                 'p2-rygar','p2-proto','p2-samus','contra-pair','solo-native','alias-sound'):
        result=read(name)
        assert result['passed'] and result['candidate_SHA256']==digest,name
        if name.startswith('stage'):
            assert set(result['rows'])=={'MARIO','LUIGI'}
            for row in result['rows'].values():
                q=row['receipt']['qm']
                assert q['pole']<q['finished'] and q['route'][-1][5:8]==[8,1,194]
                if name=='stage-gbpit':
                    assert q['reentryVariant']==1 and q['reentryWrites']>5
                if name=='stage-rygar':
                    assert q['reentry'][1]==137 and q['reentryWrites']>5
        if name.startswith('p2-') or name=='contra-pair':
            assert result['mega_checks_passed'] and len(result['rows'])==2
        if name=='pit-pair':
            assert result['mega_checks_passed'] and set(result['rows'])=={'PIT','GB PIT'}
        if name=='private-probe':
            assert result['dual_checks_passed'] and result['synthetic_rejoin_checks']==768
        if name=='solo-native':
            assert len(result['rows'])==12
        if name=='alias-sound':
            assert result['receipt']['deferred_music']['wrap']==73
    destination=Path('build/coop-local/SMB-Crossover-2P-MMC5.nes')
    destination.parent.mkdir(exist_ok=True)
    assert not destination.is_symlink() and destination.resolve().parent==Path.cwd()/'build'/'coop-local'
    destination.write_bytes(image)
    assert destination.read_bytes()==image
    print(destination.resolve(),digest)


if __name__=='__main__':
    run()
