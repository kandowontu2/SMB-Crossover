"""Current continuous-WWF queue/clock ownership and native comparison scope.

Static assembly/byte binding only. No Mesen, target execution, ROM output,
whole composer, sound generation or packet mask.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_wwf_continuous_1212 as W
import study_card_music_bpl_1225 as Plan
import qualify_music_c108_nonadmitted_1225 as Store

ROOT=Path(__file__).resolve().parents[2];H=lambda b:sha256(b).hexdigest()
KEY='Music_Hogan_continuous_clock_ownership_1225'


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Plan.PIN
    records=Plan.local_records(raw);candidate=Plan.apply(raw,records);assert Plan.apply(candidate,records,True)==raw
    assert H(candidate)=='451bc7a99942bae11edcb903d0cf7406025c7ede8665f0dee861efbafdcf7705'
    bundle=W.First.Extent.Imported.P.W.Symbols.bundle();address=W.First.Extent.Imported.P.W.address
    symbols={n:address(bundle,n)for n in W.First.SYMS};symbols['OriginalThemes']=W.TABLE
    defs='\n'.join(f'{n}=${v:04x}'for n,v in symbols.items())
    slots=dict(W.First.SLOTS,ENTRY=(0xbfb1,71))
    obj=W.First.Extent.Imported.Asm.assemble(defs+'\n'+W.SOURCE,slots)
    a1=raw[W.DATA:W.DATA+8192];assert candidate[W.DATA:W.DATA+8192]==a1
    for n,(pc,cap)in slots.items():assert len(obj['images'][n])==cap and a1[pc-0xa000:pc-0xa000+cap]==obj['images'][n]
    assert a1[W.TABLE-0xa000:W.TABLE-0xa000+6]==bytes(W.THEMES)
    original=W.Packet.source_program();oz=original['symbols']
    assert oz['WfAudioScratch']==0xbfa7
    # Driver decoder/core outside the two reviewed wrapper slots and6Btable
    # remains source literal. The mutable save frame/footer is data, notcode.
    edited=set(range(0x77,0x97))|set(range(0x1fb1,0x1ff8))|set(range(W.TABLE-0xa000,W.TABLE-0xa000+6))
    assert all(x==y for i,(x,y)in enumerate(zip(a1,original['image']))if i not in edited)
    reads=[r for r in obj['instructions']if r['op']=='LDA'and r.get('operand')==symbols['AreaMusicQueue']]
    assert len(reads)==1
    calls={n:[r['pc']for r in obj['instructions']if r['op']=='JSR'and r.get('operand')==symbols[n]]for n in('WfAudio_E22E','WfAudio_E249','WfAudio_E4DE')}
    assert all(len(v)==1 for v in calls.values())
    stores=[]
    for post,head,register in((0xa96b,0xa968,0x4002),(0xa9c3,0xa9c0,0x4006),(0xaa02,0xa9ff,0x400a),(0xaad4,0xaad1,0x5015)):
        at=16+29*8192+(head&8191);wanted=b'\x8d'+register.to_bytes(2,'little')
        assert raw[at:at+3]==candidate[at:at+3]==wanted and post==head+3
        stores.append(dict(physical_PRG=29,native_write_callback_PC=post,STA_head=head,address=register,bytes=wanted.hex()))
    source_path=ROOT/'build/card-music-bpl-roster-1225/receipt.json';native=json.loads(source_path.read_bytes())
    pair=[r for r in native['rows']if r['name']=='HULK HOGAN'][-2:];assert [r['kind']for r in pair]==['AEC2','private']
    native_rows=[];absolute=[]
    for r in pair:
        q=r['qm']['bpl_probe'];packets=[x for x in q['raw_packets']if x['in_NMI']and x['address']not in(0x4014,0x4016)]
        by_frame={}
        for x in packets:by_frame.setdefault(str(x['frame']),[]).append([x['address'],x['value']])
        native_rows.append(dict(kind=r['kind'],request=q['requests'],Task_heads=q['tasks'],absolute_frame_audio=by_frame,
            raw_packet_SHA256=H(json.dumps(q['raw_packets'],separators=(',',':')).encode()),full_row_SHA256=H(json.dumps(r,separators=(',',':')).encode())))
        absolute.append(by_frame)
    common=set(absolute[0])&set(absolute[1]);assert common=={'721'}and absolute[0]['721']==absolute[1]['721']==[[0x5015,0]]
    fields={n:address(bundle,n)for n in('AreaMusicQueue','EventMusicQueue','GamePauseStatus','WfState','WfAudioSavedP','GuestNativeEnable','WfHostReady')}
    q=dict(schema='hogan-continuous-music-clock-ownership-1225/v1',passed=True,static_only=True,CPU_executions=0,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(candidate),
        unchanged_audio_PRG29_SHA256=H(raw[16+29*8192:16+30*8192]),current_WRAM1_packet_SHA256=H(a1),
        source_bindings={str(Path(m.__file__).relative_to(ROOT)).replace('\\','/'):H(Path(m.__file__).read_bytes())for m in(W,W.First,W.Packet,Plan)},
        retained_source_member_SHA256=original['original_member_SHA256'],exact_source_CODE_entry71_pick32_and_table6=True,
        fields=fields,wrapper_symbols=obj['symbols'],driver_entries={n:symbols[n]for n in('WfAudio_E22E','WfAudio_E249','WfAudio_E4DE')},
        actual_AreaMusicQueue_read=reads[0],actual_init_and_tick_call_sites=calls,wrapper_compiled_instructions=obj['instructions'],
        private_driver_state=dict(raw_WRAM=1,scratch_half_open=[0xbfa7,0xbfb1],theme_latch=0xbfa7,source_request=0xbfa8,initialized_flag=0xbfaa,
            raw_C_WRAM=2,channel_state_half_open=[0xc500,0xc5c0],active_music_channel_bytes=[0xc500,0xc504,0xc508,0xc50c],actor_index=0xc02b),
        ownership='WWF starts/advances from its accepted Mode1/fullcookie/ReadyA7 NMI path, not fromthefirst SMB AreaMusicQueue write. A freshscratch0 withqueue0 stillselects theactor groundtheme andinitializes/ticks once.',
        queue_semantics='ContinuousWfPick resolvesrequest1 toactor groundtheme, CMPsthetheme latch andstoresit whilepreservingZ. Same-theme requestsdoNOTcallInitTrack whileanyof4musicchannelsisactive. A changedtheme orall4channelsinactive DOESinitialize, andmustretain shifted-init comparison semantics.',
        Hogan_ground_theme=int(W.THEMES[0]),same_request_is_not_a_clock_anchor=True,
        native_write_time_PC_bindings=stores,native_input_receipt_SHA256=H(source_path.read_bytes()),retained_native_rows=native_rows,
        existing_native_evidence='Parentrequestframe720 watchesNMIs721/722; candidaterequest719 watches720/721. TheonlycurrentlycommonabsoluteNMIframe721isexact. Parent720andcandidate722arenotcapturedhere, sothisreceiptdoesnotwaivetheFD/F8/A9writes ordeclaretheaudio comparisonpassed.',
        required_narrow_native_observation=dict(start='Actual Mode1Task11 head3:B62C beforebothrequests; currentrows placebothTask11 atframe719.',
            capture='Keepall rawaudio writes withabsoluteframe/NMIordinal andphysicalwritePC. RecordWRAM1BFB1 entry, queue-read, E22E/E249/E4DE entries, thetheme latch/queuevalue/4activechannels, pause andowner atthoseactualboundaries.',
            equality='Requireequal initializeddriver state/tickordinal atcommonTask11 ingress, identical source theme+noInitTrack restart onbothsame-themequeue reads, and exact ordered audio packets overthe SAME absoluteNMIs throughstage entry. Alternativelycompareequal actualdriver-tickordinals onlyafterbindingfirstinitandproving noextra/missingtick; donotmerelyrenumberrequestNMIs.',
            no_ignored_audio_registers=True,all_prior_raw_packets_retained=True),
        remaining='NativeHoganclock/queue read/init observations arepending root. Firsttick ownershipandpropercomparisonpredicateareidentified; neitherrequestindependenceforallstates norconstantwaveform/timingisclaimed.')
    path=output/'receipt.json'
    with patch.object(Store,'KEY',KEY):Store.save(path,q)
    print('HOGAN_MUSIC_CLOCK',H(json.dumps(q,separators=(',',':')).encode()),'queue_read',hex(reads[0]['pc']),'calls',calls,flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
