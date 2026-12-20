"""Record the private cooperative milestone without claiming a nightly."""
from pathlib import Path
from hashlib import sha256
import argparse
import json
import study_jay_pending_current_1215 as current
import check_jay_portrait_entry_1215 as entry
import audit_jay_font_readers_1215 as readers

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def run(out):
    raw=current.pending.Inputs.S.T.ROM.read_bytes()
    assert H(raw)==current.PARENT
    _,hits=readers.review(raw)
    assert not hits
    assert entry.check()==12288
    data=json.loads((ROOT/'build/global-lag-1214/dispatch.json').read_bytes())
    cf=data['lives_init_repeat'][H(raw)]['BURNS']
    assert [m['lives'] for m in cf['maps']]==[2,1,0]
    assert cf['cf_cache']['cold']==1 and cf['cf_cache']['retire']==0
    assert [e['lives'] for e in cf['cf_cache']['events'] if e['kind']=='cold']==[2]
    observations={}
    for name,file,portrait in (
        ('JAY MCCRAY','jay-portrait-native-1215.json','f17299c1f01dca8fc1c218ef1003d544e713d4b143ad6e7540955fc3c5a44348'),
        ('STEVE HERMANN','steve-portrait-native-1215.json','9fa78a04ecd01bde08251ddbd55a7a6921d6a924d59141c35c49802b527c6472')):
        record=json.loads((ROOT/'docs/qa'/file).read_bytes())
        r=record['receipt'];q=r['qm']
        assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
        assert record['image_hashes'][1]==portrait
        phases=q['controller_frame_phases']
        assert all(phases[n]['input_free_frames']==0 for n in ('loading_lives','visible_lives','stage'))
        assert q['jay_transport']['reads']>27000 and q['jay_transport']['visible_reads']==0
        observations[name]=dict(candidate_SHA256=r['ROM_SHA256'],phases=phases,
            portrait_SHA256=portrait,source_receipt=file,
            first_visible=q['first_hardware_visible_frame'])
    proof=dict(native_qualified=False,installable=False,installed_parent_SHA256=H(raw),
        private_native=observations,cf_three_lives=cf['cf_cache'],genuine_entry_cases=12288,
        remaining=['26 or27 missed frames before loading',
            'Several seconds of blank loading; no visible loading transport',
            'Complete CHR331 music and other reader closure',
            'Repeated-life, failure/retry, audio and broader native controls',
            'Other characters still need equivalent work'],
        scope='Private research. The initial font-sliced candidate omitted the portrait. Existing DisplayIntermediate is replayed after readiness. Both final screenshots match the established lives images exactly. No private ROM was delivered.')
    assert current.pending.Inputs.S.T.ROM.read_bytes()==raw
    out.mkdir(parents=True,exist_ok=True)
    (out/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('Private milestone recorded. Nightly unchanged.',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
