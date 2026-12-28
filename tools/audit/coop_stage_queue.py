"""Resume one bounded batch of real controller runs on the current co-op image."""
from coop_local_playtest import STAGES, audit, read, stage_coverage
from coop_menu_matrix import PARTNERS


def current(route,digest):
    try:
        data=read(route)
    except FileNotFoundError:
        return False
    return (data.get('passed') and data.get('candidate_SHA256')==digest
            and data.get('scope','').startswith('Controller-only')
            and set(data.get('rows',{}))=={'MARIO','LUIGI'}
            and all(row['passed'] and row['receipt']['qm'].get('reentry')
                    for row in data['rows'].values()))


def arguments(route):
    if route=='stage':return {}
    if route=='mirror-stage':return dict(mirror=True)
    mode=route.removeprefix('stage-')
    if mode in ('link','z2','simon','toad','peach','tank','sunny','celeste','madeline'):
        return dict(alt=mode)
    return dict(mega=mode)


def resume(limit=0,skip=()):
    from coop_private_probe import run
    base=audit.N.Lives.T.B.ROM.read_bytes()
    digest=audit.N.H(audit.M.compose(audit.K.probe(base)))
    pending=[name for name in STAGES if not current(name,digest)]
    print(digest,len(STAGES)-len(pending),'of',len(STAGES),'routes. Pending:',pending,flush=True)
    if not pending:
        print(stage_coverage(digest,PARTNERS))
        return
    for route in [r for r in pending if r not in skip][:limit]:
        assert audit.N.Lives.T.B.ROM.read_bytes()==base
        print('Running',route,flush=True)
        run(stage=True,**arguments(route))
        assert current(route,digest),route


if __name__=='__main__':
    import sys
    resume(int(sys.argv[1]) if len(sys.argv)>1 else 0,sys.argv[2:])
