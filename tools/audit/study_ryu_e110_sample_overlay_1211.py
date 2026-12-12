"""Conditional769B NG/E110 geometry on exact current bytes; no ROM output."""
from pathlib import Path
import json

import close_ryu_dmc_descriptors_v2_1211 as Closure
import component_ryu_real_mixer_1211 as R

ROOT,H,Joint=R.ROOT,R.H,R.Joint
OUT=ROOT/'build/ryu-e110-overlay-1211/receipt.json'
CLOSURE_SHA='680b8f84a17de1d4c02f5a2607da583d28b996524077d0944fdf50edda076293'


def main():
    cp=ROOT/'build/ryu-dmc-closure-v2-1211/receipt.json';assert H(cp.read_bytes())==CLOSURE_SHA
    qd=json.loads(cp.read_bytes());assert qd['passed']and qd['writer_stopped']
    raw=Joint.ROM.read_bytes();p=R.program();samples=Joint.sample_layout()
    off=R.FF.off;before=raw[off(110,0xe000):off(110,0xe000)+8192];after=bytearray(before)
    image=p['sample_image'];assert len(image)==1024
    assert qd['sample_proposal']['source_physical_half_open']==[0xc00,0xf01]
    used=image[:769];after[0x1980:0x1c81]=used
    assert after[:0x1980]==before[:0x1980]and after[0x1c81:]==before[0x1c81:]
    protected=[]
    for token,row in samples['SMB3'].items():
        if row['bank']!=110:continue
        lo=row['CPU']&8191;hi=lo+row['bytes'];assert hi<=0x1941
        assert bytes(after[lo:hi])==row['data']==before[lo:hi]
        protected.append(dict(token=token,CPU_half_open=[row['CPU'],row['CPU']+row['bytes']],SHA256=row['SHA256']))
    kirby=samples['Kirby'];assert kirby['bank']==109
    assert raw[off(109,kirby['CPU']):off(109,kirby['CPU'])+kirby['bytes']]==kirby['data']
    descriptors=[]
    for row in qd['all65_original_songs']['DMC_descriptors']:
        source=row['source_CPU_half_open'];start=(row['address4012']+0xf6)&255
        first=0xc000+64*start;count=row['bytes'];assert 0xf980<=first and first+count<=0xfc81
        sample=bytes(after[first&8191:(first&8191)+count]);assert H(sample)==row['sample_SHA256']
        descriptors.append(dict(command=row['command'],old4012=row['address4012'],new4012=start,
            E110_CPU_half_open=[first,first+count],bytes=count,SHA256=H(sample)))
    bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(R.__file__),Path(Closure.__file__),cp,Path(Joint.__file__))}
    q=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,writer_stopped=True,lease_granted=False,
        bindings=bindings,current_ROM_SHA256=H(raw),E110_before_SHA256=H(before),E110_proposed_SHA256=H(after),
        published_bytes=769,overlay_CPU_half_open=[0xf980,0xfc81],used_union_SHA256=H(used),
        retained_full1024B_source_image_SHA256=H(image),full1024B_raw_copy_elsewhere_required=True,
        unused255B_not_retired=True,additional_physical_duplicate_bytes=769,
        real_mixer_payload_plus_duplicate_bytes=21123,remaining34366B_family10_fund_before_host=13243,
        all_bytes_outside_overlay_exact=True,FC81_through_FD80_unchanged=True,FD61_through_FD80_unchanged=True,
        E110_SMB3_samples_unchanged=protected,E109_Kirby993B_unchanged=True,
        vectors_ED_entry_fixed_code_and_FD80_bridge_unchanged=True,all65_DMC_descriptors=descriptors,
        scope='Only sample byte geometry and retained literal aliases on the declared current ROM. Actual typed F6/Rg10 owner, SFX arbitration, E publishers and full sample lifetime/host/ISR/native remain unqualified.')
    for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('RYU_E110_GEOMETRY_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
