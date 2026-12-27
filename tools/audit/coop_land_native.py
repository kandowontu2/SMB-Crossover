"""Compare lead and partner motion from the same two controller inputs."""
import json
from pathlib import Path

LEADS=('MARIO','LUIGI','TOAD','PEACH','MARIO THE TANK')
IDS=(0,8,10,12,0)
VARIANTS=(0,1,5,6,7)

def route(text,name,mode):
    a=text.index(' for cycle=1,12 do')
    b=text.index(' qm.pair_selection=',a)
    if name=='MARIO THE TANK':
        text=text[:a]+text[a:b].replace('==8 and r(0x730a)==8//8','==0 and r(0x730a)==0').replace("==8,'P2 alternate","==0,'P2 alternate")+text[b:]
    else:
        text=text[:a]+text[b:]
    a=text.index(' emu.setInput({right=(n>=50')
    b=text.index('end),emu.eventType.inputPolled)',a)
    text=text[:a]+"""
 local keys={a=n==25 or (n>=60 and n<145),right=n>=177,b=n>=177}
 emu.setInput(keys,0,0)
 emu.setInput(keys,1,1)
"""+text[b:]
    if mode=='walk':
        text=text.replace('a=n==25 or (n>=60 and n<145),right=n>=177,b=n>=177',
                          'right=(n>=25 and n<77) or (n>=152 and n<185),left=(n>=109 and n<137) or (n>=185 and n<212)')
    marker="qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
    assert text.count(marker)==1
    text=text.replace('#qm.stage_Main_costs>=186','#qm.stage_Main_costs>=230').replace('#audio.frames<=192','#audio.frames<=260')
    return text.replace(marker,marker+"""
 local n=#qm.stage_Main_costs
 if n>=20 then
  local cam=r(0x71d)*256+r(0x71f)
  qm.trace=qm.trace or {}
  table.insert(qm.trace,{n,r(0x75)+256*r(0x5c),r(0x5d9d)+cam,r(0xbd),r(0x5d9e),r(0x46),r(0x5da4),r(0x8e),r(0x5d9f),r(0x730a),r(0x768),r(0xdc),r(0xdd),r(0x707),r(0x5cf),r(0x5db8),r(0x5da0)})
 end
""")

def check(result,receipt,mode):
    assert result['passed'] and set(result['rows'])==set(LEADS)
    for i,name in enumerate(LEADS):
        trace=result['rows'][name]['receipt']['qm']['trace']
        print(name,len(trace),trace[0],trace[-1])
        assert all(r[9:11]==[VARIANTS[i],IDS[i]] for r in trace)
        assert len(trace)==211
        assert all(r[3]+16==r[4] and r[11]==r[12] for r in trace),name
        assert all(r[1]+24==r[2] and r[5]==r[6] for r in trace),(name,next(r for r in trace if r[1]+24!=r[2] or r[5]!=r[6]))
        if mode=='walk':
            assert max(r[5] for r in trace if r[0]<77)==24
            assert any(r[5]>128 for r in trace)
            continue
        assert trace[-1][5:7]==[40,40]
        assert min(r[3] for r in trace if r[0]<60)==152
        assert min(r[3] for r in trace if 60<=r[0]<150)==(109 if name=='PEACH' else 110)
        print('jump heights',[(trace[0][p]-min(r[p] for r in trace if a<=r[0]<b)) for a,b in ((25,60),(60,150)) for p in (3,4)])
    if receipt is None:return
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
