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
    assert len(matrix['partners'])==43
    def verified(key):
        data=read(key)
        assert data['passed'] and data['candidate_SHA256']==digest,key
        return data
    for mode in ('native','walk'):
        check(verified('physics-'+mode),None,mode)
    assert len(verified('solo-native')['rows'])==14
    assert verified('alias-sound')['receipt']['deferred_music']['wrap']==73
    assert verified('private-probe')['synthetic_swim_checks']==504
    for key in ('camera','camera-reverse','mirror','p2-toad','p2-peach','p2-sunny'):
        assert set(verified(key)['rows'])=={'MARIO','LUIGI'}
    for key in ('stage','mirror-stage','stage-toad','stage-peach','stage-sunny'):
        rows=verified(key)['rows']
        for lead,owner in [('MARIO',0),('LUIGI',8)]:
            q=rows[lead]['receipt']['qm']
            other={'stage':8-owner,'mirror-stage':owner,'stage-toad':10,
                   'stage-peach':12,'stage-sunny':16}[key]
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
