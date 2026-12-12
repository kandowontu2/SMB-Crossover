"""470ba Parodius routing and incremental five-area proposals, source only.

Read current mappings and original cartridge scene selectors. No integration,
ROM/emulator output, full-RAM recurrence, long music scan or asset build.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import traceback

import compose_area_music_1211 as Area
import compose_legacy_area_music_1211 as Legacy
import compose_shared_parodius_music_v5_1204 as C
import check_darkwing_joint_host_v3_1211 as Native
import port_parodius_ordered_music_1203 as Original

T,ROOT,H=Native.T,C.ROOT,C.H
OUT=ROOT/'build/parodius-five-area-study-1211/receipt.json'
CURRENT='470ba0d6115bb0a65901cdf27979ecda68fb81e2bc1196ec0aefe0fca5ca756d'
AREA_BITS=(('overworld',1),('water',2),('underground',4),('castle',8),('bonus',16))


class CPU(Native.CPU):
    recorder=None
    def step(self):
        m=self.memory
        if getattr(m,'pd_route_active',False):
            point=T.point(self)
            if point==(0xe7,0xb812):m.pd_routes['Pre']+=1
            if point[0]==0xab:
                if point[1]==m.pd_symbols['OM23Start']:m.pd_routes['Start']+=1
                if point[1]==m.pd_symbols['OM23Tick']:m.pd_routes['Tick']+=1
        return super().step()


def snapshot(m):
    fields=('SelectedCharacter','VvVariant','OperMode','AreaMusicQueue','EventMusicQueue','AreaType','CloudTypeOverride',
        'AreaMusicBuffer','EventMusicBuffer','XgAudioCharacter','XgAudioSelection','XgAudioStatus','XgAudioEvent',
        'GuestNativeEnable','GuestCombinedEnable','GuestMixMask')
    q={name:T.N.get(m,name)for name in fields if name in m.bundle['syms']}
    q['E']=m.rawtags[3]
    return q


def half_open_spans(values):
    result=[]
    for value in sorted(values):
        if result and value==result[-1][1]:result[-1][1]+=1
        else:result.append([value,value+1])
    return result


def actual_bindings(raw):
    core=C.Data.actual_program()[0];v5=C.program();stream=C.V4.stream_map();fragments=[]
    for row in core['fragments']:
        blob=bytearray(v5['images'].get(row['name'],row['data']))
        if row['CPU']<=stream['call']<row['CPU']+len(blob):
            i=stream['call']-row['CPU'];assert blob[i:i+3]==stream['old_call'];blob[i:i+3]=stream['new_call']
        at=C.off(43,row['CPU']);assert raw[at:at+len(blob)]==blob,('Actual currentE43fragment',row['name'])
        fragments.append(dict(name=row['name'],CPU=row['CPU'],bytes=len(blob),SHA256=H(blob)))
    helpers=C.V3.program()['helpers'];pre=helpers['images']['OM24_PRE']
    assert raw[C.off(103,0xb812):C.off(103,0xb812)+len(pre)]==pre
    assert C.Data.new_streams()['OCTOPUS','loop'][1]==C.Data.new_streams()['TWINBEE','loop'][1]
    parts=C.Data.inputs()[0];sample=parts['sample_data'][0]
    source=Original.SOURCE.read_bytes();assert H(source)==Original.EXPECTED
    current_sample=raw[C.off(43,0xf140):C.off(43,0xf140)+sample['end']-sample['start']]
    assert current_sample==source[16+sample['start']:16+sample['end']]
    used=sum(row['bytes']for row in fragments)+sample['end']-sample['start']+1471+len(stream['images']['OM27_STREAM_MAP'])
    return dict(passed=True,current_E43_fragments=fragments,current_A103_Pre=dict(CPU=0xb812,bytes=len(pre),SHA256=H(pre)),
        current_stream_map=dict(CPU=0xfdf7,bytes=len(stream['images']['OM27_STREAM_MAP'])),
        E43_payload_half_open=[0xf140,0xfe11],E43_payload_bytes=3281,known_live_payload_bytes=used,
        residual_with_dead_old_rest_excluded=3281-used,
        old_rest_unexecuted_tail_candidate=[0xfdf7+len(stream['images']['OM27_STREAM_MAP']),0xfdf7+23],
        dead_tail_reclaim_requires_actual_alias_proof=True,existing_sample_union=[sample['start'],sample['end']],
        actual_E43_sample_SHA256=H(current_sample),
        three_descriptors_but_two_unique_sustained_loops=True,shared_Octopus_TwinBee_plain_loop_SHA256=H(C.Data.new_streams()['OCTOPUS','loop'][1]),
        Pre_uses_no_controller_field=True,area_admission_current=[1],raw_character=18,variants=[1,2,3],OperMode=1,EventMusicQueue_required=0)


def current_routes(raw,core):
    rows=[]
    with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        for hero in('OCTOPUS','TWINBEE','PENTAROU'):
            seed=T.Q.P.start(raw,hero);natural=snapshot(seed)
            assert natural['SelectedCharacter']==18 and natural['XgAudioCharacter']==0xf0 and natural['E']==0xab
            result=dict(hero=hero,natural=natural,areas=[],other_preconditions=[])
            cases=[(name,dict(AreaMusicQueue=bit,EventMusicQueue=0,GamePauseStatus=0))for name,bit in AREA_BITS]
            cases += [('intro32',dict(AreaMusicQueue=32,EventMusicQueue=0)),('star64',dict(AreaMusicQueue=64,EventMusicQueue=0)),
                ('event_priority',dict(AreaMusicQueue=1,EventMusicQueue=1)),('paused_ground',dict(AreaMusicQueue=1,EventMusicQueue=0,GamePauseStatus=1)),
                ('title_release',dict(AreaMusicQueue=0,EventMusicQueue=0,OperMode=0))]
            for name,fields in cases:
                m=T.N.fork(seed);m.pd_route_active=True;m.pd_symbols=core['symbols'];m.pd_routes=Counter()
                T.N.put(m,**fields);before=snapshot(m);snapshots=[];digest=sha256();stores=0
                for _ in range(2):
                    T.clear(m);T.normal_nmi(m);snapshots.append(snapshot(m))
                    for at,value in m.joint_io_writes:
                        if 0x4000<=at<=0x4017 or 0x5010<=at<=0x5015:digest.update(bytes((at&255,value)));stores+=1
                if name=='overworld':assert snapshots[0]['XgAudioCharacter']==0xf0 and m.pd_routes['Start']==1 and m.pd_routes['Tick']==2
                if name in('water','underground','castle','bonus','intro32','star64','event_priority','title_release'):
                    assert all(s['XgAudioCharacter']!=0xf0 and s['E']!=0xab for s in snapshots)
                    assert not m.pd_routes['Start']and not m.pd_routes['Tick']
                if name=='paused_ground':assert m.pd_routes['Start']==1 and not m.pd_routes['Tick'],dict(m.pd_routes)
                row=dict(cue=name,declared_audio_API=True,controller_input_injected=False,before=before,after=snapshots,
                    entries=dict(m.pd_routes),ordered_APU_stores=stores,ordered_APU_SHA256=digest.hexdigest())
                result['areas'if name in dict(AREA_BITS)else'other_preconditions'].append(row)
            rows.append(result);print('PARODIUS_CURRENT_ROUTES '+hero,flush=True)
    return dict(passed=True,rows=rows,normal_NMI_calls=60,all33_SMC_and_full_NMI_return_checked_by_fixture=True,
        scope='Genuinecold/menu/Start worlds plus explicit controller-independent audio cues; no playedwater/underground/castle/bonus/controller route claim.')


def source_inventory():
    raw=Original.SOURCE.read_bytes();assert H(raw)==Original.EXPECTED
    bus=Original.RomBus(raw);headers=[]
    for request in range(0x46,0x9b,4):
        at=0x8da5+3*request;assert bus.peek(at)==0x30
        headers.append(dict(request=request,header=at,channels=[dict(channel=bus.peek(at+3*i)&7,pointer=bus.peek(at+3*i+1)|bus.peek(at+3*i+2)<<8)for i in range(4)]))
    ship=[bus.peek(0xeada+i)for i in range(4)];scene=[bus.peek(0xe937+i)for i in range(11)]
    assert ship==[0x4e,0x52,0x56,0x5a]and scene==[0,0x5e,0x62,0x66,0x6a,0x6e,0x72,0x76,0x7a,0x7a,0x82]
    selector=bytes.fromhex('a496c00ad005a481c88496b937e9a8a560c904b00ea48fa581c9079002a004b9daeaa8982020fe')
    fixed=raw[16+15*8192:16+16*8192];offset=fixed.find(selector);assert offset>=0 and fixed.find(selector,offset+1)<0
    cases=[]
    for mode in(0,4):
        for variant in range(4):
            for scene_index in(1,3,4,6,8):
                m=Original.RomBus(raw);m[0x60]=mode;m[0x8f]=variant;m[0x81]=0;m[0x96]=scene_index
                c=Original.NesMPU(memory=m,pc=0xe000+offset);c.sp=253
                for _ in range(100):
                    if c.pc==0xfe20:break
                    c.step()
                else:raise AssertionError('Originalscene selector finite bound')
                expected=ship[variant]if mode<4 else scene[scene_index];assert c.a==expected
                cases.append(dict(source60_mode=mode,source8F_ship=variant,source96_scene=scene_index,request=c.a))
    prefixes=[]
    for request in(0x5e,0x72,0x6a,0x7a,0x66,0x7e):
        m=Original.RomBus(raw);cpu=Original.NesMPU(memory=m)
        Original.call(cpu,0xc542);Original.call(cpu,0xc58d,request);frames=[];costs=[];digest=sha256()
        for _ in range(256):
            writes,cost,_=Original.call(cpu,0x80a2);frames.append(writes);costs.append(cost)
            for at,value in writes:digest.update(bytes((at&255,value)))
        plain=Original.encode(frames,0x19);packed=Original.lz(plain)
        prefixes.append(dict(request=request,source_play_calls=256,ordered_APU_stores=sum(map(len,frames)),ordered_APU_SHA256=digest.hexdigest(),
            source_peak_cycles=max(costs),source_mean_cycles=sum(costs)/len(costs),prefix_encoded_bytes=len(plain),prefix_packed_bytes=len(packed),
            DMC_physical_half_open=half_open_spans(m.sample_ranges),all_prefix_DMC_inside_existing1281B=all(0x1c040<=at<0x1c541 for at in m.sample_ranges)))
    return dict(passed=True,source_ROM_SHA256=H(raw),source_path=str(Original.SOURCE),music_four_channel_headers=headers,
        original_ship_selector=dict(CPU=0xeada,requests=ship),original_scene_selector=dict(CPU=0xe937,requests=scene),
        actual_scene_selector_code_CPU=0xe000+offset,finite_selector_cases=cases,unassigned_candidate_prefixes=prefixes,
        prefix_scope='Bounded256 originaldrivercalls each, no fullcycle/loop/completeDMCclosure or fullpackedsize claim. No new audio files emitted.')


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,installed=False,release=False,Git=False,
        negative_harness_attempts=['Initial paused-ground expectation incorrectly required two Starts: the first call clears the one-shot cue; corrected to one Start and zero Ticks across both paused calls. No production bytes changed.',
            'The nightly advanced while this study was running, so Area.parent() rejected the newer image. Root supplied Legacy.parent() followed by Area.inverse() to recover the exact pinned 470ba input. No production bytes changed.'])
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=Area.inverse(Legacy.parent());assert H(raw)==CURRENT
        q['actual_input_SHA256']=CURRENT;q['current_bindings']=actual_bindings(raw);save()
        q['current_routes']=current_routes(raw,C.Data.actual_program()[0]);save()
        q['original_inventory']=source_inventory();save()
        q['recommended_incremental_roles']=dict(overworld='Keep each hero existing descriptor0/1/2 (requests52/56/5A)',
            water='Add common original scene1/request5E (Stage1 / pirate island)',underground='Add common original scene6/request72 (Stage6 / ice cave)',
            castle='Add common original scene4/request6A (Stage4 / candy castle labyrinth)',bonus='Add common original scene8/request7A (BonusArea)')
        q['alternative_candidates']=dict(request66='Original scene3 / NES amusement park, not an underground-source stage.',request7E='Catalog Boss1: possible more urgent castle alternative.')
        q['recommended_protocol']=['Admit only exactsinglearea bits1/2/4/8/16, raw18/variant1..3/mode1/EventQueue0; preserve event/Intro32/Star64 fallback.',
            'Use existing threeGround descriptors and append sharedarea descriptors3..6. Onqueue0 retain active sharedselection3..6; preserve variantcomparison only forGroundselection0..2.',
            'This preserves one-shot area cues and SoundTest without inferringAreaType from an unrelated world or adding areaRAM. A missingowner andqueue0 stilldelegateslegacy.',
            'Acquire/release/pause/actualstatus/oldowner retirement/E43 sample lifetimes andallSMC stay explicit; no controller button is a routing precondition.']
        q['space_options']=dict(no_new_scores='Existingthreethemesgiveonlytwosustainedloops, so cannotmeetfive distinctrunningareas.',
            four_new_common_themes=dict(total_descriptors=7,old_table_bytes=18,new_table_bytes=42,growth=24,new_area_RAM_bytes=0),
            minimum_three_new_themes=dict(total_descriptors=6,bonus_reuses_opposite_existing_loop='Oct/Twin use Pentarou; Pentarou use Oct/Twin',
                conditional_five_running_loops_per_hero='Requires three new complete loops distinct from both installed loops and each other.',requires_persistent_area_and_hero_metadata_or_taggedselection=True,
                caveat='Thecurrentvariant-minus1vsselectiontestwouldotherwisewronglyrestart bonus eachupdate.'),
            E43_repack='Currentmapped-streamtrampolineuses11ofold23B; its12Bdead tailplus3B residual mayfund15B afteraliasproof. Seven descriptorsgrow24B, leaving9Btofree; alternativelyrelocateexisting1471BPentaroulooptoA andextendtables safely.',
            new_score_storage='Four original full intro/loop pairs still need separate bounded source-cycle, compression, exact funding and DMC closure. Prefix sizes measure only the bounded prefix; they are not a full-track estimate or guaranteed lower bound.')
        q['catalog_context']=[dict(url='https://nesninja.com/game/nes/parodius',scope='23-entry catalog includes 22 music tracks plus Pause; titles are context, not standalone machine/request authority.'),
            dict(url='https://www.gamingalexandria.com/highquality/fc/Parodius%20Da%21/Parodius%20Da%21%20-%20Manual.pdf',pages=[20,21,22],scope='NES manual: scene1 pirate island, scene3 amusement park, scene4 candy castle labyrinth, scene6 Arctic setting.'),
            dict(url='https://gamefaqs.gamespot.com/nes/579854-parodius-da/faqs/38182',scope='NES walkthrough confirms scene6 enters an ice cave; source binary scene selector supplies request binding, not this guide.')]
        q['next_steps']=['Chooseoneareafirst (water5E) and qualifynewversionedselectiontable/Prebranch, thenaddtheothercommonareas.',
            'Bindcomplete source loops and samples forchosenrequests, exactcurrentfreepool/E43repack/publicalias andnormal/IRQ/NMI/Menu/pause/release proofs beforemount.']
        paths=[Path(__file__),Path(Area.__file__),Path(Legacy.__file__),Path(C.__file__),Path(C.V4.__file__),Path(C.V3.__file__),Path(C.Helpers.__file__),Path(Original.__file__),Path(T.__file__),ROOT/'tools/audit/mike_parodius_rom_probe.py',ROOT/'tools/audit/mike_parodius_music_probe.py',ROOT/'src/parodius_music_ordered_1203.s',ROOT/'docs/qa/character-music-audit-components-1203.json']
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in paths}
        q.update(passed=True,writer_stopped=True,proposal_only=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('PARODIUS_FIVE_AREA_STUDY_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
