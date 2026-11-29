"""WITHDRAWN: the proposed state tail overlaps live original actor memory.

Independent component.  The shared native dispatcher gains a seven-byte
exact-Prince bridge in the existing Samus head padding.  The predicate lives
in the Prince-only state tail and never runs for another selected character.
"""
import argparse
from functools import lru_cache
import inspect
import json
from pathlib import Path

import prince_private_first_1129 as Loader
import prince_stable_contact_1129 as Assemble

H=Loader.H
PARENT='5b31c83e27ab9206e7680e3c255b77d3270c6fe03aa7f0a7a344eb3f3e8d9937'
NATIVE_BANK=10
WALL_START,WALL_END,CAVE=0xA290,0xA367,0xA418
STATE_BASE,GUARD=0xC0B0,0xC6F7
SELECTOR=''' cmp #38
 bne NativeReturn
 jmp HoistGuard
'''
PREDICATE='''HoistGuard:
 lda $c616
 cmp #10
 bne OriginalWall
 lda $c618
 cmp #1
 bne OriginalWall
 lda $c617
 cmp #137
 bcc OriginalWall
 cmp #144
 bcs OriginalWall
 lda $06
 cmp #$51
 beq HoistTile
 cmp #$c4
 bne OriginalWall
HoistTile:
 ; Both native samples belong to the hoisted actor's vertical span.  The
 ; original source action10 already proved its grip and ceiling clearance.
 lda $a4
 cmp #1
 bne OriginalWall
 lda $05
 clc
 adc #32
 sec
 sbc $bd
 cmp #32
 bcs OriginalWall
 ; Discard only the bridge's return into this wall dispatcher.  Its caller
 ; consumes C as the handled receipt; the original climb keeps X/Y/pose/HP.
 pla
 pla
 sec
 rts
OriginalWall:
 lda #38
 rts
'''


def at(pc):return 16+NATIVE_BANK*8192+pc-0xA000


def assemble(text,fields,origin):
    original=Loader.Pipe.Cold.Lift.F.assemble
    source=inspect.getsource(original).replace('ORIGIN + len(out) < 0x8000','ORIGIN + len(out) < 0xc800')
    scope=dict(original.__globals__,ORIGIN=origin)
    exec(compile(source,__file__+':owned-state-assembler','exec'),scope)
    return scope['assemble'](text,fields)


@lru_cache(maxsize=1)
def baseline():
    raw=Path('build/prince-supported-recovery-reach-1129/candidate.nes').read_bytes()
    assert H(raw)==PARENT
    return raw


@lru_cache(maxsize=1)
def recipe():
    from py65.disassembler import Disassembler
    from py65.devices.mpu6502 import MPU
    raw=baseline();mem=bytearray(65536)
    mem[0xA000:0xC000]=raw[16+NATIVE_BANK*8192:16+(NATIVE_BANK+1)*8192]
    assert mem[CAVE:CAVE+7]==b'\xea'*7
    assert mem[0xA2A0:0xA2A3]==bytes.fromhex('ad0260')
    assert mem[0xA2C5:0xA2C8]==bytes.fromhex('8d0c6b')
    assert mem[0xA3FD]==0x60
    d=Disassembler(MPU(memory=mem));pc=WALL_START;rows=[]
    while pc<WALL_END:
        size,text=d.instruction_at(pc)
        assert not text.startswith('???'),(hex(pc),text)
        rows.append((pc,size,text));pc+=size
    assert pc==WALL_END
    lines=[]
    for pc,size,text in rows:
        lines.append(f'L{pc:04X}:')
        if pc==0xA2C5:continue
        words=text.split()
        if len(words)==2 and words[1].startswith('$'):
            destination=int(words[1][1:],16)
            if WALL_START<=destination<WALL_END and (words[0].startswith('B')or words[0]in('JMP','JSR')):
                text=words[0]+' L'+f'{destination:04X}'
        lines.append(' '+text.lower())
        if pc==0xA2A0:lines.append(' jsr HoistBridge')
    # The copied instruction labels are case insensitive in this assembler.
    text='\n'.join(lines).lower()
    wall,labels=assemble(text,dict(hoistbridge=CAVE),WALL_START)
    assert len(wall)==WALL_END-WALL_START
    assert labels['la29d']==0xA29D and labels['la2a0']==0xA2A0
    assert labels['la2c8']==0xA2C8 and labels['la2e6']==0xA2E6
    bridge,_=assemble(SELECTOR,dict(NativeReturn=0xA3FD,HoistGuard=GUARD),CAVE)
    guard,_=assemble(PREDICATE,{},GUARD)
    assert len(bridge)==7 and GUARD+len(guard)<=0xC800
    return wall,bridge,guard


