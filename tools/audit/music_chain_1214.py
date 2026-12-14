"""Cold reader for 32-byte-aligned interior CHR fragments. No cartridge allocation."""
import json
import random
import incremental_music_1214 as A
from indexed_music_loader_1214 import FIXED, machine, run
S=A.S
OUT=S.ROOT/'build/music-chain-1214'


def linked(src):
    # Only the new tracks use mutable descriptors in the cold-loaded extension.
    # The extension is recopied on each cold load. Prior Celeste/Arthur pages
    # keep the existing suffix-only representation.
    n=sum(len(parts) for _,parts in FIXED)
    old=' lda $2007\n inc Index\n pla\n tax\nRead:'
    assert src.count(old)==1
    return src.replace(old,f''' lda $2007
 cpx #{n}
 bcc PriorSuffix
 lda $2007
 sta $da26
 lda $2007
 sta $da27
 lda $2007
 sta Lower,x
 lda $2007
 sta Meta,x
 jmp ReadyByte
PriorSuffix:
 inc Index
ReadyByte:
 pla
 tax
Read:''')


def store(image,spans,banks,*,shared_tail=None):
    if len(banks) not in (1,2) or any(len(b)!=8192 for b in banks):
        raise ValueError('Expected complete banks')
    blob=b''.join(map(S.encode,banks))
    left=len(blob)
    selected=[]
    for page,start,end in spans:
        if not (0<=page<1024 and 0<=start<end<=1024 and start%32==end%32==0):
            raise ValueError((page,start,end))
        size=min(end-start-4,left)
        selected.append((page,start,size))
        left-=size
        if not left:break
    if left:raise ValueError(f'Missing {left} bytes')
    used=set()
    chunks=[]
    for i,(page,start,size) in enumerate(selected):
        dest=S.CHR+page*1024+start
        p,s,_=selected[(i+1)%len(selected)]
        if shared_tail is not None and i+1==len(selected):
            assert len(banks)==1 and shared_tail[0]==1
            p,s=shared_tail[1][0]
        header=bytes((size&255,size>>8,p&255,(p>>8)|(s>>3)))
        data=header+blob[:size]
        blob=blob[size:]
        addresses=range(dest,dest+len(data))
        if any(image[dest:dest+len(data)]) or not used.isdisjoint(addresses):
            raise ValueError('Occupied or overlapping fragment')
        used.update(addresses)
        chunks.append((dest,data))
    for dest,data in chunks:
        image[dest:dest+len(data)]=data
    return (len(banks)+int(shared_tail is not None),[selected[0][:2]]),selected


def test():
    raw=S.ROM.read_bytes()
    image=bytearray(raw)
    gen=random.Random(1214)
    # Artificial scratch pages in memory only, with visible gaps between chunks.
    reserved={p for _,pages in FIXED for p,_ in pages}|{493,*range(740,756)}
    spans=[(p,s,s+96) for p in range(32,1000,7) if p not in reserved for s in (32,416,928)]
    for p,s,e in spans:
        image[S.CHR+p*1024+s:S.CHR+p*1024+e]=bytes(e-s)
    dirs={}
    cases=[]
    for i,name in enumerate(A.NAMES):
        banks=[gen.randbytes(1900).ljust(8192,b'\0') for _ in range(1+i%2)]
        directory,parts=store(image,spans,banks)
        del spans[:len(parts)]
        dirs[name]=directory
        cases.append((name,banks,parts))
    obj=A.routes(dirs,transform=linked)
    report=dict(hook=len(obj['images']['HOOK']),ext=len(obj['images']['EXT']),rows=[],
                scope='Synthetic fragments in memory. No allocation or gameplay claim.')
    m=machine(bytes(image),obj)
    for i in [*range(len(cases)),0,7,2]:
        name,banks,parts=cases[i]
        result=run(m,8+i)
        assert result['banks'][5:5+len(banks)]==list(map(S.H,banks))
        assert set(result['pages'])=={493,*(p for p,_,_ in parts)}
        report['rows'].append(dict(name=name,parts=len(parts),cycles=result['cycles']))
    return report


if __name__=='__main__':
    report=test()
    print(report)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
