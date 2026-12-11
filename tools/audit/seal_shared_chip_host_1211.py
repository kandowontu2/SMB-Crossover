"""Paired legacy full-NMI controls and final current-source Chip host seal.

The sole output is the existing aggregate. Native and changed-cut IRQ tests
remain root-owned; no ROM, capture, manifest forest or emulator is created.
"""
import argparse
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import check_shared_chip_host_1211 as Host
import qualify_shared_chip_host_1211 as Gates

C,T,ROOT=Host.C,Host.T,Host.ROOT
COMPRESSED=('PIT','RYGAR','LUIGI','BASS','RYU HAYABUSA','SOPHIA III',
            'SCROOGE MCDUCK','KIRBY','META KNIGHT')
NATIVE=('MIKE JONES','LITTLE MAC','VIC VIPER','PENTAROU','OCTOPUS','TWINBEE',
        'MARIO','MEGA MAN','SAMUS ARAN','ROGUE DAWN','BILL RIZER','LINK','SIMON BELMONT')
NAMES=COMPRESSED+NATIVE


class CPU(Host.CPU):
    def step(self):
        m=self.memory
        if getattr(m,'chip_legacy_roots',None) and T.point(self)==(0xa6,C.Old.C.program()['mapping'][0xcb03]):
            root=(m[0x6f39],m[0xde]+256*m[0xdf])
            if root in m.chip_legacy_roots:m.chip_legacy_seen.add(m.chip_legacy_roots[root])
        return super().step()


def rebind(seed,image):
    m=T.N.fork(seed);m.bundle=dict(m.bundle,raw=image)
    for window,tag in enumerate(tuple(m.rawtags)):
        if tag&128:m.raw_page(window,tag)
    m.chip_legacy_roots={tuple(row['new_root']):row['id'] for row in C.Old.C.plan() if 'id' in row}
    m.chip_legacy_seen=set()
    return m


def paired(models,label):
    costs=[]
    for m in models:
        T.clear(m);costs.append(T.normal_nmi(m))
    T.equal(*models,label,[m.empty_nmi['end'] for m in models])
    return costs[1]-costs[0]


def control(raw,image,name):
    # The initialized source world is genuine. All paired calls start from
    # exact forks, then retain all state, score fields, mapper and IO bytes.
    source=T.Q.P.start(raw,name)
    costs=Counter();pairs=0;roots=set();cues=[]
    def run(models,label):
        nonlocal pairs
        costs[paired(models,(name,*label))]+=1;pairs+=1
        roots.update(models[0].chip_legacy_seen|models[1].chip_legacy_seen)
    kinds=('area','event') if name in COMPRESSED else ('area',)
    roles=range(7) if name in COMPRESSED else range(1)
    for kind in kinds:
        for role in roles:
            models=[rebind(source,code) for code in (raw,image)]
            for m in models:T.N.put(m,AreaMusicQueue=(1<<role if kind=='area' else 2),EventMusicQueue=0)
            if kind=='event':
                run(models,('event_ground_prime',role))
                for m in models:T.N.put(m,AreaMusicQueue=0,EventMusicQueue=1<<role)
            for frame in range(16):run(models,(kind,role,frame))
            cues.append(dict(kind=kind,role=role,frames=16,passed=True))
    models=[rebind(source,code) for code in (raw,image)]
    schedule=(('ground',dict(AreaMusicQueue=1,EventMusicQueue=0)),
        ('pause',dict(GamePauseStatus=1)),('paused',{}),
        ('resume',dict(GamePauseStatus=0)),('event',dict(EventMusicQueue=1)),
        ('event_continue',{}),('silence',dict(EventMusicQueue=128)),
        ('silence_hold',{}),('restart',dict(AreaMusicQueue=1)),
        ('hurry',dict(EventMusicQueue=64)),('hurry_continue',{}))
    for label,fields in schedule:
        for m in models:T.N.put(m,**fields)
        run(models,('control',label))
    return dict(passed=True,name=name,complete_normal_NMI_pairs=pairs,
        registered_cues=cues,control_phases=[label for label,_ in schedule],
        actual_registered_records_seen=sorted(roots),additional_NMI_cycle_histogram=dict(costs),
        exact_native_RAM_including_score_and_all33SMC=True,exact_AXYP_SP_live_stack=True,
        exact_private_WRAM_mapper_PPU_OAM_and_ordered_IO=True,
        genuine_parent_cold_menu_Start_then_exact_paired_forks=True,
        source_scope='Registered area/event/pause/Silence APIs and16-frame prefixes. No score normalization, source-bank normalization, dead-field masking, full-song or native cadence claim.')


def pin_proof(q):
    path=Path(C.__file__);name=path.relative_to(ROOT).as_posix();now=path.read_bytes()
    pinned=("CANDIDATE = '"+C.CANDIDATE+"'").encode()
    assert now.count(pinned)==1
    before=now.replace(pinned,b'CANDIDATE = None')
    old=q['bindings'][name]
    assert C.H(before)==old,('Exact lifecycle composer reconstruction',old,C.H(before))
    tree_before=ast.parse(before);tree_after=ast.parse(now)
    assignments=[node for node in tree_after.body if isinstance(node,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='CANDIDATE' for t in node.targets)]
    assert len(assignments)==1 and isinstance(assignments[0].value,ast.Constant)
    assert assignments[0].value.value==C.CANDIDATE
    assignments[0].value=ast.Constant(value=None)
    assert ast.dump(tree_before,include_attributes=False)==ast.dump(tree_after,include_attributes=False)
    return dict(passed=True,before_SHA256=old,after_SHA256=C.H(now),
        exact_byte_delta='The sole CANDIDATE=None assignment becomes the frozen candidate SHA256 literal.',
        AST_equal_after_restoring_one_assignment_to_None=True,
        executed_candidate_and_inverse_reconstructed_after_pin=True,
        executable_constructor_program_funding_and_all_other_source_bytes_unchanged=True)


