"""UNQUALIFIED typed Inventory ammo-index factoring; memory-only study.

The two actual readers have just published InvIndex==X. This is not a new
public arbitrary-X getter API, cache, ROM writer, installer or completed proof.
No parser worker is allocated by this file.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import argparse
import ctypes
import json
import re

import check_shared_empty_sfx_mix_1202 as T

ROOT = Path(__file__).resolve().parents[2]
PARENT = 'a40030f3404651d74c82eaf23aa67103395b9f9b546e37883866ec8dab04600f'
TAG, TABLE, TABLE_SIZE, INDEX = 0xBB, 0xAE4E, 192, 0x7D90
READERS = (0xA2DD, 0xA855)
MINIMUM = bytes((0,1,2,0,1,2,0,0,0,1,1,1))
LIMIT = bytes((0,9,3,0,3,7,0,0,0,8,6,4))
H = lambda b: sha256(b).hexdigest()
off = lambda pc: 16+(TAG&127)*8192+(pc&8191)

SOURCE = '''
Lookup:
 bcs CarrySet
 jsr Decode
 clc
 rts
CarrySet:
 jsr Decode
 sec
 rts
Decode:
 cpx #192
 bcs HighIndex
 txa
 lsr a
 lsr a
 lsr a
 lsr a
 tax
 lda $7d90
 and #15
 cmp Minimum,x
 bcc NoAmmo
 cmp Limit,x
 bcs NoAmmo
 cpx #5
 beq Pooled
 cpx #10
 beq Pooled
 lda $7d90
 bne Done
Pooled:
 lda $7d90
 and #240
 bne Done
NoAmmo:
 lda #255
Done:
 ldx $7d90
 ora #0
 rts
HighIndex:
 lda $ae4e,x
 rts
'''


def program():
    # Two fixed-length absolute indexed operands; resolve tables after code.
    text = SOURCE.replace('Minimum','$ae00').replace('Limit','$ae10')
    code, _ = T.C.assemble(text,TABLE)
    minimum,limit = TABLE+len(code),TABLE+len(code)+len(MINIMUM)
    text = SOURCE.replace('Minimum',f'${minimum:04x}').replace('Limit',f'${limit:04x}')
    code,labels = T.C.assemble(text,TABLE)
    assert minimum == TABLE+len(code)
    full = code+MINIMUM+LIMIT
    assert len(full) < TABLE_SIZE
    return full,dict(labels,Minimum=minimum,Limit=limit,RetiredTableTail=TABLE+len(full))


def source_table():
    text = (ROOT/'src/inventory_data.inc').read_text()
    body = text.split('InvAmmoIndex:\n',1)[1].split('InvSingleLo:',1)[0]
    rows = [int(v.strip(),0)for line in body.splitlines()if '.byte' in line
            for v in line.split('.byte',1)[1].split(',')]
    assert len(rows) == TABLE_SIZE
    return bytes(rows)


def prototype(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT
    old = source_table()
    assert raw[off(TABLE):off(TABLE)+TABLE_SIZE] == old
    code,labels = program()
    image = bytearray(raw)
    image[off(TABLE):off(TABLE)+len(code)] = code
    for pc in READERS:
        assert raw[off(pc):off(pc)+3] == bytes((0xBD,TABLE&255,TABLE>>8))
        image[off(pc):off(pc)+3] = bytes((0x20,TABLE&255,TABLE>>8))
    image = bytes(image)
    assert raw[off(TABLE)+TABLE_SIZE:] == image[off(TABLE)+TABLE_SIZE:]
    return image,dict(parent_SHA256=H(raw),candidate_SHA256=H(image),getter_bytes=len(code),
        potential_retired_table_bytes=TABLE_SIZE-len(code),
        potential_tail=[labels['RetiredTableTail'],TABLE+TABLE_SIZE],
        reader_patches=[[pc,3]for pc in READERS],new_RAM_bytes=0,
        qualified=False,lease_not_yet_authorized=True)


def finite(raw):
    image,info = prototype(raw)
    pair = []
    for data in (raw,image):
        bus = T.FlatBus(data)
        bus.rawtags[1] = TAG
        list.__setitem__(bus,slice(0xA000,0xC000),data[off(0xA000):off(0xA000)+8192])
        pair.append(T.Strict.Strict(memory=bus,pc=READERS[0]))
    costs = Counter();cases = 0;deepest = 255
    for index in range(256):
        for status in range(256):
            for y in (0,3,127,255):
                for cpu in pair:
                    cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p = READERS[0],224,(index^status),index,y,status
                    cpu.processorCycles = 0
                    cpu.memory[INDEX] = index
                    cpu.memory.writes.clear()
                    for _ in range(100):
                        deepest = min(deepest,cpu.sp)
                        if (cpu.pc,cpu.sp) == (READERS[0]+3,224): break
                        cpu.step()
                    else: raise AssertionError(('Getter bound',index,status,y,hex(cpu.pc)))
                a,z = pair
                assert T.regs(a) == T.regs(z),('Getter AXYP/PC/SP',index,status,y,T.regs(a),T.regs(z))
                # Only additional retired CPU-stack history is written. Live
                # caller bytes and native globals/transport may not differ.
                assert T.peek(a.memory,0,0x17B) == T.peek(z.memory,0,0x17B)
                assert T.peek(a.memory,0x1E1,0x8000) == T.peek(z.memory,0x1E1,0x8000)
                assert all(0x17B<=at<=0x1E0 for at,v in z.memory.writes)
                assert not a.memory.writes
                costs[z.processorCycles-a.processorCycles] += 1
                cases += 1
    return dict(passed=True,stage='finite',**info,cases=cases,all256X=True,all256_raw_P_exact=True,
        Y_values=[0,3,127,255],typed_InvIndex_equals_X=True,deepest_SP=deepest,
        C_V_D_I_B_U_preserved_without_PHP_PLP=True,complete_AXYP_PC_SP_live_stack_native_0000_017A_exact=True,
        exact_high_X_neighboring_data=True,new_mutable_state_or_footer_masks=0,
        extra_dead_CPU_stack_history_not_yet_lifetime_qualified=True,
        cycle_penalty_histogram=dict(sorted(costs.items())),source_CPU_only=True,Mesen=False,output_files=0)


class Count:
    def __init__(self): self.calls = Counter();self.minimum=255
    def run(self,cpu,stop):
        for _ in range(2500000):
            if (cpu.pc,cpu.sp)==stop:return
            p=T.point(cpu)
            if p[0]==TAG and p[1]in READERS:
                assert cpu.memory[INDEX]==cpu.x,('Actual caller index witness',p,cpu.x,cpu.memory[INDEX])
                self.calls[f'{p[1]:04X}']+=1
            self.minimum=min(self.minimum,cpu.sp)
            cpu.step()
        raise AssertionError(('Main bound',T.point(cpu)))


def call_counts(raw,names=('MARIO','BASS','HULK HOGAN','FF FIGHTER','SONIC')):
    assert H(raw)==PARENT
    rows=[]
    with T.context():
        for name in names:
            memory=T.Q.P.start(raw,name)
            for phase,pad in (('idle',0),('Right',1),('A',128)):
                calls=Counter();cost=0;minimum=255
                for _ in range(2):
                    trace=Count();cycles,_=T.B.main_step(memory,pad,trace)
                    calls.update(trace.calls);cost+=cycles;minimum=min(minimum,trace.minimum)
                row=dict(name=name,phase=phase,Main=2,baseline_Main_cycles=cost,
                         actual_getter_calls=dict(calls),minimum_SP=minimum)
                rows.append(row);print('INV_AMMO_COUNTS '+json.dumps(row,separators=(',',':')),flush=True)
    return dict(passed=True,stage='ordinary_Main_counts',parent_SHA256=H(raw),rows=rows,
        source_CPU_only=True,Mesen=False,output_files=0,
        scope='Actual cold/menu/Start plus two idle/right/A Main; no earned weapon, forced inventory or native cadence claim.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=('finite','counts'),required=True)
    parser.add_argument('--names',nargs='+')
    args=parser.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result=finite(raw)if args.stage=='finite'else call_counts(raw,**(dict(names=args.names)if args.names else{}))
    print('INV_AMMO_STUDY '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
