"""Compare the compact menu with the installed Goku previews."""
from unittest.mock import patch
import json
import component_compact_music_menu_1213 as Compact
from run_music_directory_1213 import B,H,M,OUT,PIN

def verify(image,raw,target):
    assert H(raw)==PIN
    old=M.head(raw)
    expected=M.expected_effects(raw)
    assert Compact.read_rows(image)==Compact.read_rows(raw,False)
    with patch.object(M,'head',return_value=old),patch.object(M,'expected_effects',return_value=expected):
        result=M.run(image,target)
    prior=json.loads((Compact.ROOT/'docs/qa/goku-delivery-1213.json').read_bytes())['menu']
    for group in ('music','SFX'):
        for a,b in zip(prior[group],result[group],strict=True):
            for key in a:
                if key!='max_NMI_cycles':
                    assert a[key]==b[key],(group,key,a[key],b[key])
    return result

if __name__=='__main__':
    raw=B.ROM.read_bytes()
    image=Compact.compose(raw)
    shared=B.SHARED/'candidate.nes'
    assert shared.read_bytes()==raw and not B.check(B.ROM)['matching_patch_files']
    proof=json.loads((OUT/'candidate.json').read_bytes())
    assert proof['candidate']==H(image)
    try:
        shared.write_bytes(image)
        proof['previews']=verify(image,raw,shared)
        (OUT/'candidate.json').write_text(json.dumps(proof)+'\n')
    finally:
        shared.write_bytes(raw)
        assert shared.read_bytes()==B.ROM.read_bytes()==raw
