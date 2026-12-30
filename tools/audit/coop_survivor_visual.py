"""Observe the actual actors used in P2-only scripted transitions."""
from unittest.mock import patch
import coop_survivor_pole as pole
from coop_expanded_gate import TARGET

SAMPLE="""
  if qm.pole and #qm.trace<200 then
   local function sprite(i) return emu.read(i,emu.memType.nesSpriteRam) end
   local pieces={}
   for i=0,252,4 do
    local y=sprite(i)
    if y>=32 and y<224 and #pieces<16 then
     pieces[#pieces+1]={sprite(i+3),y,sprite(i+1),sprite(i+2)&3}
    end
   end
   local row=qm.trace[#qm.trace]
   row[13]=pieces
   row[14]=r(0x73f)
   row[15]=r(0x587)
   row[16]={}
   for i=0,252,4 do
    if sprite(i)>=32 and sprite(i)<224 and sprite(i+1)>=193 and sprite(i+1)<242 then
     table.insert(row[16],sprite(i+2))
    end
   end
  end
"""

def run(image=None,prefix='visual'):
    if image is None:
        image=TARGET.read_bytes()
    original=pole.route
    def observe(text,kind):
        source=original(text,kind)
        marker='  qm.lastEngine=r(15)'
        assert source.count(marker)==1
        return source.replace(marker,SAMPLE+marker)
    with patch.object(pole,'route',observe):
        pole.native('pole',builder=lambda:image,prefix=prefix)

def inspect(image,prefix='visual',*,expect_fixed=True):
    """Check visible hardware entries in each phase, excluding the moving flag."""
    from coop_expanded_gate import read
    data=read(prefix+'-pole')
    assert data['passed'] and data['candidate_SHA256']==pole.H(pole.fixture(image,'continue'))
    assert set(data['trace'])=={'MARIO','LUIGI'}
    report={}
    for name,trace in data['trace'].items():
        assert data['rows'][name]['receipt']['controller_only']
        rows=[r for r in trace if len(r)>=14]
        assert rows and all(r[2:4]==[255,0] for r in rows)
        def pieces(row):
            # Small brother pairs use even low tiles on P1 and odd tiles
            # in the P2 atlas. The two flag halves are F2/F4, palette 1.
            p1=[p for p in row[12] if p[3]==0 and p[2]<48]
            p2=[p for p in row[12] if p[3]==1 and 193<=p[2]<242 and p[2]%2]
            return bool(p1),bool(p2)
        assert pieces(rows[0])==(False,True) and pieces(rows[-1])==(False,True)
        phases={}
        for engine in (4,5,7):
            group=[r for r in rows[1:] if r[1]==engine]
            lead=[r[0] for r in group if pieces(r)[0]]
            partner=[r[0] for r in group if pieces(r)[1]]
            phases[engine]=dict(lead=lead,partner=partner)
            if expect_fixed:
                assert partner and not lead,(name,engine,phases)
            else:
                assert lead and not partner,(name,engine,phases)
        report[name]=phases
    return report
