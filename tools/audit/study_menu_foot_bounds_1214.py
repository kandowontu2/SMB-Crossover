"""Measure actual initialized menu OAM tile boxes versus opaque feet for101."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import audit_lives_portraits_1214 as I
import qualify_empty_actor_music_m0_1214 as F

T,N=I.T,I.T.N
H=lambda b:sha256(b).hexdigest()


def run(output):
    raw=I.ROM.read_bytes();source=json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())['all_roster_palette_preview_pair_v2_1214']
    assert source['parent_SHA256']==H(raw)
    groups={}
    for name,row in source['rows'].items():groups.setdefault(row['slot'],[]).append((row['select_cycle'],name))
    rows=[]
    with T.context(),patch.object(T.W,'ControllerBus',F.P.Bus64),patch.object(N,'Bus',F.P.Bus64),\
         patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for slot,names in sorted(groups.items()):
            m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),slot)
            for cycle,name in sorted(names):
                if cycle:T.Q.P.O.UI.key(m,32)
                assert T.Q.P.O.UI.menu_name(m)[0]==name
                F.P.normal_nmi(m);pixels=I.pixel_summary(m)
                assert pixels['pixel_bounds']==source['rows'][name]['bounds'],('Current bound preview drift',name,pixels['pixel_bounds'],source['rows'][name]['bounds'])
                parts=pixels['parts'];bottom=max(p['OAM_Y']+16 for p in parts)
                values={n:N.get(m,n)for n in('SelectedCharacter','CrossoverMenuIndex','MarioVariant','ProtoVariant','TnVariant','VvVariant','Cv3Variant','FmAlts','FmGroups','Player_Y_Position')if n in m.bundle['syms']}
                rows.append(dict(name=name,slot=slot,cycle=cycle,opaque_bounds=pixels['pixel_bounds'],
                    tilebox_bottom=bottom,transparent_bottom_padding=bottom-pixels['pixel_bounds']['bottom_inclusive'],
                    desired_opaque_delta=199-pixels['pixel_bounds']['bottom_inclusive'],
                    delta_if_tilebox199=199-bottom,selector=values,
                    OAM_parts=[dict(slot=p['slot'],Y=p['OAM_Y'],tile=p['tile'],attr=p['attributes'],X=p['X'])for p in parts]))
            print('MENU_FEET_SLOT',slot,len(names),flush=True)
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        rows=rows,transparent_padding_histogram=dict(Counter(r['transparent_bottom_padding']for r in rows)),
        target_opaque_bottom_inclusive=199,code_changes=0)
    path=output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Menu_all101_foot_bounds_1214']=q
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('MENU_FEET_ALL101',q['transparent_padding_histogram'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
