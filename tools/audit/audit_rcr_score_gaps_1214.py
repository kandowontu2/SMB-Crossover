"""Read census for the actual Alex/Ryan requests. No allocation from partial traces."""
from pathlib import Path
import json
import component_rcr_music_1213 as C
from compose_rcr_music_1213 import ROM,TRACKS,off
ROOT=C.ROOT
OUT=ROOT/'build/rcr-score-1214'
class Bus(C.PortBus):
    def __init__(self,p):
        super().__init__(p)
        self.reads=set()
    def __getitem__(self,a):
        if isinstance(a,int) and 0xa2b6<=a<0xd800:self.reads.add(a-0x2000)
        return list.__getitem__(self,a)

def run(p,cue):
    m=Bus(p)
    cpu=C.NesMPU(memory=m)
    C.call(cpu,'RcrMusicInit')
    for v in (0,cue):
        C.call(cpu,'RcrMusicCue',a=v)
    seen={}
    cycle=None
    for tick in range(16384):
        state=bytes(m[0x6f3d:0x6f3d+p['private_bytes']]+m[0x71dd:0x71e0]+m[0x100:0x200]+m[3:5])
        if state in seen:
            cycle=(seen[state],tick-seen[state])
            break
        seen[state]=tick
        C.call(cpu,'RcrMusicTick')
    return dict(cue=cue,frames=len(seen),cycle=cycle,reads=len(m.reads)),m.reads

def main():
    raw=ROM.read_bytes()
    assert C.H(raw)=='ae7eca3d789bebb6898babe71e090487d3df12e17cca729f69ba57524339c4e6'
    rows=[];used=set();gaps=[]
    p=C.component()
    for name,image in p['images'].items():
        pc=p['layout'][name][0]
        at=off(14 if pc<0xc000 else 18,pc)
        assert raw[at:at+len(image)]==image,name
    for start,end,bank in [(0x82b6,0xa000,14),(0xa000,0xb800,18)]:
        a=off(bank,start+0x2000)
        assert raw[a:a+end-start]==C.original()[start-0x8000:end-0x8000]
    for cue in sorted(set(sum(TRACKS,()))):
        row,addresses=run(p,cue)
        used.update(addresses);rows.append(row);print(row,flush=True)
    for start,end,bank in [(0x82b6,0xa000,14),(0xa000,0xb800,18)]:
        prev=start
        for a in sorted(x for x in used if start<=x<end)+[end]:
            if a-prev>=16:gaps.append(dict(bank=bank,start=hex(prev+0x2000),size=a-prev))
            prev=a+1
    report=dict(sha=C.H(raw),cues=rows,observed=len(used),unused=0xb800-0x82b6-len(used),
        gaps=sorted(gaps,key=lambda g:-g['size']),
        scope='Cold start and stop then cue. Does not establish arbitrary transitions or allocation rights.')
    print(report['unused'],report['gaps'][:4])
    OUT.mkdir(exist_ok=True)
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
