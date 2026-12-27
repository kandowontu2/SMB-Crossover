"""Account for every compiled lead with both standard partners in Mesen."""
import json
from pathlib import Path

from coop_guests import FOURTH,LAND,MORE,NAMES,ROW2,SPECIAL,VEHICLES

GROUPS={
    'guests':NAMES,'expanded':MORE,'special':SPECIAL,'vehicles':VEHICLES,
    'land':LAND,'mushroom':('TOAD','PEACH'),'row2':ROW2,'roll':('ROLL',),
    'smb3':('SMB3 MARIO','SMB3 LUIGI','SMB3 TOAD','SMB3 PEACH'),
    **{f'fourth-{n}':group for n,group in enumerate(FOURTH)}
}

def receipt(group,luigi):
    suffix='-luigi' if luigi else '-mario' if group.startswith('fourth-') else ''
    return Path('docs/qa',f'coop-{group}{suffix}.json')

def covers(path,digest,group):
    if not path.is_file():return False
    data=json.loads(path.read_text())
    flag='guest_checks_passed' if group in GROUPS else 'dual_checks_passed'
    return (data.get('candidate_SHA256')==digest and data.get('passed')
            and data.get(flag) and set(data['rows'])==set(GROUPS.get(group,('MARIO','LUIGI'))))

def run_missing(luigi):
    from coop_private_probe import run
    from coop_alias_checks import M,K,N
    digest=N.H(M.compose(K.probe(N.Lives.T.B.ROM.read_bytes())))
    for group,names in GROUPS.items():
        path=receipt(group,luigi)
        if covers(path,digest,group):continue
        print('Starting',path,flush=True)
        run(guests=names,luigi=luigi)
        assert covers(path,digest,group),path
    if not covers(receipt('mirror',False),digest,'mirror'):run(mirror=True)

def verify(digest,roster):
    seen=set()
    for luigi in (False,True):
        for group,names in GROUPS.items():
            path=receipt(group,luigi)
            assert covers(path,digest,group),path
            for name,row in json.loads(path.read_text())['rows'].items():
                assert row['passed'] and row['canonical_menu_lives_stage_names'],name
                q=row['receipt']['qm']
                raw,proto,rogue,lance,slot=q['expectedP1']
                assert slot==roster[name]['slot'],name
                if name=='GETSU FUMA':raw=42
                owner=255 if slot==0 or name=='SMB1 BOWSER' else raw
                if name=='ROGUE DAWN':owner=130
                if name=='MINI MARIO':owner=41
                assert q['guest']==[raw,proto,rogue,lance,owner,8*luigi,194],name
                assert q['present']>=150 and q['lastSample']>=250,name
                assert q['p1moved'] and q['airborne'][0]<q['landed'][0] and q['opposed'],name
                assert (name,luigi) not in seen,name
                seen.add((name,luigi))
    for group in ('private-probe','mirror'):
        path=receipt(group,False)
        assert covers(path,digest,group),path
        for name,row in json.loads(path.read_text())['rows'].items():
            assert row['passed']
            q=row['receipt']['qm']
            lead=8 if name=='LUIGI' else 0
            partner=lead if group=='mirror' else 8-lead
            assert q['phaseNow']==[194,partner,lead,lead//8]
            assert bytes.fromhex(q['dual']['130'])[3:5]==bytes([1,2])
            seen.add((name,partner==8))
    required={(name,luigi) for name in roster for luigi in (False,True)}
    assert seen==required,seen^required
    return len(seen)

if __name__=='__main__':
    import coop_alias_checks as audit
    from roster_madeline_1226 import roster
    base=audit.N.Lives.T.B.ROM.read_bytes()
    image=audit.M.compose(audit.K.probe(base))
    assert image==Path('build/coop-local/SMB-Crossover-2P-MMC5.nes').read_bytes()
    print(verify(audit.N.H(image),roster(audit.C.source_parent(base))))
