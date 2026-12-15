"""Final child overlay/inverse closure and affected BGM producer checks."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,itertools
import compose_ui_delivery_checkpoint_1215 as Delivery
import qualify_lives_ui_integration_1215 as Prior

H=lambda b:sha256(b).hexdigest()
off=Prior.off

def closure(raw,core,image):
    assert Delivery.inverse(image)==raw
    steps=(('ThomasPalette',Delivery.Thomas.compose),('RogueFunding',Delivery.RogueFunding.compose),
        ('RoguePalette',Delivery.Rogue.compose),('CFPrefix',Delivery.CF.compose))
    previous=core;footprints={};models={}
    for name,apply in steps:
        model=apply(previous);assert apply(model)==model
        footprints[name]={i for i,(a,b)in enumerate(zip(previous,model))if a!=b};models[name]=model;previous=model
    assert previous==image
    child_tail=set(range(off(121,Delivery.RogueFunding.TAIL),off(121,Delivery.RogueFunding.END)))
    overlaps=[]
    for a,b in itertools.combinations(footprints,2):
        hit=footprints[a]&footprints[b]
        if hit:
            assert {a,b}=={'RogueFunding','RoguePalette'}and hit<=child_tail
            overlaps.append(dict(parents=[a,b],overlapping_changed_bytes=len(hit),nested29_tail=True))
    Names=Delivery.Core.Ready.Names
    spans=((3,Names.PREFIX,49),(3,Names.ENTRY,3),(66,Names.WORKER,16),(66,Names.WORKER+100,138),
        (111,Names.AUX,158),(111,0xbf98,34))
    for bank,pc,size in spans:assert core[off(bank,pc):off(bank,pc)+size]==image[off(bank,pc):off(bank,pc)+size]
    before=Prior.R.Probe.I.Current.Cadence.Previous.roster(core)
    after=Prior.R.Probe.I.Current.Cadence.Previous.roster(image);assert before==after and len(after)==101
    assert core[Delivery.CF.AT+512:]==models['RoguePalette'][Delivery.CF.AT+512:]
    assert image[:Delivery.CF.AT]==models['RoguePalette'][:Delivery.CF.AT]
    assert image[Delivery.CF.AT+512:]==models['RoguePalette'][Delivery.CF.AT+512:]
    assert core[off(66,0xbb30):off(66,0xbde0)]==image[off(66,0xbb30):off(66,0xbde0)],'Budget/admission/normalizer literal'
    assert core[off(99,0xa000):off(99,0xa000)+8192]==image[off(99,0xa000):off(99,0xa000)+8192],'Complete373 Delta/Fence A99 literal'
    assert core[off(116,0xc000):off(116,0xc000)+8192]==image[off(116,0xc000):off(116,0xc000)+8192],'Complete header/HUD C116 literal'
    assert core[off(127,0xe4d7):off(127,0xe508)]==image[off(127,0xe4d7):off(127,0xe508)],'Fence/Atomic E leaves literal'
    return dict(passed=True,exact_inverse_to_a9=True,all101_tuple_catalog_literal=True,
        child_changed_bytes={n:len(v)for n,v in footprints.items()},overlaps=overlaps,
        ordering='Core thenThomasPalette thenRogueFunding thenRoguePalette thenCF; inverse exactly reversed. Rogue29B tail is an explicit parent/child dependency, not a commutation claim.',
        live_canonical_name_spans_literal=[list(v)for v in spans],complete_A99_C116_and_menu_normalizers_fence_atomic_literal=True,
        canonical9_tail_scope='Rogue uses only retired A3B6..<A3BF; live canonical138B ends atA3B6 and is literal.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--bgm',action='store_true');a=ap.parse_args()
    raw=Prior.Life.I.ROM.read_bytes();parent=Delivery.Core.UI.compose(raw);core=Delivery.Core.compose(raw);image=Delivery.compose(raw)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());previous=outer['Lives_UI_integration_BGM_budget_1215']
    assert previous['passed']and previous['candidate_SHA256']==H(core)and len(previous['rows'])==75
    sources=(__file__,Delivery.__file__,Delivery.Core.__file__,Delivery.Thomas.__file__,Delivery.RogueFunding.__file__,Delivery.Rogue.__file__,Delivery.CF.__file__,Prior.__file__)
    bindings={str(Path(p)):H(Path(p).read_bytes())for p in sources}
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(parent),core_SHA256=H(core),candidate_SHA256=H(image),sources=bindings,
        reused_Core75_source=previous['source_SHA256'],rows={})
    outer['UI_delivery_overlay_source_1215']=q
    def save(rows):q['rows']=rows;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    q['closure']=closure(raw,core,image);save({});print('UI_DELIVERY_OVERLAY_STATIC',H(image),flush=True)
    if a.bgm:
        # Rogue shares the authored Samus music row; the actual75-row
        # directory has no separate Rogue identity to fabricate here.
        names={'MARIO','SAMUS ARAN','THOMAS','BURNS','SMITH','IRON','BEANS'}
        indices=[int(i)for i,row in previous['rows'].items()if row['phases'][0]['name']in names]
        assert len(indices)==7,(indices,names)
        q['rows']=Prior.bgm(parent,image,save,indices)
        for key,row in q['rows'].items():
            expected=previous['rows'][key]['phases']
            assert row['phases']==expected,('Final child BGM producer/queue/deadline changed',key,row['phases'],expected)
        q['final_affected_BGM_rows']=indices
        q['unchanged_Core_remaining_rows_reused']=75-len(indices)
    assert all(H(Path(p).read_bytes())==h for p,h in bindings.items()),'Frozen source files changed during run'
    q['passed']=True;save(q['rows']);print('UI_DELIVERY_OVERLAY_PASS',H(image),flush=True)

if __name__=='__main__':main()
