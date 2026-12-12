"""Trim provably redundant Parodius score prefixes; mapped water fixture.

Uses the complete-state closure witness without scanning additional music.
Only one aggregate receipt is emitted; the ROM image remains in memory.
"""
from hashlib import sha256
from pathlib import Path
import json
import traceback

import study_parodius_area_scores_1212 as First
import check_parodius_music_mapped_replay_1204 as Replay
import compose_shared_parodius_music_v5_1204 as C
from verify_native_relocation import NesMPU

ROOT,H,Original=First.ROOT,First.H,First.Original
OUT=ROOT/'build/parodius-water-score-1212/receipt.json'


def minimize(raw,row):
    streams=[]
    for part in row['compiled_streams']:
        plain=Original.unlz(bytes.fromhex(part['data']),part['raw_bytes'])
        frames,tail=Original.decode(plain);assert tail==0x19
        streams.append(frames)
    intro,loop=streams;first=len(intro);period=len(loop)
    assert first==row['source_first_repeat_frame']and period==row['period']
    source=Original.RomBus(raw);cpu=Original.NesMPU(memory=source);initial=[]
    for entry,a in((0xc542,0),(0xc58d,row['source_request'])):
        writes,_=First.call(cpu,entry,a);initial.extend(writes)
    initial=tuple(initial);frames=intro+loop
    assert frames[0][:len(initial)]==initial
    frames[0]=frames[0][len(initial):]
    reduced=first
    while reduced and frames[reduced-1]==frames[reduced-1+period]:reduced-=1
    # The source state closes at first+period. The identical earlier ordered
    # frame suffix is therefore a proof of the same infinite output extension.
    if reduced:
        newintro=list(frames[:reduced]);newloop=list(frames[reduced:reduced+period])
    else:
        newintro=[frames[0]];newloop=list(frames[1:period]+frames[:1])
    newintro[0]=initial+newintro[0]
    def at(prefix,cycle,i):return prefix[i]if i<len(prefix)else cycle[(i-len(prefix))%len(cycle)]
    checks=first+period*3
    digest=sha256()
    for i in range(checks):
        expected=at(intro,loop,i);actual=at(newintro,newloop,i);assert expected==actual
        for address,value in actual:digest.update(bytes((address&255,value)))
    parts=[]
    for kind,sequence in(('intro',newintro),('loop',newloop)):
        plain=Original.encode(sequence,0x19);packed=First.Pack.repack(plain)
        assert Original.unlz(packed,len(plain))==plain and Original.decode(plain)==(sequence,0x19)
        parts.append(dict(kind=kind,frames=len(sequence),raw_bytes=len(plain),packed_bytes=len(packed),SHA256=H(packed),data=packed.hex()))
    return dict(role=row['role'],source_request=row['source_request'],period=period,source_first_repeat_frame=first,
        exact_output_period_can_begin_at=reduced,emitted_intro_frames=len(newintro),source_state_closure_unchanged=True,
        finite_ordered_comparisons=checks,finite_ordered_APU_SHA256=digest.hexdigest(),compiled_streams=parts,
        packed_before=sum(p['packed_bytes']for p in row['compiled_streams']),packed_after=sum(p['packed_bytes']for p in parts),
        initial_reset_and_first_play_retained_once=True,source_rows_bound_by_prior_receipt=True),dict(intro=newintro,loop=newloop)


class Bus(Replay.Bus):
    def __setitem__(self,k,v):
        if isinstance(k,int):
            assert not 0x7c00<=k<0x8000,('Store outside owned history',hex(k),v)
            assert k<0x8000,('ROM store',hex(k),v)
        return super().__setitem__(k,v)


class CPU(NesMPU):
    symbols=C.program()['symbols']
    def step(self):
        m=self.memory;s=self.symbols
        for pc,ptr,kind in((s['OM23CopyLz']+2,s['XgLzCopy'],'copy'),(s['OM23WriteHistory']+2,s['XgLzPosition'],'history')):
            if self.pc==pc:
                target=m[ptr]|m[ptr+1]<<8
                assert 0x7400<=target<0x7c00,(kind,hex(target))
        return super().step()


