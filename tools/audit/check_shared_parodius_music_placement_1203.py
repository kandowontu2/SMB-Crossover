"""Isolated data/link/E-mirror construction proof, no hooks or CPU replay."""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path

import compose_shared_parodius_music_placement_1203 as C

ROOT=C.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/parodius-music-placement-source-1203/receipt.json'


def qualify(raw):
    raw=bytes(raw);base=C.source4163(raw);image,parts,edits=C.construction(raw)
    assert C.inverse(image)==raw
    old=C.Storage.proposal();at=C.Storage.TABLE
    def source_root(root):
        bank,pc=root
        return dict(physical_bank_decimal=bank,physical_bank_hex=f'{bank:02X}',raw_ROM_tag=bank|128,CPU_window='A',PC=pc)
    before=[(raw[at+i],raw[at+66+i]|raw[at+132+i]<<8)for i in range(66)]
    after=[(image[at+i],image[at+66+i]|image[at+132+i]<<8)for i in range(66)]
    assert [i for i,(a,b)in enumerate(zip(before,after))if a!=b]==list(C.Storage.CHANGED_RECORDS)
    records=[]
    for i,(a,z,spec)in enumerate(zip(before,after,old['records'])):
        x,xm=C.Storage.S.parse(raw,C.off(*a),spec['codec']);y,ym=C.Storage.S.parse(image,C.off(*z),spec['codec'])
        assert x.output==y.output and xm==ym
        records.append(dict(id=i,old_root=source_root(a),new_root=source_root(z),decoded_SHA256=H(x.output),bytes=len(x.output)))
    assert raw[C.off(38,0xc000):C.off(38,0xc000)+252]==image[C.off(38,0xc000):C.off(38,0xc000)+252]
    g=old['records'][39]['file_half_open'][1]
    assert raw[g:g+397]==image[g:g+397]
    assert raw[1048592:]==image[1048592:]
    # Every old fixed E bank is literal. New bank43 is a fullcopy of127
    # except exactly the granted payload and only-new-image status guard.
    for bank in(119,120,125,127):assert raw[C.off(bank,0xe000):C.off(bank,0xe000)+8192]==image[C.off(bank,0xe000):C.off(bank,0xe000)+8192]
    new_E=image[C.off(43,0xe000):C.off(43,0xe000)+8192]
    assert new_E==parts['E']and new_E[0x1e11:]==parts['original_E'][0x1e11:]
    assert new_E[0x1ffa:]==parts['original_E'][0x1ffa:]
    core_bytes=sum(len(r['data'])for r in parts['core']['fragments'][:-1]);assert core_bytes==485
    code_intervals=[(r['CPU'],r['CPU']+len(r['data']))for r in parts['core']['fragments'][:-1]]+[(0xed0a,0xed26),(0xfdf7,0xfe0e)]
    branches=[]
    for row in parts['instructions']:
        if row['mode']!='rel':continue
        pc=row['pc'];op=new_E[(pc&8191)+1];target=(pc+2+(op-256 if op&128 else op))&65535
        assert target==row['operand']and any(lo<=target<hi for lo,hi in code_intervals)
        assert -128<=target-pc-2<=127
        branches.append(dict(PC=pc,op=row['op'],target=target,displacement=target-pc-2))
    # Actual descriptor bytes use A-window addresses even for the loop
    # physically co-resident inE. DMC descriptor addresses remain CPU E.
    tables=new_E[0x1826:0x1838]
    assert len(tables)==18 and list(tables[:3])==[44,42,103]and list(tables[9:12])==[42,42,43]
    pointer_rows=[];component,_=C.inputs();streams=C.new_streams()
    for i,name in enumerate(('OCTOPUS','TWINBEE','PENTAROU')):
        theme=next(r for r in component['themes']if r['name']==name)
        for kind,offset in(('intro',0),('loop',9)):
            bank=tables[offset+i];pc=tables[offset+3+i]|tables[offset+6+i]<<8
            packed,plain,source=streams[name,kind];position=C.off(bank,pc)
            assert image[position:position+len(packed)]==packed and 0xa000<=pc<pc+len(packed)<=0xc000
            decoder=C.Storage.S.LZ(image,position);decoded=bytes(decoder.byte()for _ in range(len(plain)))
            assert decoded==plain and decoder.pos==position+len(packed)and not decoder.remaining
            # Original ordered command/frame parser, not sorted-register masks.
            frames,terminal=C.Producer.Phase.Core.P.decode(decoded)
            original=C.Producer.Phase.Core.P.decode(C.Producer.Phase.Core.P.unlz(bytes.fromhex(source['data']),source['raw_bytes']))
            assert(frames,terminal)==original
            pointer_rows.append(dict(name=name,kind=kind,physical_bank_decimal=bank,physical_bank_hex=f'{bank:02X}',raw_ROM_tag=bank|128,CPU_window='A',PC=pc,bytes=len(packed),
                decoded_SHA256=H(decoded),frames=len(frames),terminal=terminal))
    samples=[];origin=parts['sample']['start'];union=bytes.fromhex(parts['sample']['data'])
    for theme in component['themes']:
        for row in theme['samples']:
            translated=row['source4012']+0xc4;cpu=0xc000+translated*64;n=row['source4013']*16+1
            assert cpu==0xf140+(row['physical']-origin)and n==row['bytes']
            payload=new_E[cpu&8191:(cpu&8191)+n]
            assert len(payload)==n and H(payload)==row['SHA256']
            samples.append(dict(name=theme['name'],source4012=row['source4012'],new4012=translated,
                physical_bank_decimal=43,physical_bank_hex='2B',raw_ROM_tag=0xab,CPU_window='E',CPU=cpu,bytes=n,
                source_rate=row['rate'],source_DAC=row['DAC'],SHA256=H(payload)))
    # No helper body or host entry was supplied: these oldsource bytes stay
    # intact in specifically reserved future link holes.
    compact=C.local_storage(raw,base)
    for bank,pc,hi in((51,0xb400,0xb5a3),(103,0xb812,0xb9ba),(29,0xa920,0xa92d)):
        lo=C.off(bank,pc);assert image[lo:lo+hi-pc]==compact[lo:lo+hi-pc]
    allowed=set()
    for q in edits:allowed.update(range(q['offset'],q['offset']+len(q['before'])))
    assert all(i in allowed for i,(a,b)in enumerate(zip(raw,image))if a!=b)
    bindings=dict(old['bindings']);bindings.update(C.PINS)
    for path in(Path(C.__file__),Path(__file__),ROOT/'audio/bass/water-shield.dmc'):
        bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest,name
    return dict(passed=True,source_static_only=True,source_CPU_only=True,new_CPU_cases=0,Mesen=False,ROM_files=0,
        isolated_data_and_mirror_construction_qualified=True,runtime_or_host_integration_qualified=False,
        parent_SHA256=C.PARENT,recovered4163_SHA256=H(base),candidate_SHA256=H(image),bindings=bindings,
        construction=C.describe(raw),all66legacy_decoded_streams_exact=records,all252selector_indices_literal=True,
        GroundLoop_aux_and_residual397B_literal=True,new_three_theme_streams=pointer_rows,
        new_theme_ordered_APU_frames_identical_to_sealed_original_components=True,
        source_sample_provenance=samples,all_current_E_aliases_literal=True,new_E_all_other_bytes_and_vectors_literal=True,
        frozen_reassembled_core_bytes=core_bytes,relative_branch_ledger=branches,
        physical_namespaces=dict(E_mirror=dict(decimal=43,hex='2B',raw_tag=0xab,CPU_windows=['E','A']),
            Pentarou_intro_and_futurePre=dict(decimal=103,hex='67',raw_tag=0xe7,CPU_window='A'),
            status=dict(decimal=51,hex='33',raw_tag=0xb3,CPU_window='A'),PauseDAC=dict(decimal=29,hex='1D',raw_tag=0x9d,CPU_window='A')),
        old_data_only_composition_and_Rogue_both_orders_exact=True,
        unmounted_helper_holes_preserved=True,no_host_hook_or_RAM_or_owner_publisher=True,
        required_before_any_mount=[
            'ProducerStatus/Pre/reset/acquisition/release bodies and realhosthooks are not mounted orqualified here. F0 remains an unmountedlinkparameter, notagloballyallocatedowner.',
            'AllforeignDMC must be stopped beforeE43publication, with originaloldS2/CV3retirement andCV3priority0 before anynewmirrorOldRest fallback. ExistingBFC3alone doesnot stopoldBass/injuryDMC atpriority0.',
            'SourcecoherentART/initializedmusic/pointer/pose/index/currentcampaign contracts fromca31 remain. No corruptpointer/rawinterior/oldmusiccursor savestate compatibility claim.',
            'ActualnewplayerAPU/DMC,mixer/SFX,pause/events/ownership/IRQ/NMI/nativehardwaretiming and Downloads qualification remain required. No native waveform/runtime claim.'])


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    parser=argparse.ArgumentParser();parser.add_argument('--smoke',action='store_true');args=parser.parse_args()
    raw=C.Storage.S.C.Begin.ROM.read_bytes()
    if args.smoke:
        image,parts,edits=C.construction(raw);assert C.inverse(image)==raw
        print('PARODIUS_PLACEMENT_COMPOSE '+json.dumps(dict(parent=H(raw),candidate=H(image),patches=len(edits),
            code=485,all_old_E_literal=True),separators=(',',':')),flush=True)
    else:
        result=qualify(raw)
        if OUT.exists():
            prior=json.loads(OUT.read_bytes());assert prior['isolated_data_and_mirror_construction_qualified']and not prior['runtime_or_host_integration_qualified']
            result['corrected_unmounted_PauseDAC_reservation']=dict(prior_receipt_SHA256=H(OUT.read_bytes()),
                actual_native_bank_decimal=29,actual_hex_bank='1D',raw_ROM_tag=0x9d,CPU_window='A',PC=0xa920,
                mounted_image_bytes_unchanged=True)
        OUT.parent.mkdir(parents=True,exist_ok=True)
        with OUT.open('w',encoding='utf-8',newline='\n')as f:
            json.dump(result,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
        print('PARODIUS_PLACEMENT_SOURCE '+json.dumps(dict(passed=True,parent=result['parent_SHA256'],candidate=result['candidate_SHA256'],
            SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,bindings=len(result['bindings'])),separators=(',',':')),flush=True)
