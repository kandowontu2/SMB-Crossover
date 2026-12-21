"""Close static temporary callers/entries and seal the revision namespace."""
from pathlib import Path
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
import argparse,json
import music_source_pin_1221 as Input
import study_jay_menu_deadline_1215 as Deadline
import study_prince_match_stack_1221 as C
import qualify_prince_y_cursor_1221 as YQ


def static_closure(image):
    p=C.program();data=C.P.Packet.carrier(image);base=C.P.DECODER
    regions=[(0xc000,p['main']),(0xc0a9,data[base+0xa9:base+0xc8]),
        (0xc0c8,data[base+0xc8:base+0xd4]),(0xc0d4,p['adapter'][:11]),
        (0xc0e0,p['tail']),(0xc100,data[C.P.Packet.WORKER:C.P.Packet.WORKER+277]),
        (0xc26a,p['extra'])]
    memory=[0]*65536
    for start,code in regions:memory[start:start+len(code)]=code
    dis=Disassembler(MPU(memory=memory));calls=set();entries=[]
    for start,code in regions:
        pc=start;end=start+len(code)
        while pc<end:
            length,_=dis.instruction_at(pc);op=memory[pc];target=None
            if op in(0x20,0x4c):target=memory[pc+1]+256*memory[pc+2]
            elif op in(0x10,0x30,0x50,0x70,0x90,0xb0,0xd0,0xf0):
                delta=memory[pc+1];target=(pc+2+(delta if delta<128 else delta-256))&65535
            if op==0x20 and target==0xc0a9:calls.add(pc)
            if target is not None and 0xc0e0<=target<0xc0e6:entries.append(dict(PC=pc,opcode=op,target=target))
            assert op!=0x6c,'No unclosed indirect branch in temporary decoder'
            pc+=length
        assert pc==end
    assert {(r['PC'],r['target'])for r in entries}=={(0xc0dc,0xc0e0),(p['labels']['MatchFailed']+4,0xc0e0)}
    return dict(all_temporary_GetByte_JSR_callers=sorted(calls),common_tail_direct_entries=entries,
        common_tail_no_other_internal_entry=True,entire_277B_typed_worker_included=True,
        scoped_to_actual_C000_typed_cold_decoder=True)