def mapped_water(current,row,frames,layout):
    placements=layout['score_placements'];assert layout['water_both_streams_fit']
    image=bytearray(current);s=C.program()['symbols'];core=C.Data.actual_program()[0]
    table=next(r for r in core['fragments']if r['name']=='OM23_THREE_HERO_TABLES')
    assert table['CPU']==0xf826 and len(table['data'])==18
    edits=[]
    for kind,base in(('intro',0),('loop',9)):
        p=next(p for p in placements if p['role']=='water'and p['kind']==kind)
        part=next(p for p in row['compiled_streams']if p['kind']==kind)
        blob=bytes.fromhex(part['data']);a,b=p['file_half_open'];assert b-a==len(blob)
        image[a:b]=blob;pc=p['CPU_half_open'][0];bank=p['physical_bank_decimal']
        # A temporary fixture rebinds existing descriptor0. No production
        # routing or descriptor expansion is implied by this replay.
        for delta,value in((base,bank),(base+3,pc&255),(base+6,pc>>8)):
            at=C.off(43,table['CPU']+delta);edits.append(dict(offset=at,before=image[at],after=value));image[at]=value
    m=Bus(bytes(image));cpu=CPU(memory=m)
    list.__setitem__(m,slice(0x100,0x200),bytes((i*37+11)&255 for i in range(256)))
    costs=[];trace=sha256();mapping=sha256();minimum=255;stores=0
    def call(pc,a,x,y,p,bank):
        nonlocal minimum
        cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p=pc,0xcf,a,x,y,p
        m.A=bank;m.rawtags[1]=bank;list.__setitem__(m,0x145,bank)
        cpu.stPushWord(0x5aff);smc=bytes(m[0x15a:0x17b]);live=bytes(m[0x1d0:0x200])
        m.apu.clear();m.mapping.clear();before=cpu.processorCycles
        for _ in range(40000):
            if(cpu.pc,cpu.sp)==(0x5b00,0xcf):break
            cpu.step();minimum=min(minimum,cpu.sp)
        else:raise AssertionError(('Mapped water callback bound',hex(cpu.pc)))
        assert bytes(m[0x15a:0x17b])==smc and bytes(m[0x1d0:0x200])==live
        assert(m.A,m[0x145],m.E)==(bank,bank,0xab)and not m.rom_writes
        return cpu.processorCycles-before
    call(s['OM23StableStart'],0xad,0,61,0x65,0xe7)
    assert m[s['XgAudioSelection']]==0
    expected=frames['intro']+frames['loop']*2
    for frame,writes in enumerate(expected):
        flags=(0x65,0x24,0xa9)[frame%3]
        costs.append(call(s['OM23StableTick'],0xad,23,61,flags,0xb3))
        physical=[(at,(v+0xc4)&255 if at==0x4012 else v)for at,v in writes]
        assert m.apu==physical,('Mapped original water stores',frame,m.apu,physical)
        assert(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc)==(0xb3,23,61,(flags|0x30)&~0x82|0x80,0xcf,0x5b00)
        for at,v in m.apu:trace.update(bytes((at&255,at>>8,v)))
        for at,v in m.mapping:mapping.update(bytes((at&255,at>>8,v)))
        stores+=len(writes)
    return dict(passed=True,fixture_descriptor_index=0,production_new_descriptor_or_routing=False,
        frames=len(expected),intro_frames=len(frames['intro']),loop_frames=len(frames['loop']),complete_loop_iterations=2,
        ordered_APU_stores=stores,ordered_APU_SHA256=trace.hexdigest(),ordered_mapper_SHA256=mapping.hexdigest(),
        mean_direct_callback_cycles=sum(costs)/len(costs),peak_direct_callback_cycles=max(costs),minimum_direct_callback_SP=minimum,
        actual_current_E43_code_unchanged_except_fixture_descriptor=True,actual_history_and_copy_reads_bounded=True,
        all33_SMC_live_frame_hardware_and_logical_A_restore=True,ROM_and_7C00_through7FFF_stores_trapped=True,
        descriptor_fixture_edits=edits,no_NMI_cadence_DMA_real_mixer_host_or_native_claim=True)


