"""Compare the relocated RAM player against original cartridge calls."""
import json
from component_cv3_music_1214 import component,ROOT,EVENTS,MPU,state,OUT
from profile_cv3_tracks_1214 import Music,call,p
class Player(Music):
    def __init__(self,core,score):
        super().__init__()
        self.code=core+score
    def __getitem__(self,a):
        if a<32768:return super().__getitem__(a)
        assert 0xa000<=a<0xe000,hex(a)
        return self.code[a-0xa000]
    def __setitem__(self,a,v):
        assert a<0x200 or 0x6f3d<=a<0x704d or 0x4000<=a<=0x4015,hex(a)
        super().__setitem__(a,v)
def test(ids,limit):
    core,score,labels=component(ids)
    refs=json.loads((ROOT/'docs/qa/cv3-profiles-1214.json').read_bytes())
    rows=[]
    for j in (*ids,*EVENTS):
        m=Music()
        q=Player(core,score)
        q.ram[33]=m.ram[33]=0x98
        peak=0
        def paired(pc,a=0):
            nonlocal peak
            call(m,pc,a)
            cost=call(q,labels[pc],a)
            peak=max(cost,peak)
            assert q.hw==m.hw,(j,t,pc,q.hw[-5:],m.hw[-5:])
            assert m.left==q.left
            m.left=q.left=max(0,m.left-29781)
            q.hw.clear()
            m.hw.clear()
        t=-1
        paired(0xe227)
        paired(0xe25f,p[0xcf80+j])
        count=min(limit,refs['rows'][j]['ticks'])
        for t in range(count):
            paired(0xe24e)
            for a,b in [(0x100,0x19c),(0x3c0,0x3e3),(0x6a0,0x6ca)]:
                x=state(a)
                if m.ram[a:b]!=q.ram[x:x+b-a]:
                    raise AssertionError((j,t,[(hex(i),m.ram[i],q.ram[x+i-a])for i in range(a,b)if m.ram[i]!=q.ram[x+i-a]][:10]))
        print(j,count,peak,flush=True)
        rows.append(dict(index=j,ticks=count,peak=peak))
    return rows
if __name__=='__main__':
    import sys
    brief='--brief' in sys.argv
    groups=json.loads((ROOT/'docs/qa/cv3-layout-1214.json').read_bytes())['playlists']
    rows=[test(row['cues'],60 if brief else 28800)for row in groups]
    if not brief:
        from component_fast_music_1214 import encode
        from hashlib import sha256
        players=[component(row['cues']) for row in groups]
        core=players[0][0]
        assert all(a==core for a,_,_ in players)
        banks=[core]+[b for _,b,_ in players]
        sizes=[len(encode(bytes(bank))) for bank in banks]
        print('Packed player and playlists',sizes,sum(sizes))
        archive=dict(compressed_bytes=sizes,total=sum(sizes),
                     raw_sha256=[sha256(bank).hexdigest() for bank in banks])
        OUT.mkdir(exist_ok=True)
        (OUT/'paired.json').write_text(json.dumps(dict(passed=True,archive=archive,rows=rows,scope='Relocated CPU component. Original APU addresses and DMC sample IDs. No host bridge.'),indent=2)+'\n')
