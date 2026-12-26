"""Exact local BGM avatar repairs over the delivered 4D9 nightly."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_menu_audio_repairs_1225 as Previous
import study_bgm_cold_oam_mode0_1225 as OAM
import study_bgm_celeste_colors_scoped_1225 as Colors

ROOT=Path(__file__).resolve().parents[2]
PARENT='4d9a296b983a9c87cd25ead15cad8a97029dd835c6139d1694c125423d4c7967'
H=lambda b:sha256(b).hexdigest()
LAYOUT=ROOT/'docs/qa/bgm-avatar-fix-layout-1225.json'
SOURCES={
    'tools/audit/study_bgm_cold_oam_mode0_1225.py':'72dcf52192dcfcdbae482762822d6d70909ae3f8f4bcf2797d1f60b5b8228ee2',
    'tools/audit/study_bgm_celeste_colors_scoped_1225.py':'a62d2e1c8c8368fc59464a3b117d0f9c4d941286e44ecf4cfcf1cc6ae49575c6',
}


def plan(raw):
    assert H(raw)==PARENT
    for file,digest in SOURCES.items():assert H((ROOT/file).read_bytes())==digest,file
    old=Previous.inverse(raw);assert H(old)==OAM.PIN==Colors.PIN
    rows=OAM.records(old)+Colors.records(old)
    image=Previous.apply(raw,rows)
    assert Previous.apply(image,rows,True)==raw
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    assert image[16+108*8192:16+109*8192]==raw[16+108*8192:16+109*8192]
    q=dict(passed=True,source_only=True,qualified=False,installed=False,parent_SHA256=H(raw),source_parent_SHA256=H(old),
        candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),sources=SOURCES,
        exact_inverse=True,no_new_allocation=True,all_CHR_and_header_literal=True,C108_literal=True,
        Mode0_only_OAM_DMA=True,Colors_only_Mode0_fresh_entry=True,
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in rows])
    return image,q


def compose(raw):return plan(raw)[0]


def inverse(image):
    q=json.loads(LAYOUT.read_bytes());assert q['source_SHA256']==H(Path(__file__).read_bytes())
    assert H(image)==q['candidate_SHA256']
    rows=[dict(offset=r['offset'],before=bytes.fromhex(r['before_hex']),after=bytes.fromhex(r['after_hex']))for r in q['records']]
    raw=Previous.apply(image,rows,True);assert H(raw)==PARENT and compose(raw)==image
    return raw


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();image,q=plan(raw)
    LAYOUT.write_text(json.dumps(q,indent=2)+'\n');assert inverse(image)==raw
    (a.output/'receipt.json').write_text(json.dumps(dict(layout=q),separators=(',',':'))+'\n')
    print('BGM_AVATAR_FIX_LAYOUT',q['candidate_SHA256'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
