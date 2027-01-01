"""Live controller test for Rygar's movement and attacks on a native lift."""
import json
from unittest.mock import patch
import coop_lift_checks as lift
import coop_rygar_pair as pair
from coop_pose_tail import H,QA,CHILD

def verify(image,result):
    assert H(image)==CHILD and result['candidate_SHA256']==H(lift.fixture(image,'carry'))
    assert result['passed'] and set(result['trace'])=={'MARIO','LUIGI'}
    for lead,t in result['trace'].items():
        receipt=result['rows'][lead]['receipt']
        assert receipt['controller_only'] and receipt['script_RAM_writes'] is False
        assert all(r[9]==137 for r in t)
        ride=[r for r in t if r[0]>=300]
        assert len(ride)>220 and all(r[1]-r[3]==12 and r[2]+16==r[4] for r in ride)
        low=[r for r in ride if r[11] and r[0]<470]
        high=[r for r in ride if r[11] and r[0]>470]
        assert low and high
        assert all(r[10]==0 and r[12]==r[2]-1 for r in low)
        assert all(r[10]==1 and r[12]==r[2]-8 for r in high)
        left=min(r[3] for r in low)
        assert left<min(low[0][3],low[-1][3]),(lead,low[0],left,low[-1])
        assert any(r[3]==left for r in low if r[0]<406)
        assert any(r[3]==left for r in low if r[0]>=406)
        assert all(not r[11] for r in ride if 435<=r[0]<=485 or r[0]>=535)
        print(lead,len(ride),low[0][0],low[-1][0],left)

def native(image):
    import coop_private_probe as probe
    import coop_fleet
    from coop_fleet_gate import compact
    assert H(image)==CHILD
    path=QA/'coop-rygar-lift.json'
    launch=probe.native.verify_game
    original=lift.route
    verify_ride=lift.verify
    def test(candidate,**kw):
        assert candidate==lift.fixture(image,'carry')
        kw['receipt_name']=path.name
        return launch(candidate,**kw)
    def route(text,mode):
        marker=' emu.setInput({right=(n>=50'
        selected=pair.route(text)
        text=selected[:selected.index(' emu.setInput({b=n>=35')]+text[text.index(marker):]
        return original(text,mode).replace('right=n<170','right=n<252').replace('a=n>=250 and n<290',
            'a=n>=250 and n<290,down=n>=320 and n<470,b=(n>=390 and n<395) or (n>=409 and n<414) or (n>=490 and n<495)').replace(
            'r(0x17+i)})','r(0x17+i),r(0x768),r(0x5dbc),r(0x5dad),r(0x5db1),r(0xdd)})')
    def check(result,mode):
        assert result['passed']
        verify_ride(result,mode)
        traces={name:row['receipt']['qm']['lift'] for name,row in result['rows'].items()}
        compact(result)
        result['trace']=traces
        result['scope']='One native horizontal platform in a cleared 1-1 fixture. Controller 2 chooses Rygar.'
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
        verify(image,result)
    def install(_,info):
        return image,dict(info,candidate_SHA256=CHILD)
    with patch.object(coop_fleet,'apply',install),patch.object(probe.native,'verify_game',test),patch.object(lift,'route',route),patch.object(lift,'verify',check):
        probe.run(expansion=True,fleet='lift',camera='carry')
