"""Current source-entry/publisher census for the unmounted FF cleanup draft.

This closes the typed reflow ingress and direct publisher inventories.  It
does not turn sampled clean-OAM observations into a full producer theorem.
"""
from hashlib import sha256
from pathlib import Path
import json
from py65.devices.mpu6502 import MPU

import study_ff_unused_tag_clean_v2_1204 as V2
import compose_shared_lag_pair_1204 as Joint
import compose_shared_parodius_music_v5_1204 as V5
import compose_shared_metroid_mask_selector_v2_1203 as Rogue
import compose_shared_ff_frame_cache_1203 as Cache
import study_shared_ff_gate_dispatch_1203 as Gates
import audit_ff_retired_palette_funding_1110 as Walk
import prince_cold_header_compact_1130 as Prince
import check_shared_tail_residency_1130 as Residency

ROOT=V2.ROOT;H=V2.H
SPANS=((0xa289,0xa2cc),(0xbecf,0xbfe0))
inside=lambda p:any(a<=p<b for a,b in SPANS)
READS={'LDA','LDX','LDY','CMP','CPX','CPY','AND','ORA','EOR','ADC','SBC','BIT'}


def get(raw,bank,pc,n):
    at=16+bank*8192+(pc&8191);return raw[at:at+n]


def qualify(raw):
    raw=bytes(raw);assert H(raw)==V2.PARENT
    k=V2.Prior.Old.kernel(raw);assert H(k)==V2.Prior.KERNEL
    previous=Joint.inverse(raw);base=Rogue.inverse(V5.inverse(previous));ddfd=Cache.inverse(base)
    gates=Gates.gate_rows(ddfd);assert len(gates)==34
    b0=bytearray(get(base,62,0xa000,8192));b1=bytearray(get(raw,62,0xa000,8192))
    b0[0xf0e:0xf1e]=b1[0xf0e:0xf1e]=bytes(16)
    assert b0==b1
    gate_hits=[(q['head'],q['names'],q['target'])for q in gates if inside(q['target'])]
    assert not gate_hits
    roots=[q['target']for q in gates]+[0xbecf,0xa289,0xa2cc,0xb68b,0xb679,0xb670]
    heads,calls,indirect=Walk.walk(k,roots)
    assert not indirect
    near=[];rel=[];readers=[]
    for pc,row in heads.items():
        n=row['bytes'];mn,mode=row['mnemonic'],row['mode']
        code=k[pc-0xa000:pc-0xa000+n]
        v=int.from_bytes(code[1:],'little')if n>1 else None
        if mn in('JSR','JMP')and mode=='abs'and inside(v)and not any(a<=pc<b and a<=v<b for a,b in SPANS):near.append((pc,mn,v))
        if mode=='rel':
            target=(pc+2+int.from_bytes(code[1:],'little',signed=True))&65535
            if inside(target)and not inside(pc):rel.append((pc,mn,target))
        if mn in READS and mode in('abs','abx','aby'):
            end=v+(255 if mode!='abs'else 0)
            if any(v<b and end>=a for a,b in SPANS):readers.append((pc,mn,mode,v,end))
    assert near==[(0xbf08,'JSR',0xa289),(0xbf8d,'JSR',0xa289)]or sorted(near)==[(0xbf08,'JSR',0xa289),(0xbf8d,'JSR',0xa289)]
    assert not rel and not readers
    # Current actual forwarding body, not the older unlinked reference.
    native=bytes.fromhex('0848ad0260c916d029202daa902468288d6a01a9008d6c01a9a08d6d01a984205a018d6a01a9cf8d6c01a9be8d6d014c0dac')
    assert get(raw,62,0xadde,len(native))==native
    chunks,_,_,_=Prince.extract(raw)
    blobs=[('PRG',raw[16:1048592]),('CHR',raw[1048592:])]+[(f'Prince{i}',q)for i,q in enumerate(chunks)]
    far=[]
    for name,blob in blobs:
        for i in range(len(blob)-14):
            if(blob[i]==blob[i+5]==blob[i+10]==0xa9 and blob[i+2:i+5]==bytes.fromhex('8d6c01')
               and blob[i+7:i+10]==bytes.fromhex('8d6d01')and blob[i+11]==3
               and blob[i+12]in(0x20,0x4c)and blob[i+13:i+15]in(bytes.fromhex('5a01'),bytes.fromhex('2cfe'))
               and inside(blob[i+1]|blob[i+6]<<8)):far.append((name,i))
    assert not far
    table=get(raw,79,0xa000,8192);public=[]
    for row in range(144):
        index=table[0x1975+row];tag=table[0x1a33+index]
        target=table[0x18e5+row]|table[0x1a05+index]<<8
        if tag==3:public.append((row,target))
    assert not public
    rda=[(name,i,raw[bo+i],raw[ho+i])for name,n,bo,ho in Residency.RDA_TABLES for i in range(n)]
    assert len(rda)==224 and not any(q[2]==3 for q in rda)
    pub={}
    for field in(0x7ff8,0x7ffa):
        native_rows=[];chr_rows=[]
        for bank in range(128):
            b=get(raw,bank,0xa000,8192)
            for i in range(8190):
                if b[i]in(0x8d,0x8e,0x8c,0xee,0xce)and b[i+1:i+3]==field.to_bytes(2,'little'):
                    native_rows.append((bank,0xa000+i,b[i],b[max(0,i-10):i+3].hex()))
        b=raw[1048592:]
        for i in range(len(b)-2):
            if b[i]in(0x8d,0x8e,0x8c,0xee,0xce)and b[i+1:i+3]==field.to_bytes(2,'little'):
                chr_rows.append((i//1024,i%1024,b[i],b[max(0,i-10):i+3].hex()))
        private=[(j,i)for j,q in enumerate(chunks)for i in range(len(q)-2)
                 if q[i]in(0x8d,0x8e,0x8c,0xee,0xce)and q[i+1:i+3]==field.to_bytes(2,'little')]
        assert not private
        pub[f'{field:04X}']=dict(native=native_rows,CHR=chr_rows,decoded_Prince=private)
    assert [(b,pc)for b,pc,_,_ in pub['7FFA']['native']]==[(11,0xbf38),(59,0xbfbd),(91,0xaead),(93,0xbe74),(93,0xbe82),(93,0xbe9b)]
    assert [(b,pc)for b,pc,_,_ in pub['7FFA']['CHR']]==[(898,749),(942,888)]
    assert [(b,pc)for b,pc,_,_ in pub['7FF8']['CHR']]==[(900,862),(958,712),(958,841)]
    paths=[Path(m.__file__)for m in(V2,V2.Prior,Joint,V5,Rogue,Cache,Gates,Walk,Prince,Residency)]
    paths += [Path(__file__),ROOT/'src/metasprite_engine.s',ROOT/'src/game.s',ROOT/'src/samus_freeze_render.s',
              ROOT/'tools/reference/ff_fx_world_marker_v1.s',ROOT/'tools/reference/ff_fx_palette_lifecycle_v5.s',
              ROOT/'tools/reference/contra_force_p1_runtime_v1.s']
    return dict(passed=True,scope='Typed current reflow ingress/readers and literal direct publisher inventory; producer history theorem remains separate.',
        input_SHA256=H(raw),private_code_heads=len(heads),registered_gate_count=34,registered_gate_span_targets=gate_hits,
        kernel_near=near,kernel_external_relative=rel,kernel_abs_indexed_readers=readers,kernel_indirect_code=indirect,
        guarded_native_entry=dict(bank=62,PC=0xadde,bytes=native.hex(),flow='Selected22/fullAA2D -> genuine84:A000 completeDrawAll -> stagedBECF viaAC0D'),
        canonical_PRG_CHR_private_far=far,public144_rawRAM3=public,RDA224_rawRAM3=0,
        literal_publishers=pub,
        publishers='Native Samus writesBlue0/1; InventoryInit writes0; CF native restoration writesC0 and packedCF942 writesC0|choice; FFscene93 writes0 then80 withTurn0; FFpacket898 writes80|R4 afterPaint. PackedSamus958 turnwrites stay0/1 and reset0. These exact direct inventories require the initialized source pointer/owner ABI, not arbitrary indirect stores.',
        history_witness='81..85 can only originate in FFpacket after completedPaint. 80 also comes from scene but that scene resetsTurn0. HeartbeatA2CC changesPending only and neverTurn/LastBlue.',
        root_review_hooks=dict(program='study_ff_unused_tag_clean_v2_1204.program(raw)',
            classifier=[0xa289,0xa2c6],delta=[0xa2c6,0xa2cc],Late=[0xbecf,0xbfe0],
            producers_to_close=['allnativeDrawAll attr sources','FFbody/projectiles','FFworldmarker fullSpan','preDraw and postLate tagwriters','reset/foreign lifecycle','IRQ/normal/busyNMI']),
        complete_bit4_producer_theorem=False,new_state_bytes=0,ROM_files=0,CPU_cases=0,
        bindings={p.resolve().relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths})


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();q=qualify(raw)
    print('FF_TAG_CLEAN_SOURCES '+json.dumps(dict(passed=q['passed'],heads=q['private_code_heads'],gates=q['registered_gate_count'],
        near=q['kernel_near'],readers=q['kernel_abs_indexed_readers'],bindings=len(q['bindings']),
        producer_theorem=False,source_SHA256=H(Path(__file__).read_bytes())),separators=(',',':')),flush=True)
