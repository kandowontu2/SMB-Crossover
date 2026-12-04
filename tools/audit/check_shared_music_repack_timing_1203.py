"""Small actual-current6502 music backend timing supplement, no ROM output.

Genuine cold/menu/Start worlds supply initialized memory. A sourceAPI area
cue selects each changed record; the unchanged ExpandedAudioTick is invoked
through a canonical SFC frame with its declared C38 view. This measures the
backend plus identical SFC overhead, not complete NMI or whole-tune peaks.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import mean
from unittest.mock import patch

import compose_shared_music_storage_repack_1203 as C
import check_shared_empty_sfx_mix_1202 as T

ROOT=C.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/music-storage-repack-source-1203/receipt.json'
CONTENT=ROOT/'docs/qa/music-storage-repack-component-1203.json'
CONTENT_SHA='78dcc895179a986b6da5115930f852bd49bc1f91c5286b7a2fc2961a460eed13'
COMPOSER_SHA='276e22c406259da999d2c601129d4f802c6725e17e8628270da970a96615f039'
RECORDS=(12,13,32,33,34,35,36)
SELECTION={12:('BASS',3),13:('BASS',4),32:('KIRBY',2),33:('KIRBY',3),
           34:('KIRBY',4),35:('KIRBY',5),36:('KIRBY',6)}


class TimingCPU(T.AuditCPU):
    def step(self):
        m=self.memory
        pc=self.pc;op=m[pc];before=self.p;where=T.point(self)
        if op==0xce:m.music_timing_DEC_abs=getattr(m,'music_timing_DEC_abs',0)+1
        result=super().step()
        if(before^self.p)&64:m.music_timing_last_V_change=dict(point=where,opcode=op,before=before,after=self.p)
        return result


def rebind(memory,image):
    m=T.N.fork(memory);m.bundle=dict(m.bundle,raw=image)
    for window,tag in enumerate(tuple(m.rawtags)):
        if tag&128:m.raw_page(window,tag)
    return m


def invoke_backend(m):
    T.clear(m);m.music_timing_DEC_abs=0
    row=T.N.invoke(m,'ExpandedAudioTick',a=85,x=7,y=91,p=0x31)
    row['DEC_abs_count']=m.music_timing_DEC_abs
    row['hardware_cycles_CE_corrected']=row['CPU']+3*m.music_timing_DEC_abs
    return row


def caller_continuation(m,row):
    cpu=T.N.NesMPU(memory=m,pc=0x916c)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=(row[k]for k in('A','X','Y','P'))+(224,)if False else (row['A'],row['X'],row['Y'],row['P'],224)
    assert bytes(m[0x916c:0x9171])==bytes.fromhex('ad0260c909')
    cpu.step();cpu.step()
    assert cpu.pc==0x9171 and cpu.sp==224
    return cpu,(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp),cpu.processorCycles


def measure(raw,records=RECORDS,frames=128):
    raw=bytes(raw);assert H(raw)==C.PARENT and 1<=frames<=256
    assert H(Path(C.__file__).read_bytes())==COMPOSER_SHA
    image=C.compose(raw);assert H(image)==C.CANDIDATE
    blob=CONTENT.read_bytes();assert H(blob)==CONTENT_SHA
    content=json.loads(blob);assert content['passed']and content['candidate_SHA256']==C.CANDIDATE
    bundle=T.W.Symbols.bundle();assert T.W.address(bundle,'ExpandedAudioTick')==0xc858
    assert (T.W.location(bundle,'ExpandedAudioTick')-16)//8192==38
    worlds={};results={};proposal=C.proposal()
    with T.context(),patch.object(T.N,'NesMPU',TimingCPU):
        for identity in records:
            assert identity in RECORDS
            name,role=SELECTION[identity]
            if name not in worlds:worlds[name]=T.Q.P.start(raw,name)
            source=worlds[name]
            models=[rebind(source,data)for data in(raw,image)]
            for m in models:
                # Explicit internal decoder entryABI; no ND/FamilyMain bit
                # manufacture, gameplay outcome or foreignRAM cache claim.
                m[0x7da1]=0xa6;m[0x5116]=0xa6
                T.N.put(m,AreaMusicQueue=1<<role,EventMusicQueue=0)
            costs=[[],[]];model_costs=[[],[]];dec=[[],[]];deltas=Counter();maps=[Counter(),Counter()];raw_flags=Counter()
            for frame in range(frames):
                rows=[invoke_backend(m)for m in models]
                raw_flags[f"{rows[0]['P']:02X}/{rows[1]['P']:02X}"]+=1
                continuations=[caller_continuation(m,row)for m,row in zip(models,rows)]
                assert continuations[0][1]==continuations[1][1],(identity,frame,'Full actualFE9171 endpoint',
                    [q[1]for q in continuations],[getattr(m,'music_timing_last_V_change',None)for m in models])
                for field,length in(('GuestNativeApu',16),('GuestNativeDirty',16),('XgMusicApu',16),('XgAudioStatus',1),('XgAudioDelay',1)):
                    address=T.W.address(bundle,field)
                    assert T.peek(models[0],address,address+length)==T.peek(models[1],address,address+length),(identity,frame,field)
                apu=[[(a,v)for a,v in m.writes if 0x4000<=a<=0x4017 or 0x5010<=a<=0x5015]for m in models]
                assert apu[0]==apu[1],(identity,frame,'OrderedAPU')
                for side,(m,row)in enumerate(zip(models,rows)):
                    costs[side].append(row['hardware_cycles_CE_corrected']+continuations[side][2]);model_costs[side].append(row['CPU']+continuations[side][2]);dec[side].append(row['DEC_abs_count'])
                    for address,value in m.writes:
                        if address==0x5115:maps[side][value]+=1
                deltas[costs[0][-1]-costs[1][-1]]+=1
                if frame==0:
                    # Real source table lookup reached exactly the intended
                    # record, not a fabricated bytecursor or unrelated tune.
                    for side,m in enumerate(models):
                        depth=T.N.get(m,'XgAudioDepth')
                        if depth:
                            bank=T.N.get(m,'XgAudioStackBank');ptr=T.N.get(m,'XgAudioStackLo')|T.N.get(m,'XgAudioStackHi')<<8
                        else:
                            bank=T.N.get(m,'XgAudioBank');ptr=T.N.get(m,'XgAudioPtr')|T.N.get(m,'XgAudioPtr',1)<<8
                        at=16+(bank&127)*8192+(ptr&8191)
                        spec=proposal['records'][identity]
                        start=spec['file_half_open'][0]if side==0 else next(q['new_half_open'][0]for q in C.plan()[0]if q['id']==identity)
                        assert start<=at<start+64,(identity,'First actual record cursor',side,at,start)
            results[str(identity)]=dict(passed=True,name=name,source_area_role=role,AreaMusicQueue=1<<role,
                frames=frames,ordered_APU_each_frame_exact=True,backend_images_each_frame_exact=True,
                actual_caller_FE9171_full_unmasked_AXYP_SP_each_frame_exact=True,raw_backend_return_P_pairs=dict(raw_flags),
                old_hardware_cycles_mean=mean(costs[0]),new_hardware_cycles_mean=mean(costs[1]),
                old_hardware_cycles_peak=max(costs[0]),new_hardware_cycles_peak=max(costs[1]),
                old_model_cycles_mean=mean(model_costs[0]),new_model_cycles_mean=mean(model_costs[1]),
                old_DEC_abs_count=sum(dec[0]),new_DEC_abs_count=sum(dec[1]),
                saving_histogram=dict(sorted(deltas.items())),mean_cycles_saved=mean(costs[0])-mean(costs[1]),
                worst_frame_regression=max(0,-min(deltas)),old_mapper_A_values=dict(maps[0]),new_mapper_A_values=dict(maps[1]),
                first_frame_initialization_included=True,full_stream_peak_or_mean_claimed=False)
            checkpoint=dict(passed=False,kind='music_backend_timing_checkpoint',parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
                stages=results,planned_records=list(records),frames_per_record=frames,
                executed_source_SHA256=H(Path(__file__).read_bytes()),mount_qualified=False)
            OUT.parent.mkdir(parents=True,exist_ok=True)
            # Smoke probes remain stdoutonly. Formal runs flush one existing
            # aggregate after every completed record, before starting another.
            if not getattr(measure,'smoke',False):
                with OUT.open('w',encoding='utf-8',newline='\n')as f:
                    json.dump(checkpoint,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
            print('MUSIC_BACKEND_TIMING '+json.dumps(dict(record=identity,frames=frames,mean_saved=results[str(identity)]['mean_cycles_saved'],
                old_peak=max(costs[0]),new_peak=max(costs[1]),worst_frame_regression=results[str(identity)]['worst_frame_regression']),separators=(',',':')),flush=True)
    bindings=dict(content['bindings']);bindings.update({CONTENT.relative_to(ROOT).as_posix():CONTENT_SHA,Path(C.__file__).relative_to(ROOT).as_posix():COMPOSER_SHA})
    for path in(Path(__file__),Path(T.__file__),Path(T.N.__file__),ROOT/'tools/audit/verify_native_relocation.py',ROOT/'src/expanded_audio.s'):
        bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    return dict(passed=True,source_CPU_only=True,Mesen=False,ROM_files=0,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        bindings=bindings,stages=results,records=list(records),paired_frames=sum(v['frames']for v in results.values()),
        complete_required_record_set=set(records)==set(RECORDS),runtime_mount_qualified=False,
        cycle_contract='Actual unchanged6502 ExpandedAudioTick via canonicalSFC +actualFE916C LDASelected/CMP9 continuation throughFE9171; identicalSFCand6cyclecallerprefixoverhead includedonbothsides. Everyopcode usesstrictunsupportedtrap. Frozenpy65 DECabsCE timing3 vsNES6 is correctedonlyinthisreport by+3perobservedCE; no global emulator change.',
        actual_caller_contract=dict(entry=[126,0x916c],after=[126,0x9171],bytes='ad0260c909',
            exact_full_AXYP_SP_compared_after_execution=True,P_masks=[],
            raw_backend_P_differences_retained=True,reason='LDA reads onlySelected; CMP9 consumes noincomingcarry and overwritesC/N/Z beforeconditional. V/D/I andallAXY remainstrict; anyunclosedotherflag/registerdifference stillfails.'),
        scope='GenuineBASS/KIRBY cold/menu/Start worlds, explicitvalid sourcearea-cueAPI and declaredC38internalbackendview. First128frames perrequestedrecord, noforced gameplay/ND/Mainmarkers. No completeNMI, fulltunepeak/mean, waveform, IRQ ornative timing claim.',
        records32_36_Meta_shared_data='Alltableuses remainexact, buttimingseed isordinaryKirby; noseparateMetaNMI timing claim.',
        outstanding=['Measure fullNMI/native sourceaudio afterfuturehook/sample mounting; prefixbackendpeaksare notfullsongpeakbounds.',
            'No sourceCPU sample permits audiohooks/Eimage/samplemap/RAM changes ornightly delivery bythishelper.'])


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    parser=argparse.ArgumentParser();parser.add_argument('--records',type=int,nargs='+',default=list(RECORDS));parser.add_argument('--frames',type=int,default=128);parser.add_argument('--smoke',action='store_true');args=parser.parse_args()
    source=C.S.C.Begin.ROM.read_bytes();origin=dict(installed_SHA256=H(source),recovered4163=False)
    if H(source)!=C.PARENT:
        import compose_shared_metroid_mask_selector_v2_1203 as Rogue
        assert H(Path(Rogue.__file__).read_bytes())=='ca48d3c3f3dc95793460654d7da6491eba10e5c28811128b14a682c966bbbed3'
        assert H(source)==Rogue.CANDIDATE
        source=Rogue.inverse(source);assert H(source)==C.PARENT
        origin.update(recovered4163=True,inverse_source_SHA256=H(Path(Rogue.__file__).read_bytes()),recovered_parent_SHA256=H(source))
    measure.smoke=args.smoke
    result=measure(source,tuple(args.records),args.frames);result['input_origin']=origin
    if not args.smoke:
        if OUT.exists():assert json.loads(OUT.read_bytes()).get('kind')=='music_backend_timing_checkpoint'
        OUT.parent.mkdir(parents=True,exist_ok=True)
        with OUT.open('w',encoding='utf-8',newline='\n')as f:
            json.dump(result,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
        print('MUSIC_BACKEND_TIMING_RECEIPT '+json.dumps(dict(passed=True,SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size),separators=(',',':')),flush=True)
