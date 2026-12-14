"""Separate the Star Power melody from item jingles and bind roles by SMB bit."""
import json,sys
import stage_gb_bank_1214 as G
from celeste_five_areas_1214 import F,S,T,decode,build
OUT=S.ROOT/'build/celeste-star-1214'
TRACKS=bytes((23,2,25,48,58,25,44))+F.NEW[7:]
def candidate(raw):
    with G.patch.object(G,'OUT',OUT):
        parent=F.build(G.prior(raw))
    assert build(parent,out=OUT)==raw
    return build(parent,tracks=TRACKS,out=OUT)

def play(image):
    banks=decode(image)
    rows=[]
    for role in range(5):
        m=T.Bus(65536)
        m.samples=T.Counter()
        m[0x7da1]=0x84
        m[:3]=b'abc'
        m[0xde:0xe1]=b'def'
        m[0xa000:0xe000]=b''.join(banks)
        a=S.M.off(125,0xe000)
        m[0xe000:]=image[a:a+8192]
        for target in (role,6,role):
            m[0x101]=1<<target
            pitches=set()
            active=[]
            for f in range(1500 if target==6 else 65):
                T.tick(m,F.Z)
                m[0x101]=0
                assert m[0xde8f]==TRACKS[target]
                if f%300==0:active.append(0)
                for reg,v in m.events:
                    if reg in (0x4000,0x4004,0x5000,0x5004) and v&15:
                        pitches.add(m[reg+2]+256*(m[reg+3]&7))
                        active[-1]+=1
            if target==6:
                print(role,len(pitches),active,flush=True)
                assert len(pitches)>=10 and all(active)
                rows.append(dict(area=role,periods=len(pitches),activity=active))
    return rows
if __name__=='__main__':
    image=candidate(S.ROM.read_bytes())
    receipt=OUT/'star.json'
    install=sys.argv[1:]==['--install']
    if install:
        assert json.loads(receipt.read_bytes())['candidate']==S.H(image)
    else:
        results=play(image)
        receipt.write_text(json.dumps(dict(candidate=S.H(image),transitions=results),indent=2)+'\n')
    F.main(install,builder=lambda raw:image if S.H(raw)==G.PIN else None,tracks=TRACKS,out=OUT)
