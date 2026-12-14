"""Read-only source identity and static audio register store census. No payloads."""
import json
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/music-sources-1214'
FILES={
 'GETSU FUMA':'Getsu Fuuma Den (Japan).nes',
 'SHINOBI':'Shinobi (USA) (Unl).nes',
 'JAY MCCRAY':'Journey to Silius (USA).nes',
 'STEVE HERMANN':'Shatterhand (USA).nes',
 'MR GIMMICK':'Mr. Gimmick (Europe).nes',
}
def inspect(path):
    raw=path.read_bytes()
    assert raw[:4]==b'NES\x1a' and not raw[6]&4
    n=raw[4]*16384
    assert len(raw)==16+n+raw[5]*8192
    prg=raw[16:16+n]
    bybank=defaultdict(list)
    for i in range(n-2):
        op,reg,hi=prg[i:i+3]
        if op in (0x8c,0x8d,0x8e,0x99,0x9d) and hi==64 and (reg<=19 or reg in (21,23)):
            bybank[i//8192].append((reg,op))
    groups=[]
    for bank,items in sorted(bybank.items()):
        direct={r for r,op in items if op in (140,141,142)}
        indexed={r for r,op in items if op in (153,157)}
        groups.append(dict(bank=bank,sites=len(items),direct=sorted(direct),indexed=sorted(indexed)))
    return dict(filename=path.name,sha256=sha256(raw).hexdigest(),mapper=raw[6]>>4|raw[7]&240,
                prg_bytes=n,chr_bytes=raw[5]*8192,possible_stores=groups)
def main():
    menu=json.loads((ROOT/'docs/qa/music-layout-1214.json').read_bytes())
    identities={r['name']:r for r in menu['identities']}
    result={}
    for name,file in FILES.items():
        d=inspect(Path('C:/NES')/file)
        d['selector']=identities[name]
        result[name]=d
        print(name,[(g['bank'],g['sites'])for g in d['possible_stores']])
    assert len({r['sha256'] for r in result.values()})==5
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(dict(sources=result,
        scope='File identity and potential absolute and indexed APU stores per physical 8 KiB bank. Linear scan may include data and misses indirect writes. No score extraction or playback.'),indent=2)+'\n')
if __name__=='__main__':main()
