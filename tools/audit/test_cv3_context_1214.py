"""Compare all 300 directed in-playlist restarts against fresh cartridge sessions."""
import json
from host_cv3_music_1214 import host,ZP
from test_cv3_component_1214 import Player,Music,ROOT,EVENTS,p,call
from component_fast_music_1214 import encode
class Context(Player):
    def __setitem__(self,a,v):
        if 0xbf20<=a<0xbf50:
            self.code[a-0xa000]=v
        else:super().__setitem__(a,v)

def run(group,frames):
    core,score,sym=host(group)
    ids=(*group,*EVENTS)
    expected={}
    for i in ids:
        m=Music()
        m.ram[33]=152
        call(m,0xe227)
        call(m,0xe25f,p[0xcf80+i])
        row=[]
        for t in range(frames+1):
            if t:call(m,0xe24e)
            row.append((m.hw[:],m.ram[256:416]+m.ram[960:1024]+m.ram[1696:1744]))
            m.hw.clear()
            m.left=max(0,m.left-29781)
        expected[i]=row
    q=Context(core,score)
    q.ram[0x6f3d:0x704d]=b'\xa5'*272
    peak=[0,0]
    def play(i,n):
        for t in range(n+1):
            for a in ZP:q.ram[a]=(a+t+i*71)&255
            before=q.ram[:256]
            cost=call(q,sym['Play' if t else 'Start'],0 if t else p[0xcf80+i])
            peak[int(bool(t))]=max(peak[int(bool(t))],cost)
            assert q.ram[:256]==before,(i,t)
            hw,ram=expected[i][t]
            assert q.hw==([(0x4015,0)] if not t else [])+hw,(i,t,q.hw[:8],hw[:8])
            assert ram==q.ram[0x6f3d:0x704d],(i,t)
            q.hw.clear()
            q.left=max(0,q.left-29781)
    for i in ids:
        for j in ids:
            play(i,frames//2)
            play(j,frames)
    print(group,peak,flush=True)
    return core,score,dict(cues=ids,pairs=len(ids)**2,peak_start_play=peak)

if __name__=='__main__':
    import sys
    frames=3 if '--brief' in sys.argv else 96
    groups=json.loads((ROOT/'docs/qa/cv3-layout-1214.json').read_bytes())['playlists']
    results=[run(row['cues'],frames) for row in groups]
    core=results[0][0]
    assert all(a==core for a,_,_ in results)
    sizes=[len(encode(bytes(x))) for x in [core]+[b for _,b,_ in results]]
    print(sizes,sum(sizes))
    if frames==96:
        out=dict(passed=True,frames_after_restart=frames,frames_before_restart=frames//2,
                 groups=[r for _,_,r in results],compressed=sizes,
                 scope='CPU restart and ZP isolation only. No MMC5 host routing or DPCM relocation.')
        directory=ROOT/'build/cv3-memory-1214'
        directory.mkdir(exist_ok=True)
        (directory/'context.json').write_text(json.dumps(out,indent=2)+'\n')
