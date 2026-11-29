"""Compose grounded face/sweep, native Up admission and completed-climb cap."""
import argparse
import json
from pathlib import Path

import compose_prince_grounded_contact_1129 as Grounded
import compose_prince_flush_up_climb_1129 as Up
import prince_private_first_1129 as Loader

H,PARENT=Grounded.H,Grounded.PARENT
CANDIDATE='60aba7a487261151dd4045eb98060c1544b11729b5cf9e821fcb710882d3c3ba'


def compose(parent83bytes):
    assert H(parent83bytes)==PARENT
    grounded=Grounded.compose(parent83bytes)
    parts,_=Up.combined_cap_components(grounded)
    _,rows,_,_=Loader.extract(grounded)
    image=Loader.repack(grounded,parts,rows)
    if CANDIDATE:assert H(image)==CANDIDATE
    assert inverse(image)==parent83bytes
    return image


def inverse(image):
    parts,_=Up.combined_cap_components(image,reverse=True)
    _,rows,_,_=Loader.extract(image)
    grounded=Loader.repack(image,parts,rows)
    assert H(grounded)==Grounded.CANDIDATE
    return Grounded.inverse(grounded)


def static_extents(raw):
    return (*Grounded.static_extents(raw),*Up.static_extents(raw))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    parent=Grounded.recover_installed(Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())
    grounded=Grounded.compose(parent)
    parts,proof=Up.combined_cap_components(grounded)
    print(json.dumps(dict(event='complete-layout',private_raw=len(parts[3]),
        packed=[len(Loader.Pipe.Packet.encode(x))for x in parts],
        wrapper=proof)),flush=True)
    image=compose(parent)
    proof.update(parent_SHA256=H(parent),grounded_SHA256=H(grounded),candidate_SHA256=H(image),
                 inverse_exact=True,decoded_rows=Loader.extract(image)[1],
                 payload_bytes=Loader.extract(image)[3],source_SHA256=H(Path(__file__).read_bytes()),
                 grounded_source_SHA256=H(Path(Grounded.__file__).read_bytes()),
                 Up_source_SHA256=H(Path(Up.__file__).read_bytes()),
                 installed=False,native_run=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