def run(a):
    path=a.output/'receipt.json';outer=json.loads(path.read_text());q=outer['stack_revision']
    assert outer['rejection']['rejected']and outer['rejection']['actual_fault_spec']==[3,1,767]
    stages=('layout','whole','matched_output_faults','ordinary_output_faults','mount_and_validator','warm','ISR_none','ISR_matched','ISR_ordinary')
    for key in stages:assert q[key]['passed']and not q[key].get('failure'),key
    assert not q.get('failure')
    raw,installed=Input.read();parent=C.Parent.compose(raw);image=C.compose(parent)
    assert C.H(image)==q['candidate_SHA256']and C.H(parent)==q['parent_SHA256']
    source_hashes={name:C.H(Path(__file__).with_name(name).read_bytes())for name in(
        'study_prince_match_stack_1221.py','study_prince_match_cursor_1221.py','study_prince_y_cursor_1221.py',
        'qualify_prince_match_stack_1221.py','qualify_prince_y_cursor_1221.py',
        'check_prince_match_stack_faults_1221.py','check_prince_match_stack_isr_1221.py',
        'check_prince_match_stack_mount_1221.py','check_prince_y_cursor_mount_1221.py',
        'check_prince_y_cursor_faults_1221.py','qualify_prince_byte_restore_isr_1215.py')}
    assert source_hashes['study_prince_match_cursor_1221.py']==outer['composer_SHA256']
    assert source_hashes['study_prince_y_cursor_1221.py']=='9678474fa4e953b6ca197c56a10283b4080be6c171485a9a63cb81ef7a9e74a1'
    assert q['composer_SHA256']==source_hashes['study_prince_match_stack_1221.py']
    assert q['source_SHA256']==source_hashes['qualify_prince_match_stack_1221.py']
    for key in('matched_output_faults','ordinary_output_faults'):
        assert q[key]['source_SHA256']==source_hashes['check_prince_match_stack_faults_1221.py']
        assert len(q[key]['rows'])==9
    for key in('ISR_none','ISR_matched','ISR_ordinary'):
        assert q[key]['source_SHA256']==source_hashes['check_prince_match_stack_isr_1221.py']
    assert q['mount_and_validator']['source_SHA256']==source_hashes['check_prince_y_cursor_mount_1221.py']
    assert q['mount_and_validator']['reuse_wrapper_SHA256']==source_hashes['check_prince_match_stack_mount_1221.py']
    assert q['warm']['source_SHA256']==source_hashes['check_prince_match_stack_mount_1221.py']
    closure=static_closure(image);proof=q['whole']['child']['proof']
    assert closure['all_temporary_GetByte_JSR_callers']==sorted(map(int,proof['GetByte_callers']))
    closure['all8_static_callers_actually_reached']=len(closure['all_temporary_GetByte_JSR_callers'])==8
    assert closure['all8_static_callers_actually_reached']
    ordinary=q['ordinary_output_faults']['rows']
    assert any(r['child_failure']['revised_common_entry']['kind']=='ordinary'for r in ordinary)
    assert all(r['child_failure']['revised_common_entry']['kind']=='inline'for r in q['matched_output_faults']['rows'])
    assert outer['whole']['cycles_saved']-q['whole']['cycles_saved']==4*1559
    assert q['whole']['cycles_saved']==125607
    assert YQ.TimedCPU.cycletime[0xce]==6 and YQ.TimedCPU.cycletime is not YQ.Base.CPU.cycletime
    publisher_parent=Deadline.local(raw);publisher_Y=C.Parent.compose(publisher_parent);rebased=C.compose(publisher_Y)
    assert Deadline.local(image)==rebased and Deadline.local(rebased,True)==image
    assert C.inverse(rebased,publisher_Y)==publisher_Y
    assert C.Parent.inverse(publisher_Y,publisher_parent)==publisher_parent
    isrs=[q[key]for key in('ISR_none','ISR_matched','ISR_ordinary')]
    q['source_qualification']=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,installed=False,installable=False,
        source_SHA256=C.H(Path(__file__).read_bytes()),source_hashes=source_hashes,static_closure=closure,
        normalized_candidate_SHA256=C.H(image),publisher_only_rebased_SHA256=C.H(rebased),
        publisher_only_parent_SHA256=C.H(publisher_parent),installed_input_SHA256=installed,
        corrected_additional_cycles_saved=125607,total_cycles_saved_vs_original=200612,
        exact_revision_cost_vs_rejected='4*1559 = 6236 cycles to preserve original X',
        reached_ISR_cuts=sum(v['reached_cuts']for v in isrs),actual_busy_NMIs=sum(v['actual_busy_NMIs']for v in isrs),
        actual_masked_IRQ_checks=sum(v['masked_IRQ_checks']for v in isrs),minimum_SP=min(v['minimum_SP']for v in isrs),
        local_CE_cycles=6,global_CE_cycles=YQ.Base.CPU.cycletime[0xce],global_CE_table_unchanged=True,
        rejected_counterexample_history_preserved=True,
        preserved_limitations='Same legacy RAM1 PC1904/SP188 fault terminal and fresh public retry; current runtime validator compares first4 cookie bytes, full16 publication/source digest retained. No automatic recovery, native cadence or unmasked IRQ claim.',
        remaining='Root native candidate controls/timing and joint music component composition/delivery qualification.')
    path.write_text(json.dumps(outer,indent=2)+'\n')
    print('PRINCE_MATCH_STACK_SEALED',C.H(path.read_bytes()),path.stat().st_size,C.H(rebased),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
