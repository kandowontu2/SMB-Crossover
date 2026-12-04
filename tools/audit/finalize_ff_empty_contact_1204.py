"""Receipt-only consolidation and fresh bounded retired-stack source query.

Historical finite/Main objects are retained verbatim. No CPU matrix, ROM
writer, native emulator or installation is invoked by this producer.
"""
import argparse
import ctypes
import json
import os
from pathlib import Path

import check_ff_empty_contact_safety_1204 as S
import check_ff_empty_contact_isr_1204 as ISR
import check_ff_empty_contact_callbacks_1204 as Callbacks
import check_ff_empty_contact_occupied_1204 as Occupied
import check_ff_empty_contact_ingress_1204 as Ingress

C,T,M,H,ROOT,OUT=S.C,S.T,S.M,S.H,S.ROOT,S.OUT


def path(name):
    p=Path(name);return p.resolve()if p.is_absolute()else(ROOT/p).resolve()


def future(raw,image,cells):
    cells=sorted(set(cells));assert cells and min(cells)>=0x17b and max(cells)<=0x1f7
    old=S.Rogue.inverse(S.V5.inverse(raw));base=S.Cache.inverse(old)
    assert S.Cache.compose(base)==old
    inherited=S.Stack.qualify(base,old,cells)
    assert inherited['passed']and inherited['covered_retired_cells']==cells
    # Exact additional code in delivered b060. Every SP-indexed data read
    # below has a local TSX and addresses the same live current call frame.
    # The code has no stored-SP/TXS or alternative raw/public interior entry.
    frame=[];other=[];indirect=[];heads=0
    chunks=[(q['role'],q['bank'],q['PC'],q['after'])for q in S.V5.V4.helper_extents()if len(q['after'])>1]
    core=S.V5.Data.actual_program()[0]
    fixed=S.V5.program()['images']
    for row in core['fragments']:
        if row['name']not in fixed:continue
        code=bytearray(fixed[row['name']]);start=row['CPU']
        for edit in S.V5.V4.helper_extents():
            if edit['bank']!=43 or not start<=edit['PC']<start+len(code):continue
            i=edit['PC']-start;n=len(edit['after'])
            assert i+n<=len(code)and code[i:i+n]==edit['before']
            code[i:i+n]=edit['after']
        chunks.append((row['name'],43,start,bytes(code)))
    for name,bank,pc,code in chunks:
        assert S.get(raw,bank,pc,len(code))==code
        assert S.get(image,bank,pc,len(code))==code
        ops=S.code_rows(code,pc);heads+=len(ops)
        for at,mn,mode,v,encoded in ops:
            assert mn!='TXS'
            if mode in('inx','iny','ind'):
                indirect.append((name,bank,at,mn,mode,v))
                continue
            if mode not in('abs','abx','aby')or v>=0x2000:continue
            physical=v&0x7ff
            if mode=='abs':assert physical not in cells
            elif physical<=max(cells)and physical+255>=min(cells):
                allowed=(name=='OM24_STATUS'and physical in(0x102,0x103,0x104,0x106,0x107,0x108))or(name=='OM23_WRITER'and physical in(0x102,0x103)and mn in('LDA','LDY','ORA'))
                assert mode=='abx'and allowed,(name,hex(at),mn,mode,hex(physical))
                assert mn in('LDA','LDY','ORA','STA');frame.append((name,bank,at,mn,physical))
    assert frame
    # Exact status frame starts PHP/PHA/TXA/PHA/TYA/PHA thenTSX. Six-byte
    # read is the original saved status A; 7/8 are its still-live callerword.
    status=next(q for q in chunks if q[0]=='OM24_STATUS')[3]
    assert status[:8]==bytes.fromhex('08488a489848babd')and status[8:10]==bytes.fromhex('0601')
    assert bytes.fromhex('babd02019d040168aa68')in status
    writer=next(q for q in chunks if q[0]=='OM23_WRITER')[3]
    assert writer[:13]==bytes.fromhex('08488a489848babd0301bc0201')
    # New contact worker uses two ordinaryPLA to discard precisely its own
    # just-pushed B8A2 JSRword; no indexed/indirect/data stack lookup exists.
    worker=C.program()['images']['SWEEP'];ops=S.code_rows(worker,0xb790)
    assert worker[:3]==bytes.fromhex('2030b0')and bytes.fromhex('6868a918a2ff1860')in worker
    assert sum(mn=='PLA'for _,mn,_,_,_ in ops)==2
    assert not any(mode in('abx','aby','inx','iny','ind')for _,_,mode,_,_ in ops)
    replay=ROOT/'docs/qa/parodius-music-v5-mapped-replay-1204.json'
    evidence=json.loads(replay.read_bytes())
    assert evidence['initialized_ring_bounds']['passed']
    bound=evidence['initialized_ring_bounds']
    assert bound['actual_CPU_ring_increment_cases']==4096 and bound['exhaustive_pureinteger_copy_position_distance_pairs']==4194304
    return dict(passed=True,covered_retired_cells=cells,
        fresh_original_native_private_frame_and_pointer_census=inherited,
        delivered_new_Parodius_code_heads=heads,local_status_live_frame_accesses=frame,
        additional_initialized_pointer_accesses=indirect,
        Parodius_initialized_ring_half_open=[0x7400,0x7c00],
        Parodius_mapped_replay_document_SHA256=H(replay.read_bytes()),
        new_contact_worker_stack_contract='B8A0 JSRB790 pushesB8A2. Its JSRB030 is balanced before flagscan. The twoPLA discard precisely that worker returnword; RTS consumes the original still-live FfHostWeapons callerword. Source-public B700 remainsunchanged asentry. No pointer/SP peek of retiredhistory was added.',
        status_frame_contract='OM24_STATUS localTSX frame offsets2/3/4/6/7/8 reference already-pushed savedvalues and its live manualED callerword; balanced statusExit twoPUSHes create its2/4 fields. No raw interior entry or storedSP/TXS is admitted.',
        ordered_writer_frame_contract='OM23_WRITER beginsPHP/PHA/TXA/PHA/TYA/PHA/TSX. Indexed0103,X is its savedoriginalA and0102,X is its savedoriginalX; the offsets stayaboveSP and are consumed before balancedpops. No retired-cell data lookup is admitted.',
        future_first_read='Original initialized valid descriptors, bounded dataarrays and nonwrapped sourceframes require allocation/write before any named retiredcell can become live again. Remainingunwritten/unread observations are retained verbatim; this is sourcefirst-read closure, not observed overwrite or page1 equality.',
        scope='Current initialized native/private/public owner APIs, coherent admitted ROM music/VRAM pointers and nonnested hardware interrupts. No arbitrary malformed pointers, forged transport descriptors or wrapped stack domain.',
        bindings={**inherited['bindings'],replay.as_posix():H(replay.read_bytes())})


