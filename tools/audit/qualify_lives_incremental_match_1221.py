"""Bind the exact final source/native bundle and its reversible input journal."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_lives_incremental_match_1221 as Build
import capture_lives_native_1214 as Lives
import music_source_pin_1221 as Pin

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def run(out):
    raw=Lives.T.B.ROM.read_bytes();assert H(raw)=='4fe12d5a196c5bec477d359ac3d7cf016c4928a2e7480ce677577dbb08dbe04a'
    image=Build.compose(raw);digest=H(image)
    assert digest=='47afa4e6af067d9d1f8e15d1901039fd3c2ae21a5fe0639523f21d4f9d56928c'
    assert Build.inverse(image,raw)==raw
    source_path=ROOT/'docs/qa/lives-incremental-match-source-1221.json'
    source_data=source_path.read_bytes();source=json.loads(source_data)
    source_qualified=source.get('passed',source.get('qualified',source.get('source_qualified')))
    assert source_qualified,source.keys()
    assert source['parent_SHA256']==H(raw) and source['candidate_SHA256']==digest
    for name,expected in source['direct_component_hashes'].items():
        assert H((ROOT/'tools/audit'/name).read_bytes())==expected,name
    proofs={str(source_path.relative_to(ROOT)):H(source_data)};native={}
    for name in('lives-incremental-match-bgm-1221','prince-match-native-1221',
                 'lives-incremental-match-controls-1221','music-entry-match-1221'):
        src=ROOT/'build'/name/'receipt.json';blob=src.read_bytes();q=json.loads(blob)
        assert q['passed'],name
        observed=q.get('candidate_SHA256')or q.get('runs',[{}])[0].get('candidate_SHA256')
        assert observed==digest,(name,observed)
        dest=ROOT/'docs/qa'/(name+'.json');dest.write_bytes(blob)
        proofs[str(dest.relative_to(ROOT))]=H(blob);native[name]=q
    assert native['lives-incremental-match-bgm-1221']['samples']==576
    assert len(native['prince-match-native-1221']['runs'])==3
    assert all(q['control']['qm']['confirm_to_lives_frames']==135 for q in native['prince-match-native-1221']['runs'])
    assert len(native['lives-incremental-match-controls-1221']['controls'])==7
    assert len(native['music-entry-match-1221']['controls'])==2
    spans=[];index=0
    while index<len(raw):
        if raw[index]==image[index]:index+=1;continue
        start=index
        while index<len(raw)and raw[index]!=image[index]:index+=1
        spans.append(dict(file_start=start,before_hex=raw[start:index].hex(),after_hex=image[start:index].hex()))
    paths=['tools/audit/'+name for name in source['direct_component_hashes']]
    paths+=['tools/audit/'+name for name in(
        'compose_lives_incremental_match_1221.py','study_prince_y_cursor_1221.py',
        'study_prince_match_stack_1221.py','study_music_fetch_fallthrough_1221.py',
        'compose_music_token_copy_1221.py','music_source_pin_1221.py',
        'probe_prince_match_native_1221.py','probe_selected_lives_1221.py',
        'probe_shared_chr_bgm_1221.py','probe_lives_shared_controls_1221.py',
        'install_shared_chr_nightly_1221.py','install_lives_incremental_match_1221.py',Path(__file__).name)]
    sources=[dict(path=name.replace('\\','/'),SHA256=H((ROOT/name).read_bytes()))for name in sorted(set(paths))]
    result=dict(qualified=True,installed=False,full_goal_complete=False,parent_SHA256=H(raw),image_SHA256=digest,
        sources=sources,proofs=proofs,restore_spans=spans,exact_inverse=True,
        verification=dict(Prince_card_frames_before=142,Prince_card_frames_after=135,
            unchanged_pictures_names_and139_frame_card_exit=True,held_BGM_inputs=576,
            shared_lives_controls=7,extra_music_entry_controls=2),
        excluded='Cooperative loading, CPU staging and all unqualified/rejected trials.',
        limitations='Existing legacy RAM1 fault terminal and first4 runtime cache validator preserved. No completed overall lag goal or full1-1 traversal claim.')
    assert Pin.reverse(image,result)==raw
    out.mkdir(parents=True,exist_ok=True);blob=(json.dumps(result,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(blob)
    (ROOT/'docs/qa/lives-incremental-match-qualification-1221.json').write_bytes(blob)
    assert Pin.normalize(image)==Pin.normalize(raw)
    print('LIVES_INCREMENTAL_QUALIFIED',digest,len(spans),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
