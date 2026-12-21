"""Bind only the shared publisher improvement to exact source/native evidence."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import component_shared_chr_deadline_1221 as Component

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
CHILD='4fe12d5a196c5bec477d359ac3d7cf016c4928a2e7480ce677577dbb08dbe04a'


def run(out):
    raw=Component.Deadline.ROM.read_bytes();assert H(raw)==PIN
    image=Component.compose(raw);assert H(image)==CHILD and Component.inverse(image,raw)==raw
    start=16+62*8192+0xd3;end=start+129
    assert raw[:start]==image[:start] and raw[end:]==image[end:] and raw[start:end]!=image[start:end]
    source_path=ROOT/'build/menu-nmi-copy-publish-1215/receipt.json'
    data=source_path.read_bytes();source=json.loads(data)
    assert source_path.read_bytes()==data
    assert source['qualified_components'] and source['publisher_units']['passed']
    assert source['publisher_units']['cases']==72960 and source['actual_menu_NMI']['passed']
    manifest=source['source_acceptance_manifest'];assert manifest['parent_SHA256']==PIN
    sources=dict(manifest['dependency_hashes'])
    for module in(Component,):sources[str(Path(module.__file__).relative_to(ROOT))]=H(Path(module.__file__).read_bytes())
    for name in('probe_jay_roster_menu_1215.py','probe_lives_shared_controls_1221.py','probe_shared_chr_bgm_1221.py',Path(__file__).name):
        path=ROOT/'tools/audit'/name;sources[str(path.relative_to(ROOT))]=H(path.read_bytes())
    for path,digest in sources.items():assert H((ROOT/path).read_bytes())==digest,path
    proofs={};observed={}
    for name in('shared-chr-menu-1221','shared-chr-lives-1221','shared-chr-bgm-1221'):
        src=ROOT/'build'/name/'receipt.json';blob=src.read_bytes();q=json.loads(blob)
        assert q['passed'] and q['parent_SHA256']==PIN and q['candidate_SHA256']==CHILD,name
        dest=ROOT/'docs/qa'/(name+'.json');dest.write_bytes(blob)
        proofs[str(dest.relative_to(ROOT))]=H(blob);observed[name]=q
    menu,lives,bgm=(observed[n]for n in('shared-chr-menu-1221','shared-chr-lives-1221','shared-chr-bgm-1221'))
    assert menu['expected_samples']==505 and not any(menu['indicators'].values())
    assert len(lives['controls'])==7 and all(q['baseline_display_exact']for q in lives['controls'].values())
    assert bgm['samples']==576 and not any(bgm['counters'].values())
    dest=ROOT/'docs/qa/menu-nmi-copy-publish-1215.json';dest.write_bytes(data)
    proofs[str(dest.relative_to(ROOT))]=H(data)
    result=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=PIN,image_SHA256=CHILD,
        changed_span=dict(physical_PRG=62,CPU_half_open=[0xa0d3,0xa154],file_half_open=[start,end],bytes=129,
            preimage_hex=raw[start:end].hex(),replacement_hex=image[start:end].hex()),
        exact_inverse=True,new_ROM_RAM_allocation=False,ROM_output_files=0,
        sources=[dict(path=k.replace('\\','/'),SHA256=v)for k,v in sources.items()],proofs=proofs,
        verification=dict(source_cases=72960,character_menu_inputs=505,held_BGM_inputs=576,
            lives_controls=list(lives['controls']),native_lives_images_names_intervals_unchanged=True,
            all_ordered_mapper_writes_and_public_AXYP_SP_preserved=True),
        delivery_scope='Only the shared CHR publisher. Cooperative loading, music staging and other private trials excluded.',
        remaining=['Install and test the actual Downloads path, then update the same public tester file and verify its bytes.',
            'Loading/exit lag work remains open; no zero-lag gameplay or faster cooperative loader claim.'])
    out.mkdir(parents=True,exist_ok=True)
    blob=(json.dumps(result,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(blob);(ROOT/'docs/qa/shared-chr-deadline-qualification-1221.json').write_bytes(blob)
    print('SHARED_CHR_QUALIFIED',CHILD,len(result['sources']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
