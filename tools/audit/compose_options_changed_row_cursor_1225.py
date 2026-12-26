"""Pinned29B Options row+cursor child; no build-cache dependency on import.

Only three exact existing PRG envelopes change. Local inverse preserves
unrelated parent changes; source/native qualification remains separately bound.
"""
from hashlib import sha256

PARENT_4D9='4d9a296b983a9c87cd25ead15cad8a97029dd835c6139d1694c125423d4c7967'
PARENT_F149='f14993a8cdfd280dfda586c2a8f894736e85e6bc33a4efd2ce276ac3ad835499'
CHILD_4D9='df286e30864f4fff92e8ff78a73e5b0f6d8cb55837f9c03dbf3014f2d469c86b'
CHILD_F149='d8c642cfda285525b9064b3169c8c9e83001781167de67aa84c60cdd27504e09'
H=lambda b:sha256(b).hexdigest()
_HEX=(
 (171024,'a9218504a9658503a000adb87ef002a0162092bca9228504a9058503a02cade17ff002a0422092bca90485074c2fbc',
  '18a9218504a9658503acb87ef002a0162092bcb01fa9228504a9058503a02cade17ff002a0422092bcb009a9048507','Existing47B QueueOptionsprefix'),
 (542509,'ad087329b3f039adb97ec903f035c902f05bc900d00badb87e49018db87e4c46a7ade17f49018de17fa9008d6c01a9018d04018d6a01a9bc8d6d01a994205a01',
  'ad087329b3f039adb97ef014c903f033c902f059ade17f49018de17fa915d00aadb87e49018db87ea901388d6c01a9018d04018d6a01a9bc8d6d01a994205a01','Existing41B toggle+23B sharedcallunion'),
 (542475,'adb97eae0873e008f008186901c9044c10a738e90129038db97ea928d02f7e4c46a7',
  'adb97eae0873e008f008186901c9044c10a738e90129038db97ea92bd02f7e4c46a7','Existing34B deliverednavigation'),
)
RECORDS=tuple((at,bytes.fromhex(a),bytes.fromhex(b),role)for at,a,b,role in _HEX)
assert tuple(len(a)for at,a,b,role in RECORDS)==(47,64,34)


def local_records(raw):
    rows=[]
    for at,a,b,role in RECORDS:
        assert raw[at:at+len(a)]==a,('ExactOptionsrowpreimage',at,H(raw[at:at+len(a)]))
        rows.append(dict(offset=at,before=a,after=b,role=role))
    return rows


def apply(raw,rows,reverse=False):
    image=bytearray(raw);previous=0
    for r in sorted(rows,key=lambda r:r['offset']):
        at=r['offset'];a,b=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        assert previous<=at and len(a)==len(b)and image[at:at+len(a)]==a
        image[at:at+len(a)]=b;previous=at+len(a)
    return bytes(image)


def compose(raw):return apply(raw,local_records(raw))
def inverse(image):
    return apply(image,[dict(offset=at,before=a,after=b)for at,a,b,role in RECORDS],True)


def main():
    from pathlib import Path
    from unittest.mock import patch
    import argparse,json
    import compose_bgm_avatar_fix_1225 as BGM
    import plan_options_changed_row_cursor_1225 as Frozen
    import study_card_music_bpl_1225 as Store
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    installed=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert H(installed)==PARENT_F149
    raw=BGM.inverse(installed);assert H(raw)==PARENT_4D9
    rows=[]
    for parent,expected in((raw,CHILD_4D9),(installed,CHILD_F149)):
        image=compose(parent);study=Frozen.apply(parent,Frozen.local_records(parent))
        assert image==study and H(image)==expected and inverse(image)==parent
        assert image[:16]==parent[:16]and image[1048592:]==parent[1048592:]
        rows.append(dict(parent_SHA256=H(parent),candidate_SHA256=H(image),inverse_exact=True,study_recipe_byte_equal=True,header_and_all_CHR_literal=True))
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,new_allocation=False,source_SHA256=H(Path(__file__).read_bytes()),
        frozen_recipe_SHA256=H(Path(Frozen.__file__).read_bytes()),rows=rows,build_dependency_on_import=False,
        records=[dict(offset=at,before_hex=x.hex(),after_hex=y.hex(),role=role)for at,x,y,role in RECORDS])
    with patch.object(Store,'KEY','Options_changed_row_cursor_frozen_component_1225'):Store.save(a.output/'receipt.json',q)
    print('OPTIONS_ROW29_FROZEN_COMPONENT',H(Path(__file__).read_bytes()),CHILD_F149,flush=True)


if __name__=='__main__':main()
