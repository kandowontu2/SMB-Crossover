"""P2 item collection with an unmodified private ROM."""
from unittest.mock import patch
import json
from coop_expanded_gate import TARGET,QA
from coop_survivor_pipe import CHILD,H

def native(mirror=False,lead=False):
    import coop_natural as n
    import coop_private_probe as probe
    import coop_body_coins as body
    from coop_fleet_gate import compact
    image=TARGET.read_bytes()
    assert H(image)==CHILD
    original=probe.native.verify_game
    original_route=n.route
    def route(text):
        text=original_route(text)
        if lead:
            text=text.replace('px<309','px<421').replace('and x<421','and x<341')
        return text
    path=QA/('coop-live-growth'+('-p1' if lead else '')+('-mirror' if mirror else '')+'.json')
    def launch(base,**kw):
        assert H(base)==body.CHILD
        kw['receipt_name']=path.name
        return original(image,**kw)
    def check(result):
        assert result['passed'] and result['candidate_SHA256']==CHILD
        states={}
        for name,row in result['rows'].items():
            q=row['receipt']['qm']
            states[name]={k:q.get(k) for k in ('bumps','restores','pos','tiles')}
            print(name,q.get('bumps'),q.get('tiles'),q.get('pos',[])[-3:])
        compact(result)
        result['state']=states
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
    with patch.object(n,'route',route),patch.object(n,'check',check),patch.object(probe.native,'verify_game',launch):
        probe.run(natural=True,expansion=True,fleet='body',mirror=mirror)

def qualify():
    assert H(TARGET.read_bytes())==CHILD
    summary={}
    for lead in (False,True):
        for mirror in (False,True):
            path=QA/('coop-live-growth'+('-p1' if lead else '')+('-mirror' if mirror else '')+'.json')
            result=json.loads(path.read_text())
            assert result['passed'] and result['candidate_SHA256']==CHILD
            assert set(result['rows'])=={'MARIO','LUIGI'}
            for name,row in result['rows'].items():
                r=row['receipt']
                assert r['controller_only'] and r['passed'] and not r['script_RAM_writes']
                assert r['ROM_SHA256']==CHILD
                p=r['qm']['pair_selection']
                one=8*int(name=='LUIGI')
                two=one if mirror else 8-one
                assert (p['p1'],p['p2'])==(one,two)
                q=result['state'][name]
                # Both jumps queue a head contact. When P1 collects, P2
                # jumps under the used tile again. It never calls $9EF5.
                assert q['restores']==2 and len(q['bumps'])==(1 if lead else 2)
                if lead:
                    assert q['tiles'][-1][:4]==[196,81,0,1]
                    assert 336<=q['pos'][-1][3]<352
                assert q['bumps'][0][1:]==[193,80,1,128,112,213,3]
                items=[e for v in q['pos'] for e in v[8:] if e[0]==46]
                assert any(0<state<128 and x==336 for _,state,x,y in items)
                assert any(state>=128 and x>384 for _,state,x,y in items)
                target=[0,1] if lead else [1,0]
                assert q['pos'][0][5:7]==[0,0] and q['pos'][-1][5:7]==target
                assert all(v[5:7] in ([0,0],target) for v in q['pos'])
                if not lead:
                    assert q['bumps'][1][1:]==[81,128,1,144,112,216,3]
                    assert [v[:4] for v in q['tiles']]==[[196,81,1,0],[196,0,1,0]]
                key=name+' + '+('LUIGI' if two else 'MARIO')+' '+('P1' if lead else 'P2')
                summary[key]=dict(first_growth_sample=next(v[0] for v in q['pos'] if v[5:7]==target),
                    restores=q['restores'],final_P1=target[1],final_P2=target[0])
    assert len(summary)==8
    result=dict(private_SHA256=CHILD,checks=summary,
        scope='Unmodified 1-1. P2 bumps first mushroom block. Either pad collects. Both mixed and matching Mario and Luigi. P2 pickup route also breaks a brick.')
    (QA/'coop-live-growth-gate.json').write_text(json.dumps(result,indent=2)+'\n')
    print(summary)
