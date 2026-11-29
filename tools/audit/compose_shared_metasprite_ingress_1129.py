"""Positive-Y renderer candidate with all three real native tail ingresses.

The actual 069a native dispatcher reaches three specialized renderers. Each
shares the generic return tail. Historical debug labels do not identify these
current allocations; the byte guards and executed ancestry below do.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import compose_shared_metasprite_positive_1129 as Positive

Base=Positive.Base
PARENT=Positive.PARENT
CANDIDATE='5d209af3abcbcd222164ca6e16bd45d7484123be107fbba4080ed24cbb71da81'
OLD_TARGET=0xA65E
TAIL_JUMPS=(0xBA16,0xBB70,0xBF29)
ENTRY=0xBE92
OLD_TAIL=bytes.fromhex('8aac0b6cf00438ed086c8dde06a0003860')
H=lambda b:sha256(b).hexdigest()
PRIOR_RECEIPT_SHA='676aa724317908ac2ab0caf32c1766af59f31c7427947200bacbc9b38869329e'
TARGET=Positive.worker()[1]['LoopEnded']


def off(pc):return 16+4*8192+(pc&8191)


def compose(raw):
    image=bytearray(Positive.compose(raw))
    target=TARGET
    for pc in TAIL_JUMPS:
        at=off(pc)
        assert raw[at:at+3]==bytes((0x4C,OLD_TARGET&255,OLD_TARGET>>8))
        image[at:at+3]=bytes((0x4C,target&255,target>>8))
    image=bytes(image)
    if CANDIDATE:assert H(image)==CANDIDATE
    return image


def inverse(image):
    raw=bytearray(image)
    target=TARGET
    for pc in TAIL_JUMPS:
        at=off(pc)
        assert image[at:at+3]==bytes((0x4C,target&255,target>>8))
        raw[at:at+3]=bytes((0x4C,OLD_TARGET&255,OLD_TARGET>>8))
    raw=Positive.inverse(bytes(raw))
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def fixture(raw,*,ptr=0xAF2F,x=120,xh=0,y=184,yh=1,cursor=0,
            active=0,rotation=0,flags=0x31,stack=224,tail=False,tail_y=1):
    mem=Base.Memory(65536)
    mem[0xA000:0xC000]=raw[16+4*8192:16+5*8192]
    mem[0x200:0x300]=bytes(range(256))
    mem[3:11]=bytes((ptr&255,ptr>>8,91,flags,x,xh,y,yh))
    mem[0x6DE]=cursor;mem[0x6C08]=rotation;mem[0x6C0B]=active
    entry=TARGET if tail and raw[off(Base.START):off(Base.START)+len(Base.OLD)]!=Base.OLD else OLD_TARGET if tail else ENTRY
    c=Base.NesMPU(memory=mem,pc=entry)
    c.a,c.x,c.y,c.p,c.sp=83,cursor if tail else 71,tail_y if tail else 109,flags,stack
    c.stPushWord(0x5AFF);mem.writes=[];mem.watch=True
    path=[]
    observed={ENTRY,0xBEA1,0xB9C3,0xB9CD,0xBE9E,0xBAE0,0xBAEB,
        0xBAFC,0xBB18,0xBB4D,0xBAE6,0xB9AD,0xB9BD,0xBEAD,0xBED1,
        0xBEE0,Base.START,*TAIL_JUMPS}
    for steps in range(5000):
        if c.pc==0x5B00:break
        if c.pc in observed:path.append(c.pc)
        assert mem[c.pc],('Actual native renderer BRK',hex(c.pc),ptr)
        c.step()
    else:raise AssertionError(('Actual specialized renderer bound',hex(c.pc),ptr))
    assert c.sp==stack
    return dict(regs=(c.a,c.x,c.y,c.p,c.sp),OAM=bytes(mem[0x200:0x300]),
        scratch=bytes(mem[3:16]),cursor=mem[0x6DE],writes=mem.writes,
        path=path,cycles=c.processorCycles)


def check(parent,image,*,generic_proof=None):
    if generic_proof is None:
        # Default qualification is self-contained. Generic and specialized
        # cases execute the final image; no historical build tree is read.
        with patch.object(Base,'inverse',inverse):prior=Base.check(parent,image)
        prior['additional']=Positive.additional_checks(parent,image)
        generic_mode='Re-executed generic CPU checks in memory against final candidate'
        generic_receipt=None
    else:
        # A caller may explicitly reuse this exact compact proof for the
        # identical generic worker. This never recovers dependency archives.
        prior_bytes=Path(generic_proof).read_bytes()
        assert H(prior_bytes)==PRIOR_RECEIPT_SHA
        prior=json.loads(prior_bytes)
        assert prior['candidate_SHA256']==Positive.CANDIDATE
        assert prior['native_worker']['worker_SHA256']==Positive.worker()[2]['worker_SHA256']
        assert image[Base.OFFSET:Base.OFFSET+len(Base.OLD)]==Positive.worker()[0]
        generic_mode='Caller explicitly supplied exact prior generic CPU proof'
        generic_receipt=H(prior_bytes)
    assert prior['passed']and prior['additional']['passed']
    assert parent[off(OLD_TARGET):off(OLD_TARGET)+len(OLD_TAIL)]==OLD_TAIL
    assert Positive.inverse(Positive.compose(parent))==parent
    proofs={};counts=Counter();costs=Counter()
    def pair(group,**kw):
        a,b=fixture(parent,**kw),fixture(image,**kw)
        for field in('regs','OAM','scratch','cursor','writes','path'):
            assert a[field]==b[field],(group,kw,field,a[field],b[field])
        counts[group]+=1;costs[group,a['cycles']-b['cycles']]+=1
        for jump in TAIL_JUMPS:
            if jump in a['path']and jump not in proofs:
                proofs[jump]=dict(options=kw,executed_native_path=a['path'],
                    actual_PRG=4,physical_tag=132,entry=ENTRY,exit_JMP=jump,
                    original_target=OLD_TARGET,new_target=TARGET,
                    exact_ordered_OAM_writes_and_full_return_ABI=True)
    for ptr in(0xB329,0xB33A,0xADAE,0xADEC,0xAF2F,0xAF38,0xAF41,0xAF4A):
        for x in(0,120,247,248,255):
            for y in(0,184,247,248,255):
                for active in(0,1,128):
                    for rotation in(0,4,252):
                        for cursor in(0,1,4,240,248,252):
                            pair('actual_specialized_native_entry',ptr=ptr,x=x,y=y,active=active,
                                rotation=rotation,cursor=cursor,flags=(x+y+cursor)&255)
    for ptr in(0xB329,0xADAE,0xADEC,0xAF2F):
        for flags in range(256):
            pair('all_incoming_flags',ptr=ptr,flags=flags,active=flags&1,
                rotation=flags,cursor=flags&240)
    for ptr in(0xB329,0xADAE,0xADEC,0xAF2F,0xA6AB):
        for xh,yh in((1,1),(255,1),(0,0),(0,2),(0,128)):
            for active in(0,1):pair('generic_fallback_controls',ptr=ptr,xh=xh,yh=yh,active=active)
    for flags in range(256):
        for active in(0,1,128,255):
            for tail_y in(0,1,3,255):
                for cursor in(0,1,4,127,248,255):
                    pair('full_tail_ABI',tail=True,flags=flags,active=active,tail_y=tail_y,
                        cursor=cursor,rotation=(flags+cursor)&255)
    assert set(proofs)==set(TAIL_JUMPS),proofs
    assert inverse(image)==parent
    return dict(passed=True,cases=dict(counts),total_cases=sum(counts.values()),
        exact_ordered_OAM_scratch_AXYP_SP_cursor_and_executed_ancestry=True,
        saved_cycle_histograms={name:dict(sorted((d,n)for(g,d),n in costs.items()if g==name))for name in counts},
        real_ingress_proofs={hex(k):v for k,v in proofs.items()},
        generic_renderer_cases=prior['total_cases']+prior['additional']['total_cases'],
        generic_qualification_mode=generic_mode,
        explicitly_supplied_generic_receipt_SHA256=generic_receipt,
        generic_CPU_proof={k:v for k,v in prior.items()if k in('passed','cases','total_cases',
            'saved_cycle_histograms','actual_banked_Prince_records','additional')},
        original_tail_SHA256=H(OLD_TAIL),inverse_exact=True,outputs=2,Mesen=False,
        ancestry_uses_actual_069a_PRG_and_CPU_execution=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--generic-proof',type=Path,help='Optional explicitly supplied exact prior generic CPU receipt; default reruns all cases in memory')
    args=ap.parse_args()
    parent=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=compose(parent);proof=check(parent,image,generic_proof=args.generic_proof)
    proof.update(parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),positive_source_SHA256=H(Path(Positive.__file__).read_bytes()),
        native_worker=Positive.worker()[2],tail_jumps=list(TAIL_JUMPS),
        declared_patches=[dict(PRG=4,CPU=pc,before=parent[off(pc):off(pc)+3].hex(),
            after=image[off(pc):off(pc)+3].hex())for pc in TAIL_JUMPS],installed=False)
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print('SHARED_RENDERER_INGRESS '+json.dumps({k:v for k,v in proof.items()if k!='native_worker'}),flush=True)
