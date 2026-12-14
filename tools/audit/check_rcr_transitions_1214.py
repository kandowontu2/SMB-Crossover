"""Compare stop/restart behavior over all in-character song pairs and both score gaps."""
import json
from audit_rcr_score_gaps_1214 import Bus,C,OUT,ROM,TRACKS,ROOT
from run_rcr_score_gaps_1214 import SPANS
def main():
    doc=json.loads((ROOT/'docs/qa/rcr-score-1214.json').read_bytes())
    assert C.H(ROM.read_bytes())==doc['sha']
    p=C.component()
    pairs=sorted({(a,b) for songs in TRACKS for a in songs for b in songs})
    source=C.SourceBus()
    port=Bus(p)
    for a,b in SPANS:
        list.__setitem__(port,slice(a,b),bytes([2])*(b-a))
    sc=C.NesMPU(memory=source)
    pc=C.NesMPU(memory=port)
    fields=p['fields']
    base=fields['RgAudioRam']
    def compare():
        assert source.events==port.events
        assert [source[a] for a in C.STATE]==port[base:base+len(C.STATE)]
    def request(cue):
        source[0x7ff]=cue
        C.call(sc,0x8000)
        C.call(pc,'RcrMusicCue',a=cue)
        compare()
    def step():
        C.call(sc,0x8003)
        C.call(pc,'RcrMusicTick')
        compare()
    C.call(sc,0x8000)
    C.call(pc,'RcrMusicInit')
    compare()
    frames=0
    for i,(a,b) in enumerate(pairs):
        request(0);request(a)
        pre=1+(i*37)%97
        for _ in range(pre):step()
        request(0);request(b)
        for _ in range(96):step()
        frames+=pre+96
    assert not any(lo<=x+0x2000<hi for x in port.reads for lo,hi in SPANS)
    result=dict(parent=doc['sha'],pairs=len(pairs),spans=SPANS,frames=frames,read_count=len(port.reads),
        passed=True,scope='Each ordered within-character pair once after 1-97 frames, followed by 96 frames. Matched ordered writes and source state after every call. No arbitrary-time proof.')
    print(result)
    OUT.mkdir(exist_ok=True)
    (OUT/'switch.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__': main()
