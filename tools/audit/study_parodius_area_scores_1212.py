"""Four source-bound Parodius area scores, complete ordered streams in memory.

Single aggregate receipt only. No image/ROM/emulator/current-source mutation.
The proposed layout is conditional data placement, not an allocation grant.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import time
import traceback

import port_parodius_ordered_music_1203 as Original
import study_parodius_five_area_routes_1211 as Prior
import compose_ff_class_music_1211 as Classes
import study_music_storage_repack_1203 as Pack

ROOT=Prior.ROOT
H=lambda blob:sha256(blob).hexdigest()
OUT=ROOT/'build/parodius-area-scores-1212/receipt.json'
TRACKS=(('water',1,0x5e),('underground',6,0x72),('castle',4,0x6a),('bonus',8,0x7a))


def call(cpu,entry,a=0):
    m=cpu.memory;cpu.pc=entry;cpu.a=a;cpu.x=cpu.y=0;cpu.p=0x24;cpu.sp=0xfd
    list.__setitem__(m,0x1fe,0xff);list.__setitem__(m,0x1ff,0x7e)
    m.events=[];m.mapper=[];before=cpu.processorCycles
    for _ in range(200000):
        if cpu.pc==0x7f00:break
        assert 0x8000<=cpu.pc<=0xffff,hex(cpu.pc)
        cpu.step()
    else:raise AssertionError(('Source call bound',hex(entry)))
    assert cpu.sp==0xff and not m.bad_writes and not m.io_reads and not m.mapper
    assert all(0x4000<=at<=0x4017 for at,value in m.events)
    return tuple(m.events),cpu.processorCycles-before


def source_theme(raw,role,scene,request):
    m=Original.RomBus(raw);cpu=Original.NesMPU(memory=m)
    assert m.peek(0xe937+scene)==request
    header=0x8da5+request*3
    channels=[dict(channel=m.peek(header+3*i)&7,pointer=m.peek(header+3*i+1)|m.peek(header+3*i+2)<<8)for i in range(4)]
    assert m.peek(header)==0x30
    initial=[]
    for entry,a in((0xc542,0),(0xc58d,request)):
        writes,_=call(cpu,entry,a);initial.extend(writes)
    frames=[];costs=[];seen={};first=None
    for frame in range(18001):
        key=Original.state(m)
        if key in seen:first=seen[key];break
        seen[key]=frame
        writes,cost=call(cpu,0x80a2);frames.append(writes);costs.append(cost)
        if frame and frame%2048==0:print('PARODIUS_AREA_PROGRESS '+role+' '+str(frame),flush=True)
    assert first is not None and first<len(frames),(role,'No complete state closure within18000')
    # Keep only the repeat state now; a second complete period must close it.
    del seen
    loop=frames[first:]
    for expected in loop:
        writes,_=call(cpu,0x80a2);assert writes==expected
    assert Original.state(m)==key
    intro=list(frames[:first])
    if not intro:intro=[frames[0]];loop=frames[1:]+frames[:1]
    intro[0]=tuple(initial)+intro[0]
    parts=[]
    for kind,stream in(('intro',intro),('loop',loop)):
        plain=Original.encode(stream,0x19);packed=Pack.repack(plain)
        assert Original.unlz(packed,len(plain))==plain
        assert Original.decode(plain)==(stream,0x19)
        parts.append(dict(kind=kind,frames=len(stream),raw_bytes=len(plain),packed_bytes=len(packed),SHA256=H(packed),data=packed.hex()))
    expected=[tuple(initial)+frames[0]]+frames[1:first]+frames[first:]*3
    if first==0:expected=[tuple(initial)+frames[0]]+(frames[1:]+frames[:1])*3
    assert intro+loop*3==expected
    configs=set();apu=[0]*24
    for writes in([tuple(initial)]+frames):
        for at,value in writes:
            apu[at-0x4000]=value
            if at==0x4015 and value&16:
                pc=0xc000+apu[18]*64;n=apu[19]*16+1
                physical=[m.physical((pc+i)&65535)for i in range(n)]
                assert physical==list(range(physical[0],physical[0]+n))
                blob=m.image[physical[0]:physical[0]+n]
                configs.add((apu[16],apu[17],apu[18],apu[19],pc,n,physical[0],H(blob)))
    digest=sha256()
    for writes in intro+loop*3:
        for at,value in writes:digest.update(bytes((at&255,value)))
    samples=Prior.half_open_spans(m.sample_ranges)
    return dict(role=role,original_scene_index=scene,source_request=request,source_header_CPU=header,channels=channels,
        source_first_repeat_frame=first,period=len(frames)-first,source_state_SHA256=H(key),complete_nonstack_RAM_APU_maps_repeat=True,
        verified_second_period=True,source_play_calls=len(frames)+len(loop),ordered_three_loop_roundtrip=True,
        three_loop_ordered_APU_SHA256=digest.hexdigest(),first_period_APU_writes=sum(map(len,frames)),
        source_mean_cycles=sum(costs)/len(costs),source_peak_cycles=max(costs),compiled_streams=parts,
        sample_configs=[dict(rate=q[0],DAC=q[1],source4012=q[2],source4013=q[3],source_CPU=q[4],bytes=q[5],physical=q[6],SHA256=q[7])for q in sorted(configs)],
        DMC_physical_half_open=samples,all_DMC_inside_installed_union=all(0x1c040<=at<0x1c541 for at in m.sample_ranges),
        original_ROM_reads=len(m.rom_reads),RAM_reads=sorted(m.ram_reads),RAM_writes=sorted(m.ram_writes))


def subtract(spans,cuts):
    for lo,hi in cuts:
        out=[]
        for a,b in spans:
            if hi<=a or lo>=b:out.append((a,b))
            else:
                if a<lo:out.append((a,lo))
                if hi<b:out.append((hi,b))
        spans=out
    return spans


def layout(raw,rows):
    Parent=Classes.Parent;Joint=Parent.Joint
    q=Parent.authority();spans=[tuple(r['span'])for r in q['packing']['remaining_free_fragments']]
    # Parent.plan includes all FF and DW source-pool extents; reserve both FF
    # banks in full so this data proposal is independent of their future code.
    cuts=[(r['offset'],r['offset']+len(r['after']))for r in Parent.plan()]
    cuts += [(at,at+len(new))for at,old,new in Classes.plan()]
    cuts += [(Joint.off(bank,0xa000),Joint.off(bank,0xa000)+8192)for bank in(47,48)]
    spans=subtract(spans,cuts);split=[]
    for a,b in spans:
        while a<b:
            bank=(a-16)//8192;end=min(b,16+(bank+1)*8192)
            assert raw[a:end]==Joint.source_music(a,end-a),('Free-pool current bytes',a,end)
            split.append((a,end));a=end
    free=list(split);placements=[];failed=[]
    # Water first, then fit the remaining shared scores in role order.
    for row in rows:
        for part in row['compiled_streams']:
            n=part['packed_bytes'];fits=[(b-a,i,a,b)for i,(a,b)in enumerate(free)if b-a>=n]
            if not fits:failed.append(dict(role=row['role'],kind=part['kind'],bytes=n));continue
            _,i,a,b=min(fits);bank=(a-16)//8192;pc=0xa000+((a-16)&8191)
            assert pc+n<=0xc000
            placements.append(dict(role=row['role'],kind=part['kind'],physical_bank_decimal=bank,CPU_half_open=[pc,pc+n],
                file_half_open=[a,a+n],bytes=n,SHA256=part['SHA256'],current_preimage_SHA256=H(raw[a:a+n])))
            free[i]=(a+n,b)
    return dict(conditional_unmounted_data_only=True,no_grant_or_host_code=True,free_before_bytes=sum(b-a for a,b in split),
        free_before=[dict(bank=(a-16)//8192,CPU=[0xa000+((a-16)&8191),0xa000+((a-16)&8191)+b-a],file_half_open=[a,b])for a,b in split],
        score_placements=placements,unplaced=failed,remaining_bytes=sum(b-a for a,b in free),
        additional_descriptor_bytes=24,descriptor_growth_and_Pre_code_not_yet_funded=True,
        water_both_streams_fit=all(any(p['role']=='water'and p['kind']==kind for p in placements)for kind in('intro','loop')),
        all_four_scores_fit=not failed,
        E43_1281B_sample_reuse_requires_status_writer_translation_and_dma_proof=True)


def main():
    started=time.monotonic();q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,installed=False,Git=False,
        tracks=[],no_downloads=True,new_RAM_allocations=0,shared_area_scores_for=['OCTOPUS','TWINBEE','PENTAROU'])
    OUT.parent.mkdir(parents=True,exist_ok=False)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        prior_path=ROOT/'build/parodius-five-area-study-1211/receipt.json';prior=json.loads(prior_path.read_bytes())
        assert prior['passed']and prior['bindings'][Path(Prior.__file__).relative_to(ROOT).as_posix()]==H(Path(Prior.__file__).read_bytes())
        q['prior_success']=dict(receipt_SHA256=H(prior_path.read_bytes()),source_SHA256=H(Path(Prior.__file__).read_bytes()))
        raw=Original.SOURCE.read_bytes();assert H(raw)==Original.EXPECTED
        q['original_ROM_SHA256']=H(raw)
        current=Classes.Joint.ROM.read_bytes();pinned=Prior.Area.inverse(Prior.Legacy.parent());assert H(pinned)==Prior.CURRENT
        q['current_input_SHA256']=H(current);q['routing_study_parent_SHA256']=H(pinned)
        with Original.Strict.strict_context():
            for role,scene,request in TRACKS:
                row=source_theme(raw,role,scene,request);q['tracks'].append(row);save()
                print('PARODIUS_AREA_CLOSED '+json.dumps({k:row[k]for k in('role','period','source_first_repeat_frame','source_play_calls')})+' packed='+str(sum(p['packed_bytes']for p in row['compiled_streams'])),flush=True)
        loops=[r['compiled_streams'][1]['SHA256']for r in q['tracks']]
        installed=Prior.C.Data.new_streams()
        q['four_distinct_loops']=len(set(loops))==4
        q['distinct_from_both_installed_loops']=all(bytes.fromhex(r['compiled_streams'][1]['data'])!=installed[hero,'loop'][0]for r in q['tracks']for hero in('OCTOPUS','PENTAROU'))
        assert q['four_distinct_loops']and q['distinct_from_both_installed_loops']
        q['layout']=layout(current,q['tracks']);q['total_packed_score_bytes']=sum(p['packed_bytes']for r in q['tracks']for p in r['compiled_streams'])
        q['all_four_sample_sets_inside_installed_union']=all(r['all_DMC_inside_installed_union']for r in q['tracks'])
        paths=(Path(__file__),Path(Prior.__file__),Path(Original.__file__),Path(Original.Strict.__file__),Path(Pack.__file__),Path(Classes.__file__),Path(Classes.Parent.__file__),Classes.Joint.REVIEW)
        q['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}
        q.update(passed=True,writer_stopped=True,elapsed_seconds=round(time.monotonic()-started,3),
            scope='Original cartridge complete deterministic audio closure and data placement only. No implemented new cue routing, mapped backend/host/mixer/IRQ/NMI/Menu/pause/release/DMA/native/cadence qualification.')
    except Exception as e:
        q['failure']=dict(type=type(e).__name__,message=str(e),traceback=traceback.format_exc());save();raise
    save();print('PARODIUS_AREA_SCORE_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