def components(raw,base_parts=None,reverse=False):
    raise RuntimeError('Withdrawn state allocation: use prince_climb_host_position_1130')
    parts=Loader.extract(raw)[0]if base_parts is None else base_parts
    core,metadata,state,private=parts
    guard=recipe()[2]
    if reverse:
        assert state[GUARD-STATE_BASE:]==guard
        state=state[:GUARD-STATE_BASE]
    else:
        assert STATE_BASE+len(state)==GUARD
        state+=guard
    return (core,metadata,state,private),dict(state_origin=GUARD,guard_bytes=len(guard),
        guard_SHA256=H(guard),native_bank=NATIVE_BANK,native_entry=WALL_START,
        cave=CAVE,guard='Prince38; originala10/mode1/pose137..143; actual51/C4 overlapping body',
        original_Ryu_NativeGuest_entry=0xA29D,original_native_clamp_PC=0xA2E6,
        funded_dead_write='STA SmTempX atA2C5; value retainedinY, never readbywall handler',
        unchanged_prince_action_pose_coordinates_HP=True,Mesen=False)


def native(raw,reverse=False):
    original=baseline();wall,bridge,_=recipe();out=bytearray(raw)
    for pc,new in ((WALL_START,wall),(CAVE,bridge)):
        old=original[at(pc):at(pc)+len(new)]
        a,b=(new,old)if reverse else(old,new)
        assert out[at(pc):at(pc)+len(a)]==a,(hex(pc),out[at(pc):at(pc)+len(a)].hex())
        out[at(pc):at(pc)+len(a)]=b
    return bytes(out)


def compose(parent):
    raise RuntimeError('Withdrawn: C6F7..C733 overlaps original live actor state; use prince_climb_host_position_1130')
    parts,proof=components(parent)
    image=Loader.repack(parent,parts,Loader.extract(parent)[1])
    image=native(image)
    assert inverse(image)==parent
    return image


def inverse(image):
    restored=native(image,reverse=True)
    restored=Loader.repack(restored,components(restored,reverse=True)[0],Loader.extract(restored)[1])
    assert components(restored)[0]==Loader.extract(image)[0]
    return restored


def static_extents(image):
    wall,bridge,guard=recipe()
    return ((138,WALL_START-0xA000,wall),(138,CAVE-0xA000,bridge),(2,GUARD-0xC000,guard))


