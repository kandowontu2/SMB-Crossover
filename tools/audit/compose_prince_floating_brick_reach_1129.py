"""Retain authentic left-facing Up clearance at exposed native brick51 lips.

The existing reverse helper already proves the hand column, four-row reach,
screen ownership, exposed right edge, ceiling and body room. Its cap type
filter omitted ordinary brick51 while admitting pipes and used blocks.
"""

import argparse
from functools import lru_cache
import json
from pathlib import Path

import prince_supported_recovery_reach_1129 as Parent
import compose_prince_used_ledge_grab_1126 as Grab

Loader, H = Parent.Loader, Parent.H
PARENT = Parent.CANDIDATE
CANDIDATE = None
SOURCE = '''FloatingBrickCap:
 cmp #$51
 beq AcceptedCap
 cmp #$11
 beq AcceptedCap
 jmp OriginalNextHalf
AcceptedCap:
 jmp OriginalCap
'''


@lru_cache(maxsize=8)
def context(raw):
    _, labels, _, bundle, _, _ = Grab.worker(raw)
    hook = labels['FindCap'] + 3
    old = bytes((0xC9, 0x11, 0xF0, (labels['Cap'] - hook - 4) & 255))
    return hook, old, labels, bundle


@lru_cache(maxsize=8)
def worker(raw, origin):
    hook, _, labels, _ = context(raw)
    code, emitted = Loader.Pipe.Cold.Lift.assemble(SOURCE,
        dict(OriginalNextHalf=hook + 4, OriginalCap=labels['Cap']), origin)
    assert len(code) == 14
    return code, emitted


def components(raw, base_parts=None, reverse=False):
    assert base_parts is None or not reverse
    original = Loader.extract(raw)[0] if base_parts is None else base_parts
    core, metadata, state, private = original
    hook, old, _, _ = context(raw)
    at = hook - 0xA000
    if reverse:
        assert private[at] == 0x4C and private[at + 3] == 0xEA
        origin = int.from_bytes(private[at + 1:at + 3], 'little')
        code, _ = worker(raw, origin)
        assert private[origin - 0xA000:] == code
        private = private[:origin - 0xA000]
        private = private[:at] + old + private[at + len(old):]
    else:
        assert private[at:at + len(old)] == old
        origin = 0xA000 + len(private)
        code, labels = worker(raw, origin)
        entry = labels['FloatingBrickCap']
        gate = bytes((0x4C, entry & 255, entry >> 8, 0xEA))
        private = private[:at] + gate + private[at + len(old):] + code
    parts = core, metadata, state, private
    assert parts[:3] == original[:3]
    return parts, dict(hook=hook, old=old.hex(), origin=origin, bytes=len(code),
        worker_SHA256=H(code), source_SHA256=H(SOURCE.encode()),
        native_new_material=0x51, unchanged_components=(0,1,2),
        original_clearance_and_reach_guards_retained=True,
        original_continuations=(0xA52F,0xA5B6),
        no_actor_pose_health_or_coordinate_stores=True,
        private_raw_bytes=len(private), private_packed_bytes=len(Loader.Pipe.Packet.encode(private)),
        Mesen=False)


def compose(parent):
    assert H(parent) == PARENT
    parts, _ = components(parent)
    image = Loader.repack(parent, parts, Loader.extract(parent)[1])
    if CANDIDATE: assert H(image) == CANDIDATE
    assert inverse(image) == parent
    return image


def inverse(image):
    parts, _ = components(image, reverse=True)
    parent = Loader.repack(image, parts, Loader.extract(image)[1])
    assert H(parent) == PARENT
    return parent


def static_extents(raw):
    private = Loader.extract(raw)[0][3]
    at = context(raw)[0] - 0xA000
    return ((1,at,private[at:at+4]),)


