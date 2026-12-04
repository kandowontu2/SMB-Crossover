"""Conditional source-only Chip/legacy-music shared-space funding packet.

Consumes the immutable field0/all66 roundtrip proof; does not replay a CPU,
change a codec, mount a driver, reserve RAM or produce a cartridge. Only the
two cleanest declared Chip holes are used. The initialized original-source
ROM/index contract is inherited explicitly, not inferred from sampled calls.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path

from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/chip-music-shared-space-1204/receipt.json'
PARENT='b060ef3c145e2be9dcf6d22207c846c21a21f2945e531cb5dfce6c70540f46a9'
DOCS={
    'V1':('docs/qa/music-storage-capacity-next-1204.json','6504fdb3f252a931fbf5f293dab199124aec4f3a1622a24e85273708e0ec5c18'),
    'V2':('docs/qa/music-storage-capacity-next-v2-1204.json','96e9379d21ddbee84af3a08c71d05ecc990bf9fd98a785507c50c2d541dbc96f'),
    'Chip':('docs/qa/chip-dale-original-music-component-1203.json','90bd14bb8237d37ba06a1408419f95fa1b241d6657742f16fd9837e84a035435')}
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)


def bind(bindings,path,expected=None):
    path=Path(path);path=path if path.is_absolute()else ROOT/path
    actual=H(path.read_bytes())
    if expected is not None:assert actual==expected,('Changed exact source',str(path),expected,actual)
    key=path.resolve().relative_to(ROOT).as_posix()
    assert key not in bindings or bindings[key]==actual
    bindings[key]=actual


def chip_readers(chip):
    entry=chip['code']['CHIP_NATIVE_CODE'];code=bytes.fromhex(entry['data']);start=entry['PC']
    assert(start,len(code),H(code))==(0xd1b0,2676,'1d44d8f3979dfdb5932def9a3ccc74d713f93ecd7f2a30e956c0b664fd983037')
    assert start+len(code)==0xdc24
    heads=[];indirect=[];touch=[];ROM=[];p=0
    while p<len(code):
        mn,mode=MPU.disassemble[code[p]];n=SIZES[mode]
        assert mn not in('???','BRK')and p+n<=len(code)
        v=int.from_bytes(code[p+1:p+n],'little')if n>1 else None
        row=dict(PC=start+p,op=mn,mode=mode,operand=v)
        heads.append(row)
        if mode in('iny','inx','ind'):indirect.append(row)
        if mode in('abs','abx','aby'):
            lo=v;hi=v+(256 if mode in('abx','aby')else 1)
            if max(lo,0xdc24)<min(hi,0xdf00)or max(lo,0xa000)<min(hi,0xa200):touch.append(row)
            if mn not in('JMP','JSR')and v>=0x8000:ROM.append(row)
        p+=n
    assert p==len(code)and len(heads)==1209 and not touch
    low=bytes.fromhex(chip['code']['CHIP_NATIVE_JUMP_SOURCE']['data'])
    high=bytes.fromhex(chip['code']['CHIP_NATIVE_JUMP_TARGET']['data'])
    assert len(low)==len(high)==43
    targets=[a|b<<8 for a,b in zip(low,high)]
    assert min(targets)==0xd35d and max(targets)==0xdb42
    assert all(start<=v<start+len(code)for v in targets)
    sy=chip['source_symbols']
    assert(sy['Ch23MappedC1'],sy['Ch23MappedC5'],sy['Ch23Pointer'])==(0x44,0x42,0x40)
    assert(len(indirect),sum(r['mode']=='ind'for r in indirect))==(18,1)
    assert {r['operand']for r in indirect}=={0x40,0x42,0x44}
    # Bind the actual source mapping producers and sole indirect branch.
    source=chip['source_namespace_assembly']
    for name,field in(('Ch23MapC1High','Ch23Zp+2'),('Ch23MapC5High','Ch23Zp+6')):
        body=source.split(name+':',1)[1].split('  rts',1)[0]
        assert f'lda {field}'in body and 'adc #$22'in body
    read=source.split('Ch23Read:',1)[1].split('Ch23Jump:',1)[0]
    assert 'adc #$22'in read and 'lda (Ch23Pointer),y'in read
    jump=source.split('Ch23Jump:',1)[1]
    assert 'lda Ch23TargetLo,x'in jump and 'lda Ch23TargetHi,x'in jump
    assert 'jmp (Ch23Pointer)'in jump
    return dict(passed_within_inherited_ABI=True,source_assembled_instruction_heads=1209,
        code_half_open=[0xd1b0,0xdc24],code_SHA256=H(code),
        all_X_Y_256_direct_indexed_and_near_hole_consumers=touch,
        all_indirect_instructions=indirect,all_absolute_ROM_data_readers=ROM,
        rebuilt_dispatch_targets43=targets,
        indirect_data_theorem=dict(original_valid_ROM_half_open=[0x8000,0xafb0],
            exact_translation_addend=0x2200,Y_full_range=[0,255],
            mapped_conservative_inclusive_bounds=[0xa200,0xd2ae],
            excluded_holes=[[0xa000,0xa200],[0xdc24,0xdf00]],
            condition='Only initialized valid original-NSF ROM pointers and source command/dispatch indices admitted by the staged Ch23 component. This is not a fresh all-command or full-song theorem; malformed/custom RAM/ROM pointers and arbitrary RawRequest injection are excluded.'),
        other426_bytes_not_used=dict(A=[0xa22b,0xa300],C=[0xdf2b,0xe000],
            reason='Unbounded TargetLo/TargetHi indexed reads can reach these two gaps. The selected two holes need no new dispatch-index restriction.'))


def merge(spans):
    out=[]
    for a,z in sorted(spans):
        if out and out[-1][1]==a:out[-1]=(out[-1][0],z)
        else:out.append((a,z))
    assert all(a[1]<=b[0]for a,b in zip(out,out[1:]))
    return out


def layout(v1,v2):
    g=v1['chip_geometry'];fixed={29,39,47}
    spans=[tuple(r['file_half_open'])for r in g['proposed_stream_placements']if r['id']not in fixed]
    spans +=[tuple(r['file_half_open'])for r in g['remaining_fragments']]
    pool=merge(spans);assert sum(z-a for a,z in pool)==249785
    holes=[(off(100,0xa000),off(100,0xa200)),(off(101,0xdc24),off(101,0xdf00))]
    remaining=sorted(pool+holes);placements=[]
    for r in sorted((r for r in v2['records']if r['id']not in fixed),key=lambda r:(-r['new_bytes'],r['id'])):
        n=r['new_bytes'];possible=[(z-a-n,i)for i,(a,z)in enumerate(remaining)if z-a>=n]
        assert possible,('Contiguous packing failed',r['id'],n)
        _,i=min(possible);a,z=remaining[i]
        placements.append(dict(id=r['id'],bytes=n,file_half_open=[a,a+n],
            encoded_SHA256=r['encoded_SHA256'],decoded_SHA256=r['decoded_SHA256']))
        remaining[i]=(a+n,z)
    assert len(placements)==63
    for i in fixed:
        r=v2['records'][i];a,z=r['old_file_half_open'];assert r['new_bytes']<=z-a
        placements.append(dict(id=i,bytes=r['new_bytes'],file_half_open=[z-r['new_bytes'],z],
            retained_fixed_original_envelope=True,encoded_SHA256=r['encoded_SHA256'],decoded_SHA256=r['decoded_SHA256']))
    assert len(placements)==66
    assert all(max(a['file_half_open'][0],b['file_half_open'][0])>=min(a['file_half_open'][1],b['file_half_open'][1])
               for i,a in enumerate(placements)for b in placements[i+1:])
    shared=[r for r in placements if any(max(r['file_half_open'][0],a)<min(r['file_half_open'][1],z)for a,z in holes)]
    assert[(r['id'],r['bytes'])for r in shared]==[(45,451),(44,271),(1,113),(4,39),(3,35)]
    assert sum(z-a for a,z in remaining)==521
    # Preserve every original component object, not merely total byte counts.
    occupied=[(off(100,0xa200),off(100,0xa22b)),(off(100,0xa300),off(101,0xa000)),
              (off(101,0xc000),off(101,0xdc24)),(off(101,0xdf00),off(101,0xdf2b))]
    assert all(max(a,b)>=min(z,e)for a,z in holes for b,e in occupied)
    return dict(capacity_fit=True,runtime_lease_granted=False,component_bytes=14714,
        target_physical_banks=[100,101],target_raw_ROM_tags=[0xe4,0xe5],
        A_view_bank100=100,C_view_bank101=101,Chip_code_and_original_data_removed_bytes=0,
        exact_Chip_occupied_file_spans=[list(r)for r in occupied],
        two_reused_holes=[dict(physical_bank=100,view='A',CPU_half_open=[0xa000,0xa200],bytes=512),
                          dict(physical_bank=101,view='C',CPU_half_open=[0xdc24,0xdf00],bytes=732)],
        unchanged_original_pool_bytes=249785,additional_hole_bytes=1244,
        dynamic66_minus_fixed3_required_bytes=250508,remaining_source_pool_bytes=521,
        shared_hole_records=shared,all66_proposed_records=sorted(placements,key=lambda r:r['id']),
        remaining_fragments=[dict(file_half_open=[a,z],bytes=z-a)for a,z in remaining if a<z],
        inherited_Parodius_Rygar_and_target_reservations=g['reserved_current_Parodius_Rygar_and_target_spans'])


def qualify(raw):
    raw=bytes(raw);assert H(raw)==PARENT;bindings={};docs={}
    for name,(path,digest)in DOCS.items():
        bind(bindings,path,digest);docs[name]=json.loads((ROOT/path).read_bytes())
    v1,v2,chip=(docs[name]for name in('V1','V2','Chip'))
    assert v1['passed']and v2['passed']and chip['passed']
    assert v1['parent_SHA256']==v2['parent_SHA256']==PARENT
    assert v2['all66_roundtrips_exact']and len(v2['records'])==66
    assert v2['decoded_token_bytes']==1046729 and v2['new_compressed_bytes']==252988
    assert v2['new_savings']==14437 and v2['codec']['escape_length_field']==0
    assert not v2['decoder_changed']and not v2['runtime_funding_lease_qualified']
    assert chip['budget']['code_and_target_tables']+chip['budget']['source_data']==14714
    # Flat executed-source bindings only: never reconstruct old proof trees.
    for doc in(v1,v2):
        for path,digest in doc['bindings'].items():bind(bindings,path,digest)
    for path,digest in chip['bindings'].items():bind(bindings,path,digest)
    bind(bindings,Path(__file__))
    readers=chip_readers(chip);fitting=layout(v1,v2)
    assert raw[off(38,0xcb1d):off(38,0xcb26)]==bytes.fromhex('85e9a6eaa4eb090060')
    assert raw[off(38,0xcb71):off(38,0xcb78)]==bytes.fromhex('c974b003186908')
    return dict(passed=True,conditional_source_capacity_qualified=True,source_only=True,
        CPU_cases=0,codec_roundtrips_replayed=0,Mesen=False,ROM_files=0,
        parent_SHA256=PARENT,candidate_constructed=False,runtime_lease_granted=False,
        bindings=bindings,reader_review=readers,layout=fitting,
        immutable_V2_roundtrip_reference=dict(path=DOCS['V2'][0],SHA256=DOCS['V2'][1],
            records=66,decoded_token_bytes=1046729,new_compressed_bytes=252988,new_savings=14437,
            exact_decoded_tokens_preserved=True,proof_scope='Pure data-model roundtrip, no runtime decoder/timing claim.'),
        conditional_five_byte_decoder_funding=v2['conditional_funding'],
        allocation_scope='A proposed co-placement in two complete source-owned current music banks. Chip component occupancy and all current Parodius/Rygar objects remain intact. Both clean internal holes inherit the staged valid-original-ROM-pointer/index ABI. New macro/decoder reflow, newly moved stream reader ownership, bank hooks, RAM/state lifecycle, mixer/interrupt/full-song/native qualification and adapter code capacity remain required before installation.',
        all_free_521_bytes_are_fragmented=True,
        stale_or_bad_pointer_or_unregistered_raw_API_equivalence_claim=False)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT);args=ap.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result=qualify(raw);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('CHIP_SHARED_SPACE '+json.dumps(dict(passed=True,conditional=True,
        records=66,reused_hole_bytes=1244,remaining_bytes=521,
        receipt=str(args.output.relative_to(ROOT)),SHA256=H(args.output.read_bytes()),bindings=len(result['bindings']))),flush=True)


if __name__=='__main__':main()
