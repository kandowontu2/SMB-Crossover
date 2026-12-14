"""Pack ready music streams contiguously across the seven screened CHR tails."""
import json
import incremental_music_1214 as A
G,S=A.G,A.S
I=G.I
OUT=S.ROOT/'build/ready-music-1214'
def pack(raw,scores,*,silius=False,host=None):
    if not scores or set(scores)-set(A.NAMES):raise ValueError('Unknown music identity')
    with G.patch.object(G,'OUT',OUT):
        base=G.prior(raw)
    plan=json.loads((S.ROOT/'docs/qa/music-packing-screened-1214.json').read_bytes())
    assert S.H(base)==plan['parent']
    pages=sorted(map(tuple,plan['pages']),key=lambda t:t[1])
    if silius:
        evidence=json.loads((S.ROOT/'docs/qa/silius-package-1214.json').read_bytes())
        assert S.H(raw)==evidence['parent'] and set(scores)=={'JAY MCCRAY'}
        assert list(map(S.H,scores['JAY MCCRAY']))==evidence['hashes']
        pages=list(map(tuple,evidence['pages']))
        if host is not None:
            small=json.loads((S.ROOT/'docs/qa/music-small-probe-1214.json').read_bytes())
            assert small['parent']==S.H(raw)
            pages.extend(tuple(x) for x in small['accepted'] if tuple(x) not in pages)
            scores=host.embed(scores)
        assert len(set(p for p,_ in pages))==len(pages)
        plan['capacity']=sum(1024-start for _,start in pages)
    data=bytearray(raw)
    cursor=0
    streams={}
    dirs={}
    for p,start in pages:
        at=S.CHR+p*1024
        assert p not in S.STARTS and not any(raw[at+start:at+1024]) and start%32==0
    for name in A.NAMES:
        if name not in scores:continue
        banks=tuple(map(bytes,scores[name]))
        if len(banks) not in (1,2) or any(len(b)!=8192 for b in banks):
            raise ValueError('Expected one or two complete banks')
        if banks not in streams:
            payload=b''.join(S.encode(bank) for bank in banks)
            cursor=(cursor+31)&~31
            parts=[]
            offset=cursor
            for p,start in pages:
                size=1024-start
                if offset>=size:
                    offset-=size
                    continue
                pos=start+offset
                parts.append((p,pos))
                a=S.CHR+p*1024+pos
                chunk,payload=payload[:1024-pos],payload[1024-pos:]
                data[a:a+len(chunk)]=chunk
                cursor+=len(chunk)
                if not payload:break
                offset=0
            if payload:raise ValueError(f'{name} exceeds available CHR tails by {len(payload)} bytes')
            streams[banks]=(len(banks),parts)
        dirs[name]=streams[banks]
    obj=A.routes(dirs)
    with G.patch.object(I,'PIN',S.H(data)):
        image,z=G.R.L.build(bytes(data),obj)
    rows,extra=A.P.proposed(base)
    active=rows+[row for row in extra if A.P.label(row) in scores]
    image=bytes(A.P.M.apply(image,A.P.M.make(image,active)['records']))
    assert list(A.P.M.read_rows(image))==active
    if host is not None:
        assert silius
        image=host.mount(image,z)
    return image,obj,dict(bytes=cursor,free=plan['capacity']-cursor,unique=len(streams),directory=dirs)
def test(raw):
    player,entry,_=G.G.fixture()
    scores={n:(bytes([i])*8192,) for i,n in enumerate(A.NAMES)}
    scores['SONIC']=scores['SUPER SONIC']=(player,bytes([33])*8192)
    scores['GB PIT']=(player,)
    image,obj,stats=pack(raw,scores)
    assert stats['unique']==7
    m=I.machine(image,obj)
    for name in reversed(A.NAMES):
        target=8+list(stats['directory']).index(name)
        I.run(m,target)
        for i,bank in enumerate(scores[name],5):assert bytes(m[0].ram[i])==bank
    return dict(parent=S.H(raw),layout=stats,scope='In-memory stream sharing and eight cold loads with synthetic data. No score delivery.')
if __name__=='__main__':
    result=test(S.ROM.read_bytes())
    print(result)
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
