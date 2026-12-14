"""Observe FF and Parodius pages in the installed nightly, with no captures."""
import json
from unittest.mock import patch
import probe_music_gameplay_1214 as P

OUT=P.S.ROOT/'build/music-extended-probe-1214'

def powered(raw,row):
    text=P.controller(raw,row)
    text=P.T.G.one(text,' press(16);ready(function()return r(0x7307)==2',"""
 press(4);press(16)
 assert(r(0x7307)==4,'Options')
 press(4);press(4);press(128)
 assert(r(0x7307)==6,'Cheats')
 for i=1,5 do press(4) end
 press(128);press(64);press(64)
 ready(function()return r(0x7307)==0 and r(0x6004)==1 and r(0x775)==0 end)
 press(16);ready(function()return r(0x7307)==2""")
    text=P.T.G.one(text,'r(0x7ffb)==0','r(0x7ffb)==16')
    return P.T.G.one(text,'if f<=24 then pad=64','''if f==1 then probe.power=r(0x5fc5) end
  if f<=24 then pad=64''').replace('Natural Easy without cheats','Full Power only')


def main():
    plan=json.loads((P.S.ROOT/'docs/qa/music-extended-screen-1214.json').read_bytes())
    pages={int(k):v['offset'] for k,v in plan['additional'].items()}
    with patch.multiple(P,OUT=OUT,PIN=plan['parent'],PAGES=pages):
        P.main(P.NAMES[-7:])
    result=json.loads((OUT/'proof.json').read_bytes())
    assert result['parent']==plan['parent']
    rows=result['rows']
    raw=P.T.B.ROM.read_bytes()
    roster=P.T.Q.R.PREV.roster(raw)
    script=P.T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    try:
        with patch.object(P,'PAGES',pages):
            for name in ('FF WHITE MAGE','FF BLACK MAGE'):
                key=name+' FULL'
                if key not in rows:
                    data=P.T.native(script,P.T.B.ROM,raw,powered(raw,roster[name]))['probe']
                    assert data['power']==2 and data['elapsed']==620
                    rows[key]=data
                    print(key,data,flush=True)
    finally:
        script.write_bytes(idle)
    summary={}
    for p,start in pages.items():
        reads=[row['reads']['p'+str(p)] for row in rows.values() if 'p'+str(p) in row['reads']]
        summary[p]=dict(start=start,hits=sum(r['hits'] for r in reads),
            tail=sum(r['tail'] for r in reads),highest=max((r['last'] for r in reads),default=-1))
    print(summary)
    result.update(summary=summary,scope='Menu plus 620 gameplay frames per case. FULL uses the Full Power cheat. Untouched pages remain unverified.')
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    main()