def seal(q,raw,image):
    assert set(q['legacy_controls'])==set(NAMES)
    assert all(row['passed'] for row in q['legacy_controls'].values())
    pin=pin_proof(q)
    old_bindings=dict(q['bindings']);bindings=dict(q['ownership']['bindings'])
    for name,digest in old_bindings.items():
        path=Path(name);path=path if path.is_absolute() else ROOT/path
        if path.resolve()==Path(C.__file__).resolve():assert digest==pin['before_SHA256']
        else:assert C.H(path.read_bytes())==digest,('Changed lifecycle executor',name)
        bindings[name]=C.H(path.read_bytes())
    for module in (C,C.Old,Host,Gates,T):
        path=Path(module.__file__);bindings[path.relative_to(ROOT).as_posix()]=C.H(path.read_bytes())
    bindings[Path(__file__).relative_to(ROOT).as_posix()]=C.H(Path(__file__).read_bytes())
    for name,digest in bindings.items():
        path=Path(name);path=path if path.is_absolute() else ROOT/path
        assert C.H(path.read_bytes())==digest,('Current sealed binding',name)
    assert C.compose(raw)==image and C.inverse(image)==raw and C.H(image)==C.CANDIDATE
    # Every registered legacy source stream remains exactly as in6fd6. The
    # existing66-stream proof is inherited only for its unchanged inputs.
    for row in C.Old.C.plan():
        if 'id' in row:
            at=row['offset'];n=len(row['after'])
            assert raw[at:at+n]==image[at:at+n]==row['after']
    q.update(passed=True,source_host_qualified=True,source_qualification_sealed=True,
        bindings=bindings,composer_pin_proof=pin,lifecycle_executed_bindings_before_pin=old_bindings,
        legacy_source_control_summary=dict(families=list(NAMES),
            complete_normal_NMI_pairs=sum(r['complete_normal_NMI_pairs'] for r in q['legacy_controls'].values()),
            observed_registered_records=sorted({i for r in q['legacy_controls'].values() for i in r['actual_registered_records_seen']}),
            all66_stored_streams_literal_to_6fd6=True,
            all66_scope='Exact unchanged stored records/decoder plus10,752 finite family-entry cases establish preserved registered routing. Dynamic legacy tests cover the reported reached roots and16-frame cue prefixes only.'),
        source_scope='Exact6fd6 parent; genuineChip/Dale cold/menu/Start, source-original callback/state comparisons,14queue roles128plays each, pause/Silence/title/owner APIs;10,752all256P family-entry pairs; pairedcomplete normalNMI legacy controls. Initialized valid serialized audio, coherent mapper and registered source indices only. No forged bank/pointer, nestedAudioUpdate, arbitrary corrupted savestate or fulltune cadence theorem.',
        retired_tail_scope='Exactly three known retired source NOP runs C9C6/C9CD, CA74/CA7B and CAB5/CAB8 fund16B. Preceding unconditional JMPs and actual local target exclusions are checked; registered source-data/entry domains inherit bound current codec authority. No blanket arbitrary raw-byte-address theorem.',
        IRQ_qualified_by_this_receipt=False,native_qualified_by_this_receipt=False,
        Mesen=False,ROM_files=0,writer_stopped_after_seal=True,
        remaining=['Root changed-cut IRQ vectors, separate native qualification and exact Downloads delivery.'])
    return q


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=Host.OUT)
    ap.add_argument('--names',nargs='+');args=ap.parse_args()
    q=json.loads(args.output.read_bytes());assert q['source_host_qualified'] and not q.get('writer_stopped_after_seal')
    if 'legacy_failure' in q:q.setdefault('retained_legacy_failures',[]).append(q.pop('legacy_failure'))
    raw=C.Old.parent();image=C.compose(raw)
    q.setdefault('legacy_controls',{});q['passed']=False
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        Host.CPU.recorder=None;CPU.recorder=None
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            for name in args.names or NAMES:
                assert name in NAMES
                if name in q['legacy_controls']:continue
                q['legacy_controls'][name]=control(raw,image,name);save()
                print('CHIP_LEGACY '+json.dumps(q['legacy_controls'][name],separators=(',',':')),flush=True)
        if set(q['legacy_controls'])==set(NAMES):seal(q,raw,image)
    except Exception as error:
        q['legacy_failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        save();raise
    save();print('CHIP_SOURCE_SEAL '+json.dumps(dict(passed=q['passed'],sealed=q.get('writer_stopped_after_seal',False),
        SHA256=C.H(args.output.read_bytes()),bytes=args.output.stat().st_size),separators=(',',':')),flush=True)


if __name__=='__main__':main()
