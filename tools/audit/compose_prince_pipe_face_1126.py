"""Retain Prince's actual native wall clamp before donor recoil alignment.

Root's native trace identifies A9B3/D672/C427 as the first bad source-X
write, then A9C9/action47 and backward animation A1CA. Native8A:A2DC is
correct. Run1 with a live side timer and plain horizontal input matching the
native contact latches a hold. The source motor then waits after native
position import while that input and action remain valid. Reverse, release,
Up, jump and injury clear it. Native timing, enemies and rendering continue.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import struct
from py65.devices.mpu6502 import MPU
import compose_prince_active_pipe_fall_1126 as Previous

Pipe, H = Previous.Pipe, Previous.H
PARENT='83b387931d2cf22981b6267fe062d246ba684d1bcb62e066d932dc9ae82aee40'
CANDIDATE='963fedd3b585138f252975d65377b776533634a184d68d6b2d88a4fadaea3256'
TAIL_START,TAIL_END=0xA9E3,0xAA09
PREFIX_START,PREFIX_END=0xA654,0xA6A6
HOOK=0xA9B3
OLD_PREFIX=bytes.fromhex('20efc2ad15c6d011aa2074b220f9c220ccc120e2bdc912f017ad15c6f015a20c2074b220f9c220ccc120e2bdc912d0034c97da20efc2a2142074b220f9c220ccc120e2bdc90ad0034c97dac916d0034c97da')
HOLD_SOURCE='''
 ; These original queries could only trigger source materials12/0A/16.
 ; Native WorldMaterial returns0/1/14, and the final query resets context.
 jmp $a6a6
PhaseHold:
 ; C08D was the retired private Floor field. Current fitted WorldMaterial
 ; has no reader/writer of it; native Fresh/cold zero the owned prefix.
 php
 lda $c08d
 beq NormalPhase
 cmp $dc
 bne ClearHold
 lda $c616
 cmp #1
 bne ClearHold
 plp
 lda #1
 rts
ClearHold:
 lda #0
 sta $c08d
NormalPhase:
 plp
 lda $c0a6
 rts
Predicate:
 lda $c616
 cmp #1
 bne PredicateDone
 lda $dc
 cmp $6eba
PredicateDone:
 rts
ContactGate:
 lda $0782
 beq OriginalAlignment
 jsr Predicate
 bne OriginalAlignment
 sta $c08d
 pla
 pla
 rts
OriginalAlignment:
 jmp $d672
'''


def edits():
    assemble=Previous.World.assemble
    code,labels,_=assemble(HOLD_SOURCE,{},origin=PREFIX_START,check_entries=False)
    assert len(code)<=PREFIX_END-PREFIX_START
    gate=labels['ContactGate'];phase=labels['PhaseHold']
    return ((PREFIX_START,OLD_PREFIX,code.ljust(len(OLD_PREFIX),b'\xea')),
            (0xB379,bytes.fromhex('ada6c0'),bytes((0x20,phase&255,phase>>8))),
            (HOOK,bytes.fromhex('2072d6'),bytes((0x20,gate&255,gate>>8))))


def transform(raw,reverse=False):
    parts,rows,_,_=Pipe.extract(raw)
    core,metadata,state,private=parts;core=bytearray(core)
    for address,old,new in edits():
        before,after=(new,old)if reverse else(old,new);at=address-0xA000
        assert core[at:at+len(before)]==before,hex(address)
        core[at:at+len(before)]=after
    chunks=bytes(core),metadata,state,private
    extra=Pipe.Packet.CHR+Pipe.PAGE*1024
    carrier=Pipe.Cold._backing(raw)+raw[extra:extra+1024]
    packed,_=Pipe.split_packed(carrier,Pipe.HEAD+2,rows)
    packed[0]=Pipe.Packet.encode(chunks[0]);config=list(rows)
    config[0]=rows[0][:2]+(len(packed[0]),len(core))
    assert len(packed[0])<=0xDC00-Pipe.Cold.WRAP
    header=bytearray(carrier[:Pipe.HEAD+2])
    struct.pack_into('<16H',header,Pipe.TABLE-32,*(v for row in config for v in row))
    image,cookie,used=Pipe.write_packet(raw,header,chunks,packed,Pipe.PAGES)
    assert Pipe.extract(image)==(chunks,tuple(config),cookie,used)
    return image


def compose(installed_bytes):
    assert H(installed_bytes)==PARENT
    image=transform(installed_bytes)
    if CANDIDATE:assert H(image)==CANDIDATE
    assert transform(image,True)==installed_bytes
    return image


def inverse(candidate):
    if CANDIDATE:assert H(candidate)==CANDIDATE
    raw=transform(candidate,True);assert H(raw)==PARENT
    return raw


def static_extents(raw):
    (core,_,_,_),_,_,_=Pipe.extract(raw)
    return tuple((3,pc-0xA000,core[pc-0xA000:pc-0xA000+len(old)])for pc,old,_ in edits())


def invoke(raw,*,action=1,mode=255,pad=1,side=1,timer=16,facing=255,
           material=20,kind=0,sword=0,entry=0xA97A):
    memory=bytearray(Previous.P.base_memory(raw))
    # Branch fixtures execute actual control stores and gate, with external
    # geometry/animation leaves stubbed. Native trace is the causal evidence.
    for pc in(0xAB2A,0xC2EF,0xC2D9,0xC1CC,0xD672):memory[pc]=0x60
    memory[0xAA51]=0x60
    memory[0xBDE2:0xBDE5]=bytes((0xA9,material,0x60))
    memory[0xC616],memory[0xC618],memory[0xC615]=action,mode,facing
    memory[0xDC],memory[0x6EBA],memory[0x0782]=pad,side,timer
    memory[0xC6C6],memory[0xC6EE]=kind,sword
    memory[0xC047],memory[0xC4B1]=12,12
    memory[0xC60F:0xC611]=(441).to_bytes(2,'little')
    memory[0xC6CF],memory[0x075A]=5,2
    cpu=MPU(memory=memory,pc=entry)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=81,71,109,0x61,224
    cpu.stPushWord(0x5AFF);actions=[];aligns=0;calls=[]
    for _ in range(500):
        if cpu.pc==0x5B00:break
        if cpu.pc in(0xD672,0xAA51,0xBDE2):calls.append(cpu.pc)
        if cpu.pc==0xD672:aligns+=1
        if cpu.pc==0xAA51:actions.append(cpu.a)
        assert memory[cpu.pc],hex(cpu.pc)
        cpu.step()
    else:raise AssertionError(('Wall branch bound',hex(cpu.pc)))
    assert cpu.sp==224
    return dict(actions=actions,alignments=aligns,calls=calls,
                source_x=int.from_bytes(memory[0xC60F:0xC611],'little'),
                health=memory[0xC6CF],lives=memory[0x075A],
                stores={hex(pc):memory[pc]for pc in(0xC4B1,0xC6DA,0xC054,0xC08D)},
                registers=[cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp])


def check(raw,image):
    counts,examples=Counter(),[]
    for action in(0,1,4,7,10,13,17,28,42,47,49):
      for mode in(0,1,3,4,255):
       for pad in(0,1,2,8,9,10,64,128,129,255):
        for side in(1,2):
         for timer in(0,12,16):
          for facing in(0,255):
            options=dict(action=action,mode=mode,pad=pad,side=side,timer=timer,facing=facing)
            before,after=(invoke(rom,**options)for rom in(raw,image))
            counts['wall_entry_vectors']+=1
            hold=action==1 and mode not in(0,4)and timer and pad==side
            if hold:
                assert after['alignments']==0 and after['actions']==[],(options,before,after)
                assert before['alignments']==1 and before['actions']==[47]
                assert after['source_x']==441 and after['health']==5 and after['lives']==2
                counts['native_contact_held_without_donor_recoil']+=1
                if len(examples)<4:examples.append(dict(input=options,before=before,after=after))
            else:
                assert before==after,(options,before,after)
                counts['reversal_jump_Up_air_and_no_contact_exact']+=1
    for material in(0,1,20):
        before,after=(invoke(rom,material=material,entry=TAIL_START)for rom in(raw,image))
        assert before==after,(material,before,after)
        counts['finite_world_tail_exact']+=1
    old,new=(Pipe.extract(rom)[0]for rom in(raw,image))
    assert old[1:]==new[1:]
    assert old[0][0xDE0:0xDE2]==new[0][0xDE0:0xDE2]==bytes.fromhex('f009')
    assert old[0][0x884:0x8bb]==new[0][0x884:0x8bb]
    assert old[0][0x9e3:0xa09]==new[0][0x9e3:0xa09]
    assert old[0][0xa00]==new[0][0xa00]==0x60
    _,labels,_=Previous.World.assemble(HOLD_SOURCE,{},origin=PREFIX_START,check_entries=False)
    for latch in(0,1,2):
     for pad in(0,1,2,8,9,10,64,128,129,255):
      for action in(0,1,4,7,13,17,28,49,74,85,91):
       for phase in(0,1,2,3,127,255):
        memory=bytearray(Previous.P.base_memory(image))
        memory[0xC08D],memory[0xDC],memory[0xC616],memory[0xC0A6]=latch,pad,action,phase
        cpu=MPU(memory=memory,pc=labels['PhaseHold'])
        cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=81,71,109,0x61,224
        cpu.stPushWord(0x5AFF)
        for _ in range(40):
            if cpu.pc==0x5B00:break
            cpu.step()
        else:raise AssertionError('Hold phase bound')
        held=bool(latch and latch==pad and action==1)
        assert cpu.a==(1 if held else phase)
        assert memory[0xC08D]==(latch if held else 0)
        assert(cpu.x,cpu.y,cpu.sp)==(71,109,224)
        assert cpu.p&0x4D==0x61&0x4D
        counts['phase_hold_and_clear_vectors']+=1
    return dict(counts=dict(counts),examples=examples,
                traced_cause='A9B3/D672/C427441to436 thenA9C9action47/A1CA436to425; native8A:A2DC434to433 is correct',
                scope='Seeded control-entry CPU fixtures with external geometry/animation stubs; root native trace supplies causal writer evidence; no Mesen/IRQ/full-route claim',
                discarded_ADE0_trial=True,native_wall_routine_unchanged=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=compose(raw);proof=check(raw,image)
    proof.update(parent_SHA256=H(raw),candidate_SHA256=H(image),inverse_exact=True,
                 source_SHA256=H(Path(__file__).read_bytes()),native_run=False,installed=False)
    args.output.mkdir(exist_ok=True)
    rom=args.output/'candidate.nes'
    if not rom.exists()or rom.read_bytes()!=image:rom.write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({k:v for k,v in proof.items()if k!='examples'}),flush=True)


if __name__=='__main__':main()
