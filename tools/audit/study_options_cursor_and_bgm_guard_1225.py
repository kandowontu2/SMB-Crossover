"""Local EB8C source proposal: cursor-only focus and exact-A preload admission.

Only the explicitly reviewed34B navigation,23B call and2B Browser envelopes
are used. No parent composer, asset, extra range, ROM file or installation.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Path(__file__).resolve().parents[2]
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
KEY='Options_cursor_and_BGM_pureA_layout_1225'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)
NAV_PC,COMMON_PC,GUARD_PC=0xa6fb,0xa746,0xa2f0
NAV_BEFORE=bytes.fromhex('adb97eae0873e008f00b186901c904900ba900f00738e9011002a9038db97e4c46a7')
NAV_CODE=bytes.fromhex('adb97eae0873e008f005186901d00338e90129038db97ea928d032')
NAV_AFTER=NAV_CODE+NAV_BEFORE[len(NAV_CODE):]
COMMON_BEFORE=bytes.fromhex('a9018d04018d6a01a9008d6c01a9bc8d6d01a994205a01')
COMMON_AFTER=bytes.fromhex('a9008d6c01a9018d04018d6a01a9bc8d6d01a994205a01')
GUARD_BEFORE=bytes.fromhex('2990');GUARD_AFTER=bytes.fromhex('eaea')
THUNK=bytes.fromhex('a90485074c2fbc')


def records(raw):
    assert H(raw)==PIN and len(NAV_BEFORE)==len(NAV_AFTER)==34
    assert len(COMMON_BEFORE)==len(COMMON_AFTER)==23 and len(NAV_CODE)==27
    assert raw[off(20,0xbc28):off(20,0xbc2f)]==THUNK
    assert raw[off(66,0xa6ea):off(66,0xa6fb)]==bytes.fromhex('ad08732940f0034cb8a7ad0873290cf022')
    assert raw[off(66,0xa75d):off(66,0xa760)]==bytes.fromhex('a90060')
    assert raw[off(14,0xa2ec):off(14,0xa2f0)]==bytes.fromhex('48ad0873')
    result=[]
    for bank,pc,before,after,role in ((66,NAV_PC,NAV_BEFORE,NAV_AFTER,'Existing34B Options navigation envelope'),
        (66,COMMON_PC,COMMON_BEFORE,COMMON_AFTER,'Existing23B OptionsChanged call envelope'),
        (14,GUARD_PC,GUARD_BEFORE,GUARD_AFTER,'Existing2B Browser input-mask envelope')):
        at=off(bank,pc);assert raw[at:at+len(before)]==before,(bank,hex(pc))
        result.append(dict(bank=bank,PC=pc,offset=at,before=before,after=after,role=role))
    return result


def apply(raw,journal,reverse=False):
    result=bytearray(raw)
    for r in journal:
        old,new=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert result[at:at+len(old)]==old
        result[at:at+len(old)]=new
    return bytes(result)


def compose(raw):return apply(raw,records(raw))


def inverse(image):
    restored=bytearray(image)
    for bank,pc,before,after in ((66,NAV_PC,NAV_BEFORE,NAV_AFTER),(66,COMMON_PC,COMMON_BEFORE,COMMON_AFTER),(14,GUARD_PC,GUARD_BEFORE,GUARD_AFTER)):
        at=off(bank,pc);assert restored[at:at+len(after)]==after
        restored[at:at+len(before)]=before
    restored=bytes(restored);assert H(restored)==PIN and compose(restored)==image
    return restored


def layout(raw):
    journal=records(raw);image=apply(raw,journal);assert inverse(image)==raw
    allowed={i for r in journal for i in range(r['offset'],r['offset']+len(r['before']))}
    assert all(i in allowed for i,(a,b)in enumerate(zip(raw,image))if a!=b)
    assert image[off(108,0xcf32):off(108,0xd000)]==raw[off(108,0xcf32):off(108,0xd000)]
    return dict(source_only=True,layout_only=True,passed=True,qualified=False,native_qualified=False,installed=False,
        Mesen=False,ROM_files=0,source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=PIN,candidate_SHA256=H(image),
        existing_envelope_bytes=59,new_allocation=0,unused_NAV_tail7_literal=True,
        unchanged_BC28_thunk=dict(physical_PRG=20,PC='BC28',hex=THUNK.hex(),contract='LDA4/STA07/JMPBC2F establishes required cursor-clear count. BC2F alone is not used.'),
        entries=dict(OptionsInput='66:A6EA',OptionsToggle='66:A71D',OptionsChanged='66:A746 defaultsBC00',
            cursor_common='66:A748 withA28',OptionsReturn='66:A75D',Browser='14:A2EC',Browser_mask='14:A2F0',
            full_values='20:BC00',cursor_only='20:BC28'),
        records=[dict(bank=r['bank'],PC=f"{r['PC']:04X}",offset=r['offset'],before=r['before'].hex(),after=r['after'].hex(),role=r['role'])for r in journal],
        intended='Focus0..3 navigation uses existing cursor20B packet; value toggles retain full70B packet. Coin request1, SafecallA1 and94 FarCall remain. Exact-A Browser predicate retains all row/Kind residency decisions.',
        preserved='All other ROM bytes including660B music hook outside2B, CHR493 source512, C108 child206, original core/page8, assets and header literal.',
        pending='New source public/caller/queue/PPU/scratch and256-input proofs; root native timing/portrait qualification and delivery remain separate.')


def main(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();q=layout(raw)
    with patch.object(Store,'KEY',KEY):Store.save(output/'receipt.json',q)
    print('OPTIONS_CURSOR_LAYOUT',q['candidate_SHA256'],q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);main(a.parse_args().output)
