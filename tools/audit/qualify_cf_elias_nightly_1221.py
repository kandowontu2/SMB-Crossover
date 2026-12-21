"""Bind exact CF480 source/native child without relabelling parent UI tests."""
from pathlib import Path
from hashlib import sha256
import argparse,json,sys
import component_cf_elias_current_1221 as C
import music_source_pin_1221 as Pin

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PARENT='3616aa3fd4bd9b929af2bc0230b79fe448f8d3d78be6d77187c992ccd7a92840'
CHILD='8474de84b684fb47ce6170526451964455ce2adead4cf0db69bb9ff794fd2a5c'

def run(out):
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
    raw=installed.read_bytes();assert H(raw)==PARENT
    image=C.compose(raw);assert H(image)==CHILD and C.inverse(image,raw)==raw
    proof_path=ROOT/'docs/qa/cf-elias-accumulator-qualification-1221.json'
    proof_blob=proof_path.read_bytes();proof=json.loads(proof_blob)
    assert proof['source_qualified']and proof['passed']and len(proof['stages'])==11
    assert all(q['passed']for q in proof['stages'].values())
    assert proof['composer_SHA256']==H(Path(C.E.__file__).read_bytes())
    assert proof['qualifier_SHA256']==H((ROOT/'tools/audit/qualify_cf_elias_accumulator_1221.py').read_bytes())
    assert len(proof['stages']['faults']['rows'])==5 and proof['stages']['callers']['cases']==14210
    native_path=ROOT/'docs/qa/cf-elias-native-1221.json'
    native_blob=(ROOT/'build/cf-elias-native-1221/receipt.json').read_bytes();native_path.write_bytes(native_blob)
    native=json.loads(native_blob)
    assert native['passed']and native['candidate_SHA256']==CHILD and native['parent_SHA256']==PARENT
    assert set(native['controls'])=={'BURNS','SMITH','IRON','BEANS'}
    assert all(q['qm']['confirm_to_lives_frames']==159 and q['baseline_display_exact']for q in native['controls'].values())
    at=C.E.AT
    assert raw[:at]==image[:at]and raw[at+480:]==image[at+480:]
    spans=[dict(file_start=at,before_hex=raw[at:at+480].hex(),after_hex=image[at:at+480].hex())]
    assert C.E.Frozen.Parent.AT==at
    canonical=Pin.normalize(raw);canonical_parent=C.E.Frozen.Parent.compose(canonical)
    assert H(canonical_parent)==proof['normalized_parent_SHA256']
    assert H(C.compose(canonical_parent))==proof['normalized_child_SHA256']
    assert C.inverse(C.compose(canonical_parent),canonical_parent)==canonical_parent
    dependencies={}
    for module in tuple(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if not name:continue
        path=Path(name).resolve()
        if path.suffix=='.py'and path.is_relative_to(ROOT):dependencies[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    for name in('qualify_cf_elias_nightly_1221.py','install_cf_elias_nightly_1221.py','qualify_cf_elias_accumulator_1221.py',
                 'probe_selected_lives_1221.py','probe_lives_shared_controls_1221.py','install_shared_chr_nightly_1221.py'):
        dependencies['tools/audit/'+name]=H((ROOT/'tools/audit'/name).read_bytes())
    result=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=PARENT,image_SHA256=CHILD,
        sources=[dict(path=name,SHA256=digest)for name,digest in sorted(dependencies.items())],
        proofs={proof_path.relative_to(ROOT).as_posix():H(proof_blob),native_path.relative_to(ROOT).as_posix():H(native_blob)},
        restore_spans=spans,exact_inverse=True,code_owner_bytes=480,
        all_other_bytes_literal=True,prefix_footer32_literal=True,archive_atlas_cookie07_and1280FF_retirement_preserved=True,
        timing=dict(source_cycles_saved=26340,CF_card_frames_before=160,CF_card_frames_after=159,fresh_native_actors=4),
        reused_scope='Parent3616 UI, other actors, boot source and all assets unchanged. Their tests retain parentSHA; no new505/576-run claim. Actual Downloads boot and all4CF launches still required.',
        excluded='Cooperative loaders, generic cold-music experiments and all unqualified trials. Full lag goal remains open.')
    assert Pin.reverse(image,result)==raw
    out.mkdir(parents=True,exist_ok=True);blob=(json.dumps(result,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(blob);(ROOT/'docs/qa/cf-elias-nightly-qualification-1221.json').write_bytes(blob)
    assert Pin.normalize(image)==Pin.normalize(raw)and installed.read_bytes()==raw
    print('CF_ELIAS_NIGHTLY_QUALIFIED',CHILD,len(dependencies),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
