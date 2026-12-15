"""Snapshot compact, qualified UI proof namespaces; no ROM or capture copies."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    names_path=Path('build/shared-attribute-render-1214/receipt.json')
    names=json.loads(names_path.read_bytes())
    keys=('roster_canonical_names_1214','roster_canonical_final_1214','roster_canonical_portrait_relay_lift_1214')
    selected={k:names[k]for k in keys}
    assert selected[keys[1]]['source_qualified']
    native_path=Path('build/global-lag-1214/dispatch.json');native=json.loads(native_path.read_bytes())
    names_sha='f159cf21e895b3d1a139280c8596cf275e9acffae7c186e5885250fe7564665e'
    rows=native['lives_native'][names_sha]
    assert len(rows)==101
    def trim(tiles):
        tiles=list(tiles)
        while tiles and tiles[0]==36:tiles.pop(0)
        while tiles and tiles[-1]==36:tiles.pop()
        return tiles
    checked={}
    for name,row in rows.items():
        state=row['receipt']['qm'];menu=state['menu_name_tiles'];top=state['lives']['top_name_row']
        assert trim(menu)==trim(top[:18]),name
        checked[name]=dict(passed=True,exact_padding=menu==top[1:17],images_SHA256=[im['SHA256']for im in row['images']])
    zelda=native['ZeldaII_workspace_native_1214']
    assert zelda['original_NSF_comparison']['passed']
    result=dict(installed=False,source_names=selected,native_names=dict(candidate=names_sha,identities=101,rows=checked),
        ZeldaII_native=dict(parent=zelda['parent'],candidate=zelda['candidate'],comparison=zelda['original_NSF_comparison']),
        input_aggregates={str(p):sha256(p.read_bytes()).hexdigest()for p in(names_path,native_path)},
        selected_names_namespace_SHA256=sha256(json.dumps(selected,sort_keys=True).encode()).hexdigest(),
        selected_native_names_namespace_SHA256=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest(),
        scope='Names and Zelda II source/native checkpoints. Broader portrait fixes, loading splash and revised BGM browser remain unfinished; no delivered UI claim.')
    dispatch_path=Path('build/metal-warm-header-1214/receipt.json')
    audio_path=Path('build/ff-main-hot-lag-1214/receipt.json')
    dispatch=json.loads(dispatch_path.read_bytes());audio=json.loads(audio_path.read_bytes())
    guard={key:dispatch[key]for key in('character_select_atomicity_1214','menu_chr_atomicity_component_1214')}
    assert all(v['source_qualified']for v in guard.values())
    result['menu_atomicity_source']=guard
    result['menu_right_silhouettes_source']=audio['Menu_right_silhouettes_1214']
    result['input_aggregates'].update({str(p):sha256(p.read_bytes()).hexdigest()for p in(dispatch_path,audio_path)})
    result['scope']='Qualified names101, Zelda II original-driver comparison, interrupted menu CHR guard and two exclusive silhouette corrections. Native integration scope is recorded separately; organized BGM portraits and walking preview remain unfinished. No delivered UI claim.'
    args.output.mkdir(exist_ok=True)
    (args.output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Qualified names101 and ZeldaII1440 ticks checkpointed; no images or ROM copies')


if __name__=='__main__':main()
