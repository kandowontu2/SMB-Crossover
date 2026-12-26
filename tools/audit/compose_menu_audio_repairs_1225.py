"""Three disjoint menu/audio repairs; exact recorded inverse, no new leases."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_options_cursor_and_bgm_flags_1225 as Options
import compose_dk_roster_spacing_1225 as DK
import plan_celeste_dmc_entry_1225 as Celeste

ROOT=Path(__file__).resolve().parents[2]
PIN=Options.PIN
H=lambda b:sha256(b).hexdigest()
LAYOUT=ROOT/'docs/qa/menu-audio-repairs-layout-1225.json'
SOURCES={
    'tools/audit/study_options_cursor_and_bgm_flags_1225.py':'043e8ddd2708f216220aa3ba16077898bafa443538fa87b009976b4422dd6e26',
    'tools/audit/compose_dk_roster_spacing_1225.py':'2a9e31ca10c144d92a0f8a4e3fa975c8d4a339ba7110355fec570b25bd1dc845',
    'tools/audit/plan_celeste_dmc_entry_1225.py':'e7c232999e1069042ecaace62e22bb2d75c42b2f725d8ccbd8d367abfe292c42',
}


def apply(raw,records,reverse=False):
    out=bytearray(raw);last=0
    for row in sorted(records,key=lambda r:r['offset']):
        at=row['offset'];a,b=(row['after'],row['before'])if reverse else(row['before'],row['after'])
        assert last<=at and len(a)==len(b)and out[at:at+len(a)]==a
        out[at:at+len(a)]=b;last=at+len(a)
    return bytes(out)


def plan(raw):
    assert H(raw)==PIN
    for source,digest in SOURCES.items():assert H((ROOT/source).read_bytes())==digest,source
    groups=[]
    groups.append([dict(offset=r['offset'],before=r['before'],after=r['after'],role=r['role'],owner='Options and exact-A BGM guard')for r in Options.records(raw)])
    groups.append([dict(offset=at,before=a,after=b,role='DK roster stream/cursor spacing',owner='DK roster')for at,a,b in DK.RECORDS])
    music,archive=Celeste.local_records(raw)
    groups.append([dict(r,owner='Celeste whole audio entry')for r in music])
    records=[r for group in groups for r in group]
    image=apply(raw,records)
    assert apply(image,records,True)==raw
    left=raw
    for group in groups:left=apply(left,group)
    right=raw
    for group in reversed(groups):right=apply(right,group)
    assert left==right==image and image[:16]==raw[:16]
    assert image[1048592+740*1024:1048592+756*1024]==raw[1048592+740*1024:1048592+756*1024]
    q=dict(passed=True,source_only=True,qualified=False,installed=False,parent_SHA256=PIN,candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),sources=SOURCES,records_disjoint=True,exact_inverse=True,
        reverse_order_composition_exact=True,header_literal=True,Celeste_and_joint_reserved_pages_literal=True,
        no_new_ROM_or_RAM_allocation=True,archive=archive,
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'],owner=r['owner'])for r in records])
    return image,q


def compose(raw):return plan(raw)[0]


def inverse(image):
    q=json.loads(LAYOUT.read_bytes());assert q['source_SHA256']==H(Path(__file__).read_bytes())
    records=[dict(offset=r['offset'],before=bytes.fromhex(r['before_hex']),after=bytes.fromhex(r['after_hex']))for r in q['records']]
    assert H(image)==q['candidate_SHA256']
    raw=apply(image,records,True)
    assert H(raw)==PIN and compose(raw)==image
    return raw


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image,q=plan(raw);LAYOUT.write_text(json.dumps(q,indent=2)+'\n')
    assert inverse(image)==raw
    p=a.output/'receipt.json';p.write_text(json.dumps(dict(layout=q,layout_SHA256=H(LAYOUT.read_bytes())),separators=(',',':'))+'\n')
    print('MENU_AUDIO_LAYOUT',q['candidate_SHA256'],len(q['records']),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
