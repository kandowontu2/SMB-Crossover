"""Integrate grounded native wall hold and the original pre-export pipe sweep.

New recipe over83b; the delivered963f recipe and its helpers remain frozen.
Decoded transforms are portable with the completed-climb helper appended last.
"""

import argparse
from functools import lru_cache
import json
from pathlib import Path

import compose_prince_pipe_face_1126 as Frozen
import prince_private_first_1129 as Loader
import prince_stable_contact_1129 as Stable
import compose_prince_export_pipe_sweep_1129 as Sweep


Pipe,H=Loader.Pipe,Loader.H
PARENT=Frozen.PARENT
CANDIDATE='4ca1b32d9303ee10e07aac47e4376309ed2ba360c822316202052cc3ab76828e'
BASE_PRIVATE_SIZE=1866
PREFIX_START,PREFIX_END=Frozen.PREFIX_START,Frozen.PREFIX_END
SWEEP_SHIM=0xA699


@lru_cache(maxsize=8)
def workers(raw):
    origin=0xA000+BASE_PRIVATE_SIZE
    stable,labels,_,bundle=Stable.worker(raw,origin)
    sweep,slabels,_,_=Sweep.worker(raw,origin+len(stable),labels['GroundedFloor'],SWEEP_SHIM)
    phase=Pipe.Cold.Lift.gateway(labels['StableContactPhase'],bundle)
    prefix=bytes.fromhex('4ca6a6')+phase
    prefix=prefix.ljust(SWEEP_SHIM-PREFIX_START,b'\xea')
    prefix+=bytes.fromhex('a9008d6db320dbdfad6db360')
    prefix=prefix.ljust(PREFIX_END-PREFIX_START,b'\xea')
    assert len(prefix)==len(Frozen.OLD_PREFIX)
    export=Pipe.Cold.Lift.gateway(slabels['ExportPipeSweep'],bundle).ljust(len(Sweep.OLD),b'\xea')
    return stable+sweep,prefix,export,dict(stable=labels,sweep=slabels,
        stable_bytes=len(stable),sweep_bytes=len(sweep),origin=origin)


def components(raw,reverse=False):
    chunks,rows,_,_=Loader.extract(raw)
    core,metadata,state,private=chunks
    reference=raw
    if reverse:
        refcore=bytearray(core)
        refcore[PREFIX_START-0xA000:PREFIX_END-0xA000]=Frozen.OLD_PREFIX
        refcore[0x1379:0x137C]=bytes.fromhex('ada6c0')
        refstate=bytearray(state)
        refstate[Sweep.HOOK-0xC0B0:Sweep.RESUME-0xC0B0]=Sweep.OLD
        reference=Loader.repack(raw,(bytes(refcore),metadata,bytes(refstate),private[:BASE_PRIVATE_SIZE]),rows,reverse=True)
        assert H(reference)==PARENT
    extra,prefix,export,cached=workers(reference)
    proof=dict(cached)
    phase_call=bytes((0x20,(PREFIX_START+3)&255,(PREFIX_START+3)>>8))
    edits=((0,PREFIX_START-0xA000,Frozen.OLD_PREFIX,prefix),
           (0,0xB379-0xA000,bytes.fromhex('ada6c0'),phase_call),
           (2,Sweep.HOOK-0xC0B0,Sweep.OLD,export))
    changed=[core,metadata,state]
    for index,at,old,new in edits:
        before,after=(new,old)if reverse else(old,new)
        assert changed[index][at:at+len(before)]==before,(index,hex(at))
        changed[index]=changed[index][:at]+after+changed[index][at+len(before):]
    if reverse:
        assert private[BASE_PRIVATE_SIZE:]==extra
        private=private[:BASE_PRIVATE_SIZE]
    else:
        assert len(private)==BASE_PRIVATE_SIZE
        private+=extra
    proof.update(phase_hook=0xB379,phase_gateway=PREFIX_START+3,
                 export_hook=Sweep.HOOK,export_resume=Sweep.RESUME,sweep_shim=SWEEP_SHIM,
                 private_raw_bytes=len(private),private_packed_bytes=len(Pipe.Packet.encode(private)),
                 latch=0xC08D,floor_scratch=0xC093,
                 unchanged_metadata=True,source_action_and_health_stores=False,
                 prior963_recipe_frozen=True,Mesen=False)
    return (*changed,private),proof


def compose(raw):
    assert H(raw)==PARENT
    chunks,_=components(raw)
    _,rows,_,_=Loader.extract(raw)
    image=Loader.repack(raw,chunks,rows)
    if CANDIDATE:assert H(image)==CANDIDATE
    assert inverse(image)==raw
    return image


def inverse(image):
    chunks,_=components(image,True)
    _,rows,_,_=Loader.extract(image)
    raw=Loader.repack(image,chunks,rows,reverse=True)
    assert H(raw)==PARENT
    return raw


def static_extents(raw):
    (core,_,state,_),_,_,_=Loader.extract(raw)
    return ((3,PREFIX_START-0xA000,core[PREFIX_START-0xA000:PREFIX_END-0xA000]),
            (3,0x1379,core[0x1379:0x137C]),
            (2,Sweep.HOOK-0xC000,state[Sweep.HOOK-0xC0B0:Sweep.RESUME-0xC0B0]))


def recover_installed(raw):
    if H(raw)==PARENT:return raw
    if H(raw)==Frozen.CANDIDATE:return Frozen.inverse(raw)
    import compose_prince_fourth_landing_1129 as Combined
    return Combined.inverse(raw)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    raw=recover_installed(Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())
    image=compose(raw)
    _,proof=components(raw)
    proof.update(parent_SHA256=H(raw),candidate_SHA256=H(image),inverse_exact=True,
                 grounded_CPU=Stable.check(raw),
                 source_SHA256=H(Path(__file__).read_bytes()),
                 stable_source_SHA256=H(Path(Stable.__file__).read_bytes()),
                 sweep_source_SHA256=H(Path(Sweep.__file__).read_bytes()),
                 decoded_rows=Loader.extract(image)[1],payload_bytes=Loader.extract(image)[3],
                 installed=False,native_run=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