def main():
    prior_path=First.OUT;prior=json.loads(prior_path.read_bytes())
    assert prior['passed']and prior['bindings'][Path(First.__file__).relative_to(ROOT).as_posix()]==H(Path(First.__file__).read_bytes())
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,installed=False,Git=False,
        prior_receipt_SHA256=H(prior_path.read_bytes()),tracks=[],no_new_source_loop_scan=True)
    if OUT.exists():
        previous=json.loads(OUT.read_bytes())
        assert previous.get('passed')and previous.get('water_mapped_replay',{}).get('passed')
        q['prior_success_before_subset_label_correction']=dict(SHA256=H(OUT.read_bytes()),
            correction='Rename the generic layout all-four flag for the one-water subset and state six bytes of one-descriptor growth. Test behavior is unchanged.')
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=Original.SOURCE.read_bytes();assert H(raw)==Original.EXPECTED
        current=First.Classes.Joint.ROM.read_bytes();assert H(current)==prior['current_input_SHA256']
        q['current_input_SHA256']=H(current);q['original_ROM_SHA256']=H(raw)
        frames={}
        for row in prior['tracks']:
            revised,stream=minimize(raw,row);q['tracks'].append(revised);frames[row['role']]=stream;save()
            print('PARODIUS_TRIM '+json.dumps({k:revised[k]for k in('role','source_first_repeat_frame','exact_output_period_can_begin_at','packed_before','packed_after')}),flush=True)
        q['total_packed_score_bytes']=sum(r['packed_after']for r in q['tracks'])
        q['water_layout']=First.layout(current,q['tracks'][:1])
        q['water_layout']['all_requested_scores_fit']=q['water_layout'].pop('all_four_scores_fit')
        q['water_layout']['additional_descriptor_bytes']=6
        q['water_layout']['requested_shared_scores']=1
        q['four_area_layout']=First.layout(current,q['tracks']);save()
        water=prior['tracks'][0];sample_checks=[]
        for row in water['sample_configs']:
            translated=(row['source4012']+0xc4)&255;cpu=0xc000+translated*64
            blob=current[C.off(43,cpu):C.off(43,cpu)+row['bytes']]
            original=raw[16+row['physical']:16+row['physical']+row['bytes']]
            assert blob==original and H(blob)==row['SHA256']and 0xf140<=cpu<cpu+len(blob)<=0xf641
            sample_checks.append(dict(source4012=row['source4012'],translated4012=translated,E_bank=43,CPU_half_open=[cpu,cpu+len(blob)],bytes=len(blob),SHA256=H(blob)))
        q['water_sample_translation']=dict(passed=True,complete_closed_source_configurations=sample_checks,no_new_sample_bytes=0)
        q['water_mapped_replay']=mapped_water(current,q['tracks'][0],frames['water'],q['water_layout']);save()
        q['bindings']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in(Path(__file__),Path(First.__file__),Path(Replay.__file__),Path(C.__file__),Path(C.V4.__file__),Path(Original.__file__),Path(First.Pack.__file__))}
        q.update(passed=True,writer_stopped=True,
            scope='Exact source-output trimming and two actual mapped water loops with existing E43 sample bytes. A new production descriptor, cue protocol, funding, ownership/status, fullNMI/IRQ/Menu/SFX/pause/release/DMA/native integration remains unqualified.')
    except Exception as e:
        q['failure']=dict(type=type(e).__name__,message=str(e),traceback=traceback.format_exc());save();raise
    save();print('PARODIUS_WATER_QUALIFICATION_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
