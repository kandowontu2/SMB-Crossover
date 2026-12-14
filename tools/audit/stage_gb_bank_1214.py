"""Test a playable bank through the extended cache on the five-area nightly."""
import json
from unittest.mock import patch
import compile_gb_music_1214 as G
import compose_celeste_host_1214 as H
import celeste_five_areas_1214 as F
import run_music_select_1214 as R
I,S=R.I,R.S
PIN='0be7153cb346181af23a49078c30c265d10775258cdc185017627fd8f5d8cac5'
STAR='810e3b39422327ae0e3ba8eb483d99d54775379833746fcdfc735e59c5806802'
CF_SETS='5bdad8fcb95f4cb9b6b30a7c316942ffe35e216f7241857b460ec84ab7912b33'
OUT=S.ROOT/'build/stage-gb-1214'

def prior(raw):
    # Recover the pre-Celeste baseline in memory. A matching digest proves
    # that all screened CHR tails and selector addresses stayed unchanged.
    if S.H(raw)=='6074f145eb60d3b1b4de25dc04e5da471e9607044dc4a77ad5710a28d1d6476f':
        import roll_music_1214 as Roll
        raw=Roll.build(raw,reverse=True)
    if S.H(raw)==CF_SETS:
        import cf_area_sets_1214 as CF
        raw=CF.build(raw,reverse=True)
    assert S.H(raw) in (PIN,STAR)
    with patch.object(H,'OUT',OUT):
        a,b,*_=H.original_banks()
    packed=S.encode(a)+S.encode(b)
    data=bytearray(raw)
    for p,start in S.STARTS.items():
        pos=S.CHR+p*1024+start
        n=1024-start
        data[pos:pos+n]=packed[:n].ljust(n,b'\0')
        packed=packed[n:]
    assert not packed and S.H(data)==I.PIN
    return bytes(data)

def test(raw,*,mount=False):
    base=prior(raw)
    plan=json.loads((S.ROOT/'docs/qa/music-packing-screened-1214.json').read_bytes())
    assert S.H(base)==plan['parent']
    G.test(base)
    player,entry,writes=G.fixture()
    payload=S.encode(player)
    pages=[tuple(x) for x in plan['pages']]
    first,second=pages[2],pages[1]
    other=[x for x in pages if x not in (first,second)]
    starts=other+[(p,o+160)for p,o in other[:3]]
    directory=[(1,[x])for x in starts]+[(1,[first,second])]
    obj=R.C.assemble(directory)
    with patch.object(I,'PIN',S.H(raw)):
        image,z=R.L.build(raw,obj)
    rows,new=R.P.proposed(base)
    assert R.P.M.read_rows(raw)==R.P.M.read_rows(base)
    data=bytearray(R.P.M.apply(image,R.P.M.make(image,rows+new)['records']))
    occupied=set()
    for (_,parts),tag in zip(directory,I.EXTRA,strict=True):
        blob=payload if tag==I.EXTRA[-1] else S.encode(bytes([tag])*8192)
        for p,start in parts:
            pos=S.CHR+p*1024+start
            frag,blob=blob[:1024-start],blob[1024-start:]
            extent=set(range(pos,pos+len(frag)))
            assert frag and not occupied&extent and not any(data[pos:pos+len(frag)])
            data[pos:pos+len(frag)]=frag
            occupied.update(extent)
        assert not blob
    m=I.machine(bytes(data),obj)
    celeste=F.decode(raw)
    for target in [*range(8,17),6,16,2,16,7,16,6]:
        I.run(m,target)
        if target==6:assert tuple(map(bytes,m[0].ram[5:7]))==celeste
        if target>=8:
            expect=player if target==16 else bytes([I.EXTRA[target-8]])*8192
            assert bytes(m[0].ram[5])==expect
    if mount:return bytes(data),entry,z
    return dict(parent=S.H(raw),restored=S.H(base),sizes={k:len(v)for k,v in obj['images'].items()},
                entry=entry,encoded=len(payload),pages=[first,second],player=S.H(player),
                scope='Private CPU cold loads, synthetic score and 8 markers. No live audio dispatch or release.')
if __name__=='__main__':
    result=test(S.ROM.read_bytes())
    print(result)
    (OUT/'proof.json').write_text(json.dumps(result,indent=2)+'\n')
