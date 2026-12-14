"""Plan remaining music identities in memory without exposing fallback tracks."""
import json,itertools
from shared_decode_music_1214 import S,PIN
M=S.M.Menu
OUT=S.ROOT/'build/music-variants-1214'
# Key, live selector, existing cue-profile index. These are provisional
# profiles for measuring capacity, not a claim that native effects are wired.
PLAN={'GETSU FUMA':('cv',0x5fe7,9),'SHINOBI':('alts',0x5fe5,19),
      'JAY MCCRAY':('menu',0x730b,26),'STEVE HERMANN':('menu',0x730b,26),
      'MR GIMMICK':(None,0,0),'SONIC':('form',0x5ffe,0),'SUPER SONIC':('form',0x5ffe,0)}
def label(r):
    return ''.join(chr(48+b if b<10 else 55+b) if b<36 else ' ' for b in r['name']).strip()
def proposed(raw):
    obs=json.loads((S.ROOT/'docs/qa/music-variants-1214.json').read_bytes())
    assert S.H(raw)==obs['parent']==PIN
    rows=list(M.read_rows(raw))
    assert len(rows)==68
    result=[]
    for name,(field,pointer,index) in PLAN.items():
        menu,start,end=obs['samples'][name]
        assert start==end
        value=end[field] if field else 0
        result.append(rows[index]|dict(name=S.M.JR.Labels.tiles(name),raw_id=end['raw'],
                      variant_pointer=pointer,variant_value=value))
    return rows,result
def test(raw):
    rows,new=proposed(raw)
    assert list(map(label,new))==list(PLAN)
    assert label(rows[19])=='RYU'
    known=[label(r) for r in rows]
    assert not set(known)&set(PLAN)
    assert known.count('GB PIT')==known.count('ROLL')==1
    assert M.apply(raw,M.make(raw,rows)['records'])==raw
    for count in range(8):
        for subset in itertools.combinations(new,count):
            testrows=rows+list(subset)
            ptrs=list(dict.fromkeys(r['variant_pointer'] for r in testrows))
            upper=M.variant_partition(ptrs,testrows)
            assert len(set(ptrs)-upper)==16
    free=[]
    for count in range(8):
        allrows=rows+new[:count]
        pack=M.make(raw,allrows)
        image=M.apply(raw,pack['records'])
        assert list(M.read_rows(image))==allrows
        assert M.music(image)==M.music(raw)
        ice=M.off(99,0xad80)
        assert image[ice:ice+320]==raw[ice:ice+320]
        free.append(pack['metadata']['free_bytes'])
    return dict(parent=PIN,rows=len(allrows),remaining_bytes=free,selector_subsets=128,
                identities=[dict(name=label(r),raw=r['raw_id'],pointer=r['variant_pointer'],value=r['variant_value']) for r in new],
                scope='Dry run only. Existing effect profiles are sizing estimates. No extra selectable rows installed or native music inferred.')
if __name__=='__main__':
    result=test(S.ROM.read_bytes())
    print(result)
    OUT.mkdir(exist_ok=True)
    (OUT/'layout.json').write_text(json.dumps(result,indent=2)+'\n')
