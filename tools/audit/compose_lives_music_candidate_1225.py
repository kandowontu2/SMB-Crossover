"""Exact local composition of the simpler music loader and Task11 schedule.

This supplies a private candidate, never an installation or allocation grant.
The inverse rebuilds only authored preimages and validates the complete hash.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_c108_pair_speed_layout_1225 as F
import study_card_music_bpl_1225 as B

H=lambda b:sha256(b).hexdigest()
PIN=B.PIN
MUSIC='3172d1925fa36f9b1dc5e19d8251914f01daafbc7a4ddd1c015a7c42dc6836b7'
BPL='451bc7a99942bae11edcb903d0cf7406025c7ede8665f0dee861efbafdcf7705'


def plan(raw):
    assert H(raw)==PIN
    p=F.program();records,grant=F.B.local_records(raw,p)
    music=F.B.apply(raw,records);assert H(music)==MUSIC and F.B.apply(music,records,True)==raw
    bpl_records=B.local_records(raw);bpl=B.apply(raw,bpl_records)
    assert H(bpl)==BPL and B.apply(bpl,bpl_records,True)==raw
    journal=[dict(offset=at,before=old,after=new,owner='Existing3172 three-span source plan')for at,old,new in records]
    journal.extend(dict(r,owner='Existing32B Task11/12 envelope and one-byte pointer')for r in bpl_records)
    journal.sort(key=lambda r:r['offset'])
    assert len(journal)==5
    for a,b in zip(journal,journal[1:]):assert a['offset']+len(a['before'])<=b['offset']
    joined=B.apply(music,bpl_records)
    assert joined==F.B.apply(bpl,records)
    assert F.B.apply(B.apply(joined,bpl_records,True),records,True)==raw
    return joined,p,journal,grant


def compose(raw):
    return plan(raw)[0]


def inverse(image):
    p=F.program();parent=p['parent'];raw=bytearray(image)
    # The frozen parent compiles the exact complete 660-byte authored hook.
    before=parent['before']['images']['HOOK'];assert len(before)==660
    assert parent['before']['symbols']['Browser']==0xa2ec
    at=16+14*8192+0x2ec;raw[at:at+660]=before
    at,before,_=parent['record'];assert len(before)==512
    raw[at:at+512]=before
    start=16+108*8192+0xf32;raw[start:start+206]=bytes([255])*206
    raw[B.CODE_AT:B.CODE_AT+32]=B.BEFORE;raw[B.PTR_AT]=0x3b
    raw=bytes(raw);assert H(raw)==PIN,'Inverse outside the exact parent'
    assert compose(raw)==image,'Child differs from authored composition'
    return raw


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image,p,journal,grant=plan(raw);assert inverse(image)==raw
    rejected=0
    for r in journal:
        for at in(r['offset'],r['offset']+len(r['before'])-1):
            bad=bytearray(image);bad[at]^=1
            try:inverse(bytes(bad))
            except AssertionError:rejected+=1
            else:raise AssertionError('Modified private child accepted')
    q=dict(source_only=True,layout_only=True,executed=False,installed=False,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=PIN,candidate_SHA256=H(image),
        setup_history=['Initial inverse assumed split preimage segments; original compiler supplies one660-byte HOOK. Corrected before any emulator or installed-byte change.'],
        dependencies={str(Path(x.__file__).relative_to(Path(__file__).resolve().parents[2])):H(Path(x.__file__).read_bytes())for x in(F,B)},
        local_inverses=True,exact_full_inverse=True,byte_disjoint_commutation=True,negative_children_rejected=rejected,
        C108_existing_grant=grant,unmodified_header=image[:16]==raw[:16],
        records=[dict(offset=r['offset'],bytes=len(r['before']),before_SHA256=H(r['before']),after_SHA256=H(r['after']),owner=r['owner'])for r in journal],
        pending='Separate components do not qualify joined timing. Exact current source/native temporal and public-caller checks required before production delivery.')
    path=a.output/'receipt.json';temp=path.with_suffix('.tmp');temp.write_text(json.dumps(q,separators=(',',':'))+'\n');temp.replace(path)
    assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
    print('LIVES_MUSIC_COMPOSITION',q['candidate_SHA256'],rejected,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
