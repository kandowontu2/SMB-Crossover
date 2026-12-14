"""Validate the proposed suffix layout in memory. Never write a cartridge."""
import json,random
import indexed_music_loader_1214 as I
import screen_music_suffixes_1214 as Screen
from shared_decode_music_1214 import PIN,S
OUT=Screen.OUT

def directory(raw,observation):
    assert observation['parent']==PIN==S.H(raw) and len(observation['reads'])==101
    observed=dict(zip(observation['pages'],observation['starts'],strict=True))
    cases=[]
    for name in ('gameplay','poses','contact'):
        report=json.loads((S.ROOT/f'docs/qa/music-{name}-1214.json').read_bytes())
        assert report['parent']==PIN
        if name=='gameplay':assert len(report['rows'])==13
        if name=='poses':
            thief=report['rows']['FF THIEF']
            assert thief['power']==2 and thief['hurt']
        if name=='contact':assert report['rows']['ROGUE DAWN']['reads']['p686']['tail']
        cases.extend(report['rows'].values())
    assert len(cases)==18
    accepted=[]
    for p,row in Screen.check(raw)['rows'].items():
        if not row['bytes']:continue
        start=row['exclusive_end']
        assert start==observed[p] and p not in observation['excluded']
        if any(str(p) in v for v in observation['reads'].values()):continue
        reads=[d['reads']['p'+str(p)] for d in cases if 'p'+str(p) in d['reads']]
        if not reads or any(r['tail'] or r['last']>=start for r in reads):continue
        assert sum(r['hits'] for r in reads)>0
        accepted.append((p,start))
    assert {p for p,_ in accepted}=={120,246,335,425,849,858,787}
    return accepted

def place(raw,pages,blob):
    assert len({p for p,_ in pages})==len(pages)
    if len(blob)>sum(1024-start for _,start in pages):raise ValueError('payload too large')
    data=bytearray(raw)
    for page,start in pages:
        assert 0<=page<1024 and 0<=start<1024 and start%32==0
        pos=S.CHR+page*1024+start
        size=1024-start
        assert not any(data[pos:pos+size])
        data[pos:pos+size]=blob[:size].ljust(size,b'\0')
        blob=blob[size:]
    assert not blob
    return bytes(data)

def test(raw,obs):
    pages=directory(raw,obs)
    size=sum(1024-start for _,start in pages)
    assert size>1024
    try:place(raw,pages,bytes(size+1))
    except ValueError:pass
    else:raise AssertionError('excess stream accepted')
    gen=random.Random(1214)
    rows=[]
    for n in (1,2):
        banks=[gen.randbytes((size-512)//n).ljust(8192,bytes([i])) for i in range(n)]
        payload=b''.join(S.encode(b) for b in banks)
        assert size-(1024-pages[-1][1])<len(payload)<=size
        fixture=place(raw,pages,payload)
        restored_bytes=bytearray(fixture)
        for page,start in pages:
            pos=S.CHR+page*1024+start
            restored_bytes[pos:pos+1024-start]=bytes(1024-start)
        assert restored_bytes==raw
        obj=I.assemble([(n,pages)])
        machine=I.machine(fixture,obj)
        before=bytes(machine[0].ram[6])
        row=I.run(machine,8)
        assert set(row['pages'])=={493}|{p for p,_ in pages}
        assert row['banks'][5:7]==[S.H(x) for x in banks]+([S.H(before)] if n==1 else [])
        for tag in (7,6,0):
            restored=I.run(machine,tag)
            ref=I.run(I.machine(raw,S.assemble(extend=I.A.extend)),tag)
            assert restored['banks'][5]==ref['banks'][5]
            if tag!=7:assert restored['banks'][6]==ref['banks'][6]
        rows.append(dict(banks=n,compressed=len(payload),cycles=row['cycles'],reads=row['reads']))
    return dict(parent=PIN,pages=pages,capacity=size,rows=rows,
                scope='Synthetic streams in RAM. Validates cold reader, not a cartridge allocation or proof of all runtime artwork.')
if __name__=='__main__':
    path=OUT.parent/'music-tails-1214/proof.json'
    if not path.exists():path=S.ROOT/'docs/qa/music-tails-1214.json'
    obs=json.loads(path.read_bytes())
    q=test(S.ROM.read_bytes(),obs)
    print(q)
    OUT.mkdir(exist_ok=True)
    (OUT/'packing.json').write_text(json.dumps(q,indent=2)+'\n')
