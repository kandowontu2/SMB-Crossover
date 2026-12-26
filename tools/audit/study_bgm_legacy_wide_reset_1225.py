"""Three-byte BGM-only Wide reset proposal; no global renderer/asset edit."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
PIN='d8c642cfda285525b9064b3169c8c9e83001781167de67aa84c60cdd27504e09'
KEY='BGM_legacy_Wide_reset_layout_1225'
BEFORE=bytes.fromhex('8d6a01');AFTER=bytes.fromhex('8cee73')


def records(raw):
    assert H(raw)==PIN
    bank=raw[16+99*8192:16+100*8192]
    pattern=bytes.fromhex('bdc8ab8d6a01205a01')
    hits=[i for i in range(8192-len(pattern)+1)if bank[i:i+len(pattern)]==pattern]
    assert len(hits)==1
    pc=0xa000+hits[0]+3;assert pc==0xacaa
    return [dict(offset=16+99*8192+(pc&8191),before=BEFORE,after=AFTER,
        role='BGM Picture route call: retire argument store, Y0 clears WideActive before native/direct drawing')]


def apply(raw,rows,reverse=False):
    out=bytearray(raw)
    for r in rows:
        a,b=(r['after'],r['before'])if reverse else(r['before'],r['after']);at=r['offset']
        assert len(a)==len(b)and out[at:at+len(a)]==a;out[at:at+len(a)]=b
    return bytes(out)


def compose(raw):return apply(raw,records(raw))
def inverse(image):
    at=16+99*8192+(0xacaa&8191);raw=bytearray(image);assert raw[at:at+3]==AFTER;raw[at:at+3]=BEFORE;raw=bytes(raw)
    assert H(raw)==PIN and compose(raw)==image
    return raw


def main(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();rows=records(raw);image=compose(raw);assert inverse(image)==raw
    q=dict(passed=True,source_only=True,layout_only=True,source_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),
        records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in rows],
        no_new_allocation=True,all_CHR_header_and_other_PRG_literal=True,
        scope='InitializedMode8 Picture producer only. Clears WideActive rather than restoringallunusedCHRslots/modes; legacy uses trueChrPhysicalMap and directowners must reestablishWide1. Requires actualY0/argument-dead/all75route and canonicalused-pixel proof before qualification.',
        pending=['All75 actualsource routes: Y0 domination, paired omittedargument output, typed directWide1 continuations.','Reportedlegacy canonicalOAM-used-pattern/palette comparison afterexpandedhistory; rootnative controls.'])
    with patch.object(Store,'KEY',KEY):Store.save(output/'receipt.json',q)
    print('BGM_LEGACY_WIDE_LAYOUT',q['candidate_SHA256'],q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
