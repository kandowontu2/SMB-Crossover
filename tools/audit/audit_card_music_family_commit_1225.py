"""Bind current5FFF protocol writers to root's retained native bus events.

No emulator or gameplay schedule executes. Only isolated unchanged protocol
leaves run; raw native failures/events are retained, never normalized away.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
from verify_native_relocation import NesMPU
import study_card_music_bpl_1225 as Plan

ROOT=Path(__file__).resolve().parents[2]
KEY='AEC2_card_music_5FFF_ownership_1225'
H=lambda b:sha256(b).hexdigest()
off=lambda bank,pc:16+bank*8192+(pc&8191)


class Memory(list):
    def __init__(self,raw):
        super().__init__([0]*65536);self.writes=[]
        list.__setitem__(self,slice(0xa000,0xc000),raw[off(63,0xa000):off(63,0xa000)+8192])
    def __setitem__(self,i,v):
        if isinstance(i,int):self.writes.append((i,v))
        return list.__setitem__(self,i,v)


def leaves(raw):
    m=Memory(raw);cases=0;statuses=[p for p in range(256)if p&0xb2==0x32]
    # Actual foreign Main-end contract: A0/N0/Z1 from native FarCall's
    # final LDAargument; C/V/D/I are preserved. This is not a direct arbitrary
    # A/P caller or a busy-NMI register qualification.
    for task in(1,2,3):
        for commit in(0,1):
            for status in statuses:
                for a,v in((0x771,1),(0x773,task),(0x6002,12),(0x5fee,1),
                        (0x5fff,commit),(0x139,255),(0x7ee,255)):list.__setitem__(m,a,v)
                c=NesMPU(memory=m,pc=0xb400);c.a,c.x,c.y,c.p,c.sp=0,73,91,status,224
                c.stPushWord(0x5aff);m.writes.clear()
                for _ in range(100):
                    if(c.pc,c.sp)==(0x5b00,224):break
                    c.step()
                else:raise AssertionError('Main-end bound')
                assert(c.a,c.x,c.y,c.p)==(0,73,91,status)
                writes=[(a,v)for a,v in m.writes if a in(0x5fff,0x7ee,0x139)]
                assert writes==[(0x5fff,0),(0x7ee,0),(0x139,0)]
                assert not any(0x4000<=a<=0x5015 for a,v in m.writes)
                cases+=1
    mask=[]
    for commit in range(256):
        list.__setitem__(m,0x5fff,commit);m.writes.clear()
        c=NesMPU(memory=m,pc=0xb531);c.p=0x31
        for _ in range(3):c.step()
        assert c.pc==0xb539 and m[0x5fff]==commit&1 and m.writes==[(0x5fff,commit&1)]
        if commit in(0,1,2,3,6,7,255):mask.append(dict(before=commit,after=m[0x5fff]))
    list.__setitem__(m,0x5fff,0);m.writes.clear()
    c=NesMPU(memory=m,pc=0xb400);c.a,c.p,c.sp=255,0xb0,224
    for _ in range(4):c.step()
    assert c.pc==0xb407 and m[0x5fff]==1
    assert[(a,v)for a,v in m.writes if a==0x5fff]==[(0x5fff,1)]
    return dict(passed=True,foreign_Main_end_cases=cases,SelectedCharacter=12,OperMode=1,tasks=[1,2,3],
        valid_input_P_values=statuses,Main_end_order=[['5FFF',0],['07EE',0],['0139',0]],
        audio_mask_cases=256,mask_examples=mask,busy_mask_preserves_one=True,
        source_INC_model_writes=[1],native_INC_bus_writes=[0,1],
        scope='Isolated current A63 protocol leaves only. py65 omits NMOS6502 RMW dummy old-value write; native bus metadata below explicitly binds both old/final writes. No Main/NMI schedule, song tick or IRQ qualification.')


def native_receipt(raw):
    path=ROOT/'build/card-music-bpl-native-1225/receipt.json';payload=path.read_bytes();q=json.loads(payload)
    assert q['diagnostic_completed']and len(q['rows'])==8 and q['parent_SHA256']==Plan.PIN
    assert q['candidate_SHA256']=='451bc7a99942bae11edcb903d0cf7406025c7ede8665f0dee861efbafdcf7705'
    # These are callback PCs AFTER the three-byte store/RMW, not heads.
    roles={0xb539:dict(head=0xb536,opcode='8dff5f',inside=True,role='AudioUpdate foreign-owner AND1 protocol acknowledgement'),
        0xb407:dict(head=0xb404,opcode='eeff5f',inside=False,role='Foreground Main-begin INC dummy/final bus writes'),
        0xb42a:dict(head=0xb427,opcode='8dff5f',inside=False,role='Foreground foreign Main-end clear before ready publication')}
    rows=[];groups={}
    for r in q['rows']:
        events=[]
        for e in r['qm']['bpl_probe']['raw_packets']:
            if e['address']!=0x5fff:continue
            role=roles[e['PC']];assert e['in_NMI']is role['inside']
            assert e['physical_type']==47 and e['physical_address']//8192==63
            assert e['physical_address']==63*8192+(e['PC']&8191)
            assert raw[off(63,role['head']):off(63,role['head'])+3]==bytes.fromhex(role['opcode'])
            assert e['PC']==role['head']+3
            events.append(dict(**e,physical_PRG=63,instruction_head=f"{role['head']:04X}",role=role['role']))
        for n in(1,2):
            part=[e for e in events if e['NMI']==n]
            assert[(e['PC'],e['value'])for e in part[:3]]==[(0xb539,0),(0xb407,0),(0xb407,1)]
            assert part[2]['cycle']==part[1]['cycle']+1
            assert all(e['PC']==0xb42a and e['value']==0 for e in part[3:])
        row=dict(name=r['name'],kind=r['kind'],stage_frame=r['qm']['first_stage_frame'],
            stage_phase=r['qm']['controller_frame_phases']['stage'],events=events,
            image_SHA256s=r['image_SHA256'],source_native_script_SHA256=r['script_SHA256'])
        rows.append(row);groups.setdefault(r['name'],{})[r['kind']]=r
    pairs=[]
    for name,pair in groups.items():
        a,b=pair['AEC2'],pair['private']
        assert a['image_SHA256']==b['image_SHA256']and a['qm']['first_stage_frame']==b['qm']['first_stage_frame']
        assert a['audio_first_two_NMIs']==b['audio_first_two_NMIs']
        old=[e for e in rows[2*list(groups).index(name)]['events']if e['NMI']==2]
        new=[e for e in rows[2*list(groups).index(name)+1]['events']if e['NMI']==2]
        if name=='MARIO':assert len(old)==len(new)==4
        else:assert len(old)==3 and len(new)==4 and new[-1]['instruction_head']=='B427'and not new[-1]['in_NMI']
        pairs.append(dict(name=name,inside_NMI_packets_exact=True,images_exact=True,stage_frame=a['qm']['first_stage_frame'],
            stage_input_free_frames=[x['qm']['controller_frame_phases']['stage']['input_free_frames']for x in(a,b)],
            relative_NMI2_protocol_counts=[len(old),len(new)],extra_candidate_write_is_Main_end=name!='MARIO'))
    history=q['previous_attempts'];assert history
    initial=[]
    for r in history:
        p=ROOT/r['exact_evidence'];initial.append(dict(**r,exact_evidence_SHA256=H(p.read_bytes())))
    return dict(passed=True,path=str(path.relative_to(ROOT)),SHA256=H(payload),native_observer_source_SHA256=q['source_SHA256'],
        rows=rows,pairs=pairs,previous_failed_attempts=initial,
        meaning='All relevant native5FFF accesses are physicallyPRG63. Write-time PCs B539/B407/B42A are advanced callback PCs, mapped to headsB536/B404/B427 using exact three-byte instructions and physicalcodeoffsets. INC emits old0 andfinal1 on consecutivecycles. ExtraScrooge/Kirby/Octopus relativeNMI2 zero is foreground Main-end, not an extra AudioUpdate write.',
        scope='Retained root-run private native diagnostics only. This audit launches no emulator, does not relabel them as installed delivery, and retains the initial broad-window failure.')


def bindings(raw):
    spans=[]
    for bank,pc,n,role in((63,0xb400,72,'CurrentMain gate plus exactIsActive predicate'),
            (63,0xb448,16,'NMI owner dispatch rejectsraw12 into foreign fallback'),
            (63,0xb531,11,'Currentforeign AudioUpdate protocolmask writer'),
            (63,0xb4f1,13,'ActiveRogue stableACK; not theScrooge foreign path'),
            (63,0xb5df,20,'Boot-only initial protocolclear'),(126,0x82d9,8,'Mainbegin authenticAFF argument'),
            (126,0x8353,24,'Mainend A0 and actualFarCall toA63:B400')):
        b=raw[off(bank,pc):off(bank,pc)+n];spans.append(dict(physical_PRG=bank,PC=f'{pc:04X}',bytes=n,hex=b.hex(),SHA256=H(b),role=role))
    assert raw[off(63,0xb531):off(63,0xb531)+8]==bytes.fromhex('adff5f29018dff5f')
    assert raw[off(63,0xb425):off(63,0xb425)+5]==bytes.fromhex('a9008dff5f')
    source=('src/rogue_dawn_audio_scheduler_hooks_v5.s','tools/reference/sonic_shared_audio_1110.s',
        'tools/audit/compose_mario_native_music_1211.py','tools/audit/compose_mario_music_current_1211.py',
        'tools/reference/native_game_loop_tail_1110.s','tools/audit/check_native_game_loop_tail_1110.py',
        'tools/audit/audit_current_family_commit_1130.py')
    return dict(spans=spans,source_SHA256s={p:H((ROOT/p).read_bytes())for p in source},
        stale_sources='Old standaloneRdsCommit5FB6 and historicalB544/B428 placements are predecessor evidence. Currentcompiled5FFF/B536/B427 bytes above own this receipt; no oldPIN qualification is relabelled.',
        role='FamilyMainCommit bit0 marks liveMain context; activeRogue may use completed-count bits. Raw12 is rejected by IsActive and clears to0 at every completedMain, independent of task1/2/3. NMI AND1 preserves actualbusy1. Clear0 precedes07EE0/01390 ready publication.',
        safe_comparison='Music-relative NMI buckets include following foregroundMain; moving cue origin shifts whichMain is inside bucket2. Protocol events remain owned by their actualMain/AudioUpdate contexts and must remain in rawledger. No generic5FFF-ignore rule or new byte lease follows.',
        open='Busy/lag/catchupNMI and arbitraryIRQ Y/R6 ABI, title/sharedWriteTopScore and complete release/delivery qualification remain open. This receipt does not close those pathways.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    rom=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=rom.read_bytes();assert H(raw)==Plan.PIN
    q=dict(passed=True,input_SHA256=Plan.PIN,source_SHA256=H(Path(__file__).read_bytes()),
        source_only_audit=True,emulator_launched=False,ROM_files=0,new_allocation=False)
    q['compiled_and_source']=bindings(raw);q['isolated_protocol_leaves']=leaves(raw);q['root_native_binding']=native_receipt(raw)
    with patch.object(Plan,'KEY',KEY):Plan.save(a.output/'receipt.json',q)
    assert H(rom.read_bytes())==Plan.PIN
    print('FAMILY_COMMIT_OWNER',q['passed'],len(q['root_native_binding']['rows']),flush=True)


if __name__=='__main__':main()
