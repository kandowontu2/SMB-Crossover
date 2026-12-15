"""Bind proportional current route/failure/interrupt gates for raw verification."""
from pathlib import Path
import argparse,json
import compose_common_cold_verify_pair_1215 as Change

ROOT=Path(__file__).resolve().parents[2]
PARENT=Change.Build.PARENT
CANDIDATE='ab1bc1b4d4e0c6a856406d7bca1e84658d467902a0dd64d5d963154fe4624aac'
COMPOSER='3c0b6edefdfd5c323f5398d513e2500fe2c5abecce62d6c3c921b1237bdf3a50'
GATES={'Common_cold_verify_pair_routes_1215':'qualify_common_cold_verify_pair_1215.py',
 'Common_cold_verify_pair_faults_1215':'qualify_common_cold_verify_pair_1215.py',
 'Common_cold_verify_pair_ISR_1215':'qualify_common_cold_verify_pair_isr_1215.py'}
D=lambda q:Change.H(json.dumps(q,sort_keys=True,separators=(',',':')).encode())


def run(output):
    raw=Change.Build.Arena.T.ROM.read_bytes();assert Change.H(raw)==PARENT
    image=Change.compose(raw);assert Change.H(image)==CANDIDATE and Change.inverse(image,PARENT)==raw
    assert Change.compose(image)==image and Change.inverse(raw)==raw
    assert Change.H(Path(Change.__file__).read_bytes())==COMPOSER
    delta=[i for i,(a,b)in enumerate(zip(raw,image))if a!=b]
    assert delta and all(Change.AT<=i<Change.AT+139 for i in delta)
    old,new,program,fit=Change.Build.program()
    assert raw[Change.AT:Change.AT+139]==old and image[Change.AT:Change.AT+139]==new
    mapper=16+123*8192+(0xb9d6&8191)
    assert raw[mapper:mapper+40]==program['images']['BB_COLD_MAP']==image[mapper:mapper+40]
    path=output/'receipt.json';outer=json.loads(path.read_bytes());digests={};sources=dict(Change.SOURCES)
    for key,source in GATES.items():
        q=outer[key];assert q['passed']and q['parent_SHA256']==PARENT and q['candidate_SHA256']==CANDIDATE,key
        assert q['composer_source_SHA256']==COMPOSER and q['source_SHA256']==Change.H((ROOT/'tools/audit'/source).read_bytes()),key
        sources['tools/audit/'+source]=q['source_SHA256'];digests[key]=D(q)
    routes=outer['Common_cold_verify_pair_routes_1215'];faults=outer['Common_cold_verify_pair_faults_1215'];isr=outer['Common_cold_verify_pair_ISR_1215']
    assert len(routes['rows'])==10 and len(faults['rows'])==8 and len(isr['rows'])==3
    assert {r['entry']['rows']for r in routes['rows']}=={1,2,8,9}
    assert [r['fault_byte']for r in faults['rows']]==[0,1,254,255,256,4096,8190,8191]
    assert all(r['parent']['verified_bytes']==r['candidate']['verified_bytes']==r['fault_byte']+1 for r in faults['rows'])
    instructions=sum(r['actual_busy_NMI']for r in isr['rows'].values())
    irq=sum(r['hardware_masked_IRQ_checks']for r in isr['rows'].values());assert instructions==irq and instructions>100
    for name in('compose_common_cold_verify_pair_1215.py','finalize_common_cold_verify_pair_1215.py',
        'qualify_prince_cold_bit_reader_1215.py','qualify_prince_cold_bit_reader_isr_1215.py','qualify_lives_portrait_isr_1214.py',
        'study_cf_main_hot_lag_1214.py'):
        sources['tools/audit/'+name]=Change.H((ROOT/'tools/audit'/name).read_bytes())
    for p in(Change.Build.Source.Frozen.WORKER,Change.Build.Source.Frozen.INCLUDE):
        sources[p.relative_to(ROOT).as_posix()]=Change.H(p.read_bytes())
    native_path=ROOT/'build/global-lag-1214/dispatch.json'
    records=json.loads(native_path.read_bytes())['lives_native_foot'][CANDIDATE]
    native={}
    for name in('EXCITEBIKE','PRINCE PERSIA','BUB','DONKEY KONG JR','MINI MARIO','GETSU FUMA','SONIC','JAY MCCRAY','STEVE HERMANN','MEGA GIANT MARIO'):
        record=records[name];r=record['receipt'];state=r['qm']
        assert r['passed']and r['ROM_SHA256']==CANDIDATE and r['controller_only']and not r['script_RAM_writes']
        assert state['name_matches_canonical_menu']and state['stage_display_contract']['passed']and len(state['stage_Main_costs'])>=4
        assert r['menu_foot_pixels']['bounds'][3]==199 and r['menu_foot_pixels']['floor_matches_blue']
        native[name]=dict(observed_SHA256=CANDIDATE,receipt_SHA256=D(r),images_SHA256=[im['SHA256']for im in record['images']],
            menu_foot199_canonical_lives_HUD_first4Main_passed=True,confirm_to_lives_frames=state['confirm_to_lives_frames'])
    result=dict(passed=True,source_qualified=True,private_native_qualified=True,installed=False,
        parent_SHA256=PARENT,candidate_SHA256=CANDIDATE,composer='tools/audit/compose_common_cold_verify_pair_1215.py',composer_SHA256=COMPOSER,
        sources=sources,gate_receipt_SHA256=digests,source_CPU={r['entry']['name']:dict(parent=r['parent']['CPU'],candidate=r['candidate']['CPU'],saved=r['CPU_saved'])for r in routes['rows']},
        footprint=dict(physical_PRG=123,entry=0xaf40,end_exclusive=0xafcb,failure=0xafc9,bytes=139,changed_bytes=len(delta),spare_NOP_bytes=fit['reclaimed_padding'],
            map_B9D6_literal=True,all_descriptors_carriers_CHR_cookies_literal=True,new_storage=0),
        interrupts=dict(actual_busy_NMI=instructions,hardware_masked_IRQ_checks=irq,minimum_SP=min(r['minimum_SP']for r in isr['rows'].values()),
            genuine_contexts=list(isr['rows']),scope='Actual I1 masks hardware IRQ. Busy NMI vectors execute at reached new heads; no unmasked IRQ claim.'),
        private_native=dict(aggregate=native_path.relative_to(ROOT).as_posix(),bucket='lives_native_foot',observed_candidate_SHA256=CANDIDATE,rows=native,
            scope='Root actual controller-only isolated common child; all10 changed common routes. Combined Jay/WWF descendants and installation are separately observed. No native frame-saving claim inferred from source cycle savings.'),
        descriptor_source_correction=routes['retained_staged_owner_correction'],
        induction='Registered rows1..9 and row index0..8; unchanged mapper ADC(row*2+4) cannot carry and returnsY0. Copy instructions preserve carry0, so SBC3 equals old SEC/SBC4 including all flags. Shared row entryY0 is established by zero-page loop and each complete verify page. X3/DEX selects same C-bank/destination; X is reset4 before byte-copy and verify. Every pair member independently compares and branches to fixedAFC9 before another fresh2007 read.',
        behavior='Existing public entry/failure and139B envelope retained. Same zero-write checks, independent fresh PPU source copy/readback order, per-byte mismatch progress, caller frame, public flags, final pointers, maps and ordered private writes. Local inverse restores exact old139B, accepting disjoint descendants.',
        scope='Normal initialized current typed descriptors and actual captured private-frame transport only. Ten registered/staged routes, eight byte-boundary failures and three representative real interrupt contexts. MrGimmick normalStart does not enter this worker; staged84 lead is MegaGiant. No forged descriptor, arbitrary corruption, broad gameplay or native-frame gain claim. Root native integration and installation separate.',
        Mesen_invoked_here=False,ROM_files=0)
    outer['Common_cold_verify_pair_final_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('COMMON_COLD_VERIFY_PAIR_FINAL_PASSED',CANDIDATE,'NMI',instructions,'changed',len(delta),flush=True)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args();run(a.output)
