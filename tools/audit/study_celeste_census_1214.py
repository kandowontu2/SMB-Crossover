"""Measure real Celeste source song footprints, including expansion pulses and DMC."""
from component_celeste_native_1212 import ROOT,Original,Bus,invoke,H,RAM_START,RAM_END
from collections import Counter
from hashlib import sha256
import json,sys
OUT=ROOT/'build/celeste-census-1214'
def ranges(keys):
    spans=[]
    for i in sorted(keys):
        if spans and spans[-1][1]==i:spans[-1][1]+=1
        else:spans.append([i,i+1])
    return spans
def inspect(raw,s,song,limit):
    m=Bus(raw,s)
    invoke(m,s['songinit'],254)
    m.ram[RAM_START+2:RAM_START+8]=bytes([255,254,255,255,255,255])
    invoke(m,s['songinit'],song)
    m.ram[s['v_cursong']]=song
    seen={}
    samples=Counter()
    out=sha256()
    peak=0
    repeat=None
    m.writes.clear()
    for i in range(limit+1):
        key=sha256(m.ram[RAM_START:RAM_END]+bytes([m.ram[0x767]])+bytes(m.tags)).digest()
        if key in seen:
            repeat=seen[key]
            break
        if i==limit:break
        seen[key]=i
        c=invoke(m,s['m_play'])
        peak=max(peak,c.processorCycles)
        samples.update(m.DMC)
        out.update(json.dumps(m.events,separators=(',',':')).encode())
    keys={(b&127)*8192+addr-0xa000 for b,addr in m.score_reads}
    pulses=[sum(m.writes[a]for a in range(x,x+4))for x in (0x5000,0x5004)]
    print(song,Original.SONGS[song],i,repeat,len(keys),sum(d[2] for d in samples),pulses,flush=True)
    return dict(song=song,title=Original.SONGS[song],ticks=i,repeat=repeat,bytes=len(keys),
        score=ranges(keys),expansion_writes=pulses,peak=peak,samples=[list(k)+[n] for k,n in sorted(samples.items())],
        ordered_events=out.hexdigest())
def main():
    ref=json.loads((ROOT/'docs/qa/celeste-original-source-1212.json').read_bytes())
    raw=Original.Reference.ORIGINAL.read_bytes()
    assert H(raw)==ref['original_SHA256']
    brief='--brief' in sys.argv
    rows=[inspect(raw,ref['music_symbols'],i,256 if brief else 10800)for i in Original.SONGS]
    if not brief:
        OUT.mkdir(exist_ok=True)
        (OUT/'proof.json').write_text(json.dumps(dict(parent=H(raw),rows=rows,
            scope='Original driver with idle DMC status. Repeat key is driver RAM, row counter and mapped banks. No placement.'),indent=2)+'\n')
if __name__=='__main__':main()