def check(parent,image):
    import compose_prince_swept_reach_1129 as Model
    N,seed=Model._model(parent)
    _,new_seed=Model._model(image)
    results=[];preserved=0
    def run(raw,*,selected=38,side=2,x=1232,y=142,action=10,pose=138,mode=1,tile=0x51,
            speed=0,entry=WALL_START,initial_a=None,far=False):
        mem=N.fork(seed if raw==parent else new_seed)
        mem.raw_page(1,138);mem.raw_page(2,2)
        N.put(mem,CurrentBank=138,CurrentBankC=2,SelectedCharacter=selected,
            Player_X_Position=x&255,Player_PageLoc=x>>8,Player_Y_Position=y,
            Player_Y_HighPos=1,Player_X_Speed=speed&255)
        mem[3]=side;mem[5]=112;mem[6]=tile
        mem.ram[2][0x616:0x619]=bytes((action,pose,mode))
        if far:
            mem.raw_page(1,3);N.put(mem,CurrentBank=3)
            out=N.invoke(mem,'SamusStopAtWall',a=selected,x=19,y=71,p=0x61)
            assert mem.rawtags[1]==3 and mem.rawtags[2]==2
            return dict(x=mem[0x75]+256*mem[0x5C],far=out,mapping=mem.rawtags)
        c=N.NesMPU(memory=mem,pc=entry);c.a=selected if initial_a is None else initial_a
        c.x=19;c.y=71;c.p=0x61;c.sp=224
        c.stPushWord(0x5AFF)
        for count in range(30000):
            if c.pc==0x5B00:break
            assert mem[c.pc],('Wallguard BRK',hex(c.pc),mem.rawtags)
            c.step()
        else:raise AssertionError(('Wallguard bound',hex(c.pc)))
        assert c.sp==224
        return dict(x=mem[0x75]+256*mem[0x5C],regs=(c.a,c.x,c.y,c.p,c.sp),
            low=bytes(mem[0:0x100])+bytes(mem[0x200:0x6000]),
            sram=bytes(mem[0x6000:0x8000]),instructions=count)
    for x in (1232,1274,255,256):
        for side in (1,2):
            for tile in (0x51,0xC4):
                a,b=run(parent,x=x,side=side,tile=tile),run(image,x=x,side=side,tile=tile)
                assert b['x']==x,(x,side,tile,a,b)
                results.append(dict(x=x,side=side,tile=tile,old=a['x'],new=b['x']))
    for selected in (1,2,3,4,5,6,7,8,9,11,15,20,31,32,37,39,48):
        for side in (1,2):
            a,b=run(parent,selected=selected,side=side),run(image,selected=selected,side=side)
            assert a['x']==b['x']and a['regs']==b['regs'],(selected,side,a,b)
            assert a['low']==b['low'],(selected,side,'low RAM')
            changed=[i for i,(u,v)in enumerate(zip(a['sram'],b['sram']))if u!=v]
            assert set(changed)<={0x6B0C-0x6000},(selected,side,changed)
            preserved+=1
    for options in (dict(action=1),dict(action=7),dict(action=28),dict(mode=2),dict(pose=15),
                    dict(pose=136),dict(pose=144),dict(tile=0x54),dict(tile=0x10),dict(y=111),dict(y=145)):
        a,b=run(parent,**options),run(image,**options)
        assert a['x']==b['x']and a['regs']==b['regs'],(options,a,b)
        preserved+=1
    for speed in (0,1,127,128,255):
        a,b=run(parent,selected=10,entry=0xA29D,initial_a=37,speed=speed),run(image,selected=10,entry=0xA29D,initial_a=37,speed=speed)
        assert a['x']==b['x']and a['regs']==b['regs']and a['low']==b['low'],(speed,a,b)
        preserved+=1
    far=[]
    for side in (1,2):
        a,b=run(parent,side=side,far=True),run(image,side=side,far=True)
        assert b['x']==1232 and b['mapping'][1:3]==[3,2],(a,b)
        far.append(dict(side=side,old=a['x'],new=b['x'],returned_banks=b['mapping']))
    assert inverse(image)==parent
    return dict(passed=True,hoist_cases=results,protected_native_cases=preserved,actual_resident_FarCall_chain=far,
        only_foreign_memory_delta='deadSmTempX write removed; no wall consumer readsit',
        no_emulator=True,route_executed=False)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();parent=baseline()
    image=compose(parent);proof=components(parent)[1]
    proof.update(CPU=check(parent,image),parent_SHA256=H(parent),candidate_SHA256=H(image),
        inverse_exact=True,payload_bytes=Loader.extract(image)[3],installed=False,
        source_SHA256=H(Path(__file__).read_bytes()))
    args.output.mkdir(exist_ok=True)
    (args.output/'candidate.nes').write_bytes(image)
    (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof),flush=True)


if __name__=='__main__':main()
