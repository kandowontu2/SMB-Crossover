"""Choose unused bytes to extend LZ matches without modifying observed source reads."""
from silius_sparse_1214 import Trace, probe, S, ROOT, START, SOURCE
from pathlib import Path
import json
import re


def fill(data,mask):
    out=bytearray(data)
    for match in re.finditer(b'\0+',mask):
        i,j=match.span()
        if j-i>16:
            continue
        choices=[]
        for size in range(3,17):
            if i<size:
                break
            at=out.rfind(out[i-size:i],max(0,i-4096-size),i)
            if at<0:
                break
            pos=at+size
            if pos+j-i>i:
                continue
            n=0
            while j+n<len(data) and n<32 and out[j+n]==out[pos+j-i+n]:
                n+=1
            if n>=2:
                choices.append((size+n,pos))
        if choices:
            pos=max(choices)[1]
            out[i:j]=out[pos:pos+j-i]
    assert all(a==b or not flag for a,b,flag in zip(out,data,mask,strict=True))
    return bytes(out)


def main():
    raw=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    assert S.H(raw)==SOURCE
    mask=bytearray(16384)
    for song in (7,8,9,10,5):
        t=Trace([0]*65536)
        probe(raw,song,bus=lambda _:t)
        mask[:]=bytes(map(max,mask,t.reads[:16384]))
    source=raw[START:START+16384]
    sparse=bytes(b if m else 0 for b,m in zip(source,mask))
    assert S.H(sparse)==json.loads((ROOT/'docs/qa/silius-sparse-1214.json').read_bytes())['measurements']['areas']['sha256']
    variants={}
    for gap in (0,1,2,4,8,16,32):
        body=bytearray(sparse)
        for m in re.finditer(b'\0+',mask):
            if len(m[0])<=gap:
                body[m.start():m.end()]=source[m.start():m.end()]
        for extend in (False,True):
            banks=[bytes(body[i:i+8192]) for i in (0,8192)]
            if extend:
                banks=[fill(b,mask[i*8192:(i+1)*8192]) for i,b in enumerate(banks)]
            sizes=[len(S.encode(b)) for b in banks]
            variants[f'{gap}-{extend}']=sizes
            if gap==2 and not extend:
                from pack_music_suffixes_1214 import place, I
                rom=S.ROM.read_bytes()
                report=json.loads((ROOT/'docs/qa/music-extended-probe-1214.json').read_bytes())
                assert S.H(rom)==report['parent']
                pages=[(int(p),v['start']) for p,v in report['summary'].items()
                       if v['hits'] and not v['tail'] and v['highest']<v['start']]
                pages+=list(map(tuple,json.loads((ROOT/'docs/qa/music-packing-screened-1214.json').read_bytes())['pages']))
                fixture=place(rom,pages,b''.join(map(S.encode,banks)))
                result=I.run(I.machine(fixture,I.assemble([(2,pages)])),8)
                assert result['banks'][5:7]==list(map(S.H,banks))
                check=dict(pages=pages,cycles=result['cycles'],gap=gap,hashes=list(map(S.H,banks)),
                           scope='Cold load only. Original addresses, no host or sample integration.')
            print(gap,extend,sizes,sum(sizes),flush=True)
    out=ROOT/'build/silius-fill-1214/proof.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(source=SOURCE,variants=variants,loader=check),indent=2)+'\n')


if __name__=='__main__':
    main()