def geometry(raw, *, edge=1280, top=144, tile=0x51, x=1280, facing=0,
             action=28, pad=8, covered=False, occupied=False, interior=False, foot=208):
    import compose_prince_swept_reach_1129 as Model
    N, mem = Model._model(raw)
    _, _, labels, _ = context(raw)
    for page in range(2):
        for row in range(13):
            for col in range(16):
                wx, wy = page*256+col*16, row*16+32
                v = 0x54 if wy>=208 else 0
                # Modulo512 is the real two-page native buffer organization.
                if (wx-edge+32)%512<32 and wy==top: v=tile
                if covered and (wx-edge+16)%512<16 and wy==top-16:v=0x51
                if (occupied or interior) and (wx-edge)%512<16 and wy==top:v=0x51
                mem[0x300+page*208+row*16+col]=v
    N.put(mem,Player_X_Position=x&255,Player_PageLoc=x>>8,
          Player_Y_Position=176,Player_Y_HighPos=1,SavedJoypad1Bits=pad,
          ScreenLeft_X_Pos=(edge-160)&255,ScreenLeft_PageLoc=(edge-160)>>8)
    mem.ram[2][0x60F:0x611]=(x+8).to_bytes(2,'little')
    mem.ram[2][0x615:0x619]=bytes((facing,action,15,255))
    mem.ram[2][0x84:0x86]=foot.to_bytes(2,'little')
    mem.ram[2][0x40A]=pad
    mem.raw_page(1,1);N.put(mem,CurrentBank=1)
    cpu=N.NesMPU(memory=mem,pc=labels['PrinceReverseLedge'])
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=20,71,109,0x61,224;cpu.stPushWord(0x5AFF)
    for steps in range(10_000):
        if cpu.pc==0x15A and mem[0x16D]==0xA5:
            target=mem[0x16C]+256*mem[0x16D]
            assert target in (0xA52F,0xA5B6)
            return dict(target=target,accepted=target==0xA52F,edge=edge,top=top,tile=tile,
                x=x,facing=facing,action=action,pad=pad,SP=cpu.sp,
                source_x=int.from_bytes(mem.ram[2][0x60F:0x611],'little'),instructions=steps)
        assert mem[cpu.pc],('Reverse clearance BRK',hex(cpu.pc),mem.rawtags)
        cpu.step()
    raise AssertionError(('Reverse clearance CPU bound',hex(cpu.pc),mem.rawtags))


def check(parent,image):
    admitted=[];controls=[]
    for edge in (1280,1312,512,496):
        for top in (144,160,176):
            for dx in (0,3,7):
                opts=dict(edge=edge,top=top,x=edge+dx)
                q=geometry(image,**opts)
                assert q['accepted'],q
                assert q['source_x']==edge+dx+8
                admitted.append(q)
    for options in (dict(tile=0),dict(tile=0x54),dict(tile=0xC0),dict(tile=0xC1),
                    dict(covered=True),dict(occupied=True),dict(facing=255),dict(action=1),dict(pad=0)):
        old,new=geometry(parent,**options),geometry(image,**options)
        assert {k:v for k,v in old.items()if k!='instructions'}=={k:v for k,v in new.items()if k!='instructions'},(options,old,new)
        controls.append(new)
    assert inverse(image)==parent
    return dict(passed=True,brick_clearance_cases=len(admitted),unchanged_controls=len(controls),
        examples=admitted[:3],scope='Actual reverse helper and mapper under declared native brick geometry; original A52F/A5B6 continuation observed, not forced hang or natural route')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    parent=Path('build/prince-supported-recovery-reach-1129/candidate.nes').read_bytes()
    assert H(parent)==PARENT
    image=compose(parent);_,proof=components(parent)
    print('FLOATING_BRICK_LAYOUT '+json.dumps(dict(proof,candidate_SHA256=H(image),inverse_exact=True),separators=(',',':')),flush=True)
    proof.update(CPU=check(parent,image),parent_SHA256=H(parent),candidate_SHA256=H(image),inverse_exact=True,
                 installed=False,native_Mesen=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('FLOATING_BRICK_REACH '+json.dumps(proof,separators=(',',':')),flush=True)


if __name__=='__main__':main()