def make_receipt(raw,q):
    assert H(raw)==C.PARENT and q['parent_SHA256']==C.PARENT
    image=C.compose(raw);assert H(image)=='fb382d41f9967dda1c3404f147867fe0e87e7329e9ff888f3a0be5c3d1f5f0c7'
    assert C.inverse(image)==raw and q['candidate_SHA256']==H(image)
    stages=q['stages'];assert not q.get('failure'),q.get('failure')
    assert stages['target_finite']['cases']==8448 and stages['typed_weapon_callbacks']['pairs']==1114
    main=[v for k,v in stages.items()if k.startswith('Main_')]
    occupied=[v for k,v in stages.items()if k.startswith('occupied_FF ')]
    assert len(main)==len(occupied)==8
    assert sum(r['Main_pairs']for r in main)==328 and sum(r['Main_pairs']for r in occupied)==648
    for r in(*main,*occupied):
        assert r['passed']and not any(r['remaining_unwritten_unread'])
        assert not any(r.get('dead_reads',r.get('mirror_normalized_dead_read_before_overwrite',[])))
    assert stages['domains']['passed']
    cells={int(v,16)for v in stages['typed_weapon_callbacks']['retired_history_differences']}
    cuts=vectors=0
    for key in('empty_isr','occupied_isr'):
        r=stages[key];assert r['passed']and r['qualification_complete']
        cells.update(r['retired_cells']);cuts+=r['tested_cuts']
        vectors+=sum(v for k,v in r['vectors'].items()if k!='masked_irq')
        assert r['mirror_read_before_write']==0
    q['future_stack']=future(raw,image,cells)
    q['registered_ingress_review']=Ingress.qualify(raw,image)
    bindings={}
    for mapping in(q.get('source_SHA256',{}),*q['stage_sources'].values(),q['registered_ingress_review']['bindings'],q['future_stack']['bindings']):
        for name,digest in mapping.items():
            p=path(name);assert H(p.read_bytes())==digest,('Executed immutable source binding changed',name)
            key=p.relative_to(ROOT).as_posix()if p.is_relative_to(ROOT)else p.as_posix()
            assert key not in bindings or bindings[key]==digest;bindings[key]=digest
    for mod in(S,ISR,M,C,Callbacks,Occupied,Ingress,S.Stack,S.V5,S.Rogue,S.Cache):
        p=Path(mod.__file__).resolve();bindings[p.relative_to(ROOT).as_posix()]=H(p.read_bytes())
    bindings[Path(__file__).resolve().relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q.update(passed=True,source_qualified=True,qualification_complete=True,
        total_finite_Target_pairs=8448,total_typed_Weapons_callbacks=1114,
        total_Main_pairs=976,total_changed_ISR_cuts=cuts,total_actual_ISR_vectors=vectors,
        source_cycle_saving_empty_Main=1455,source_cycle_saving_measured_occupied_Main=59,
        only_exact_immutable_code_and_derived_cookie_normalization=True,
        RAM_masks=[],SMC_masks=[],hardware_event_masks=[],ROM_files=0,Mesen=False,
        scope='Source-only strict b060 FF empty-contact component: original weapon/projectile update and native spawning retained. All4classes/EasyHard, sourcepower/projectiles/naturalfirstGoomba, fullregisteredTarget function ABI, realbusyIRQ/NMI continuations and freshfuturestack/sourcepointer complement. Native fullroute/visiblelag qualification remains root-owned; no universal60Hz claim.',
        bindings=bindings)
    return q


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    original=OUT.read_bytes();q=make_receipt(raw,json.loads(original))
    assert OUT.read_bytes()==original
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('FF_EMPTY_SOURCE_FINAL '+json.dumps(dict(passed=True,candidate=q['candidate_SHA256'],Main=q['total_Main_pairs'],
        cuts=q['total_changed_ISR_cuts'],vectors=q['total_actual_ISR_vectors'],bindings=len(q['bindings']),
        retired=q['future_stack']['covered_retired_cells'],receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
