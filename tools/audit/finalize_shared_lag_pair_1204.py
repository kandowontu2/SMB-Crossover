"""Verify frozen component closures and the joint controls before delivery."""
from pathlib import Path
from hashlib import sha256
import json

import compose_shared_lag_pair_1204 as C

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-lag-pair-final-1204/receipt.json'
FILES={
 'FF':'docs/qa/ff-empty-contact-source-1204.json',
 'Rogue':'docs/qa/rogue-coin-walk-source-1204.json',
 'joint':'docs/qa/shared-lag-pair-models-1204.json',
 'private':'docs/qa/shared-lag-pair-private-native-1204.json',
}
PIN='c6dd7b4d91c5eb5b928efbcbfa92ec5c504931880c5490a8bed6c3e44194e4ba'
H=lambda b:sha256(b).hexdigest()


if __name__=='__main__':
    packets={};bindings={}
    for kind,name in FILES.items():
        p=ROOT/name;q=json.loads(p.read_bytes());assert q['passed'],kind
        packets[kind]=q
        if kind in('FF','Rogue'):
            assert q.get('qualification_complete')or q.get('source_qualified'),kind
            assert q['parent_SHA256']==C.PARENT
            assert isinstance(q.get('bindings'),dict)and q['bindings'],('Flat complete component bindings required',kind)
        if kind in('joint','private'):assert q['candidate_SHA256']==PIN
        for path,digest in q.get('bindings',{}).items():
            f=Path(path)if Path(path).is_absolute()else ROOT/path
            assert f.is_file()and H(f.read_bytes())==digest,('Fresh source binding',kind,path)
            key=f.resolve().as_posix()
            assert key not in bindings or bindings[key]==digest
            bindings[key]=digest
    assert packets['FF']['candidate_SHA256']==C.FF_IMAGE
    assert packets['Rogue']['candidate_SHA256']==C.Rogue.CANDIDATE
    assert not packets['private']['Downloads']
    assert len(packets['private']['cases'])==8
    assert set(packets['joint']['rows'])=={c['name']for c in packets['private']['cases']}
    # The joint model records three module bindings plus its own checker.
    for name,digest in packets['joint']['source_SHA256'].items():
        p=ROOT/name;assert H(p.read_bytes())==digest
        bindings[p.resolve().as_posix()]=digest
    checker=ROOT/'tools/audit/check_shared_lag_pair_models_1204.py'
    assert H(checker.read_bytes())==packets['joint']['checker_SHA256']
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==PIN and C.inverse(image)==raw
    for p in(Path(__file__),Path(C.__file__),Path(C.FF.__file__),Path(C.Rogue.__file__),checker):
        bindings[p.resolve().as_posix()]=H(p.read_bytes())
    assert all(H(Path(p).read_bytes())==v for p,v in bindings.items())
    q=dict(passed=True,source_CPU_only=True,Mesen=False,qualification_complete=True,
        parent_SHA256=C.PARENT,candidate_SHA256=PIN,construction=C.describe(raw),
        proofs={k:dict(path=v,SHA256=H((ROOT/v).read_bytes()))for k,v in FILES.items()},
        bindings=bindings,
        scope='Source-disjoint FF/Rogue composition, verified full individual ABI/ISR/reader/retired-frame closures and104 joint Main updates with scheduled normalNMI. Independent current cold construction is not a separately compared cold endpoint; joint NMI register endpoints are not separately compared. Native8 opening controls recorded separately; no full-stage/all-powerup/lag-free claim.',
        source_saved_cycles=dict(FF_empty=1455,Rogue_idle_Right=1039),
        native_scope='Private8 natural opening controls. Rogue14→11lag/64updates65frames; FF64lag/96frames unchanged. Samus/Mini/Mario0 sampledlag. Actual Downloads still pending.',
        ROM_files=0,checker_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JOINT_LAG_FINAL_SOURCE '+json.dumps(dict(passed=True,bindings=len(bindings),SHA256=H(OUT.read_bytes()))),flush=True)
