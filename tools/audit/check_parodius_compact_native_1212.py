"""Paired original versus real assembled compact Parodius score engine.

Updates only the existing single aggregate receipt. No ROM or host mount.
"""
from hashlib import sha256
from pathlib import Path
import json
import traceback

import study_parodius_compact_native_1212 as C

ROOT,H,O,OUT=C.ROOT,C.H,C.O,C.OUT
STATE=tuple(range(0x500,0x600))+C.ZP


class Memory(list):
    def __init__(self,raw,component,layout,program):
        super().__init__([0]*65536)
        self.component,self.layout,self.program=component,layout,program
        self.images={};self.allowed={};self.A=0xe7;self.C=layout['core_bank']|128
        self.events=[];self.apu=[0]*24;self.mappings=[];self.engine_end=None;self.writes=set();self.samples=set()
        source=O.RomBus(raw)
        for row in component['data_placements']:
            bank=row['bank'];a,b=row['CPU'];lo,hi=row['source'];assert b-a==hi-lo
            image=self.images.setdefault(bank,bytearray(8192));image[a&8191:(a&8191)+b-a]=bytes(source.peek(x)for x in range(lo,hi))
            self.allowed.setdefault(bank,[]).append((a,b))
        blob=bytes.fromhex(component['core_data']);bank=layout['core_bank'];pc=layout['core_PC']
        image=self.images.setdefault(bank,bytearray(8192));image[pc&8191:(pc&8191)+len(blob)]=blob
        self.core=(pc,pc+len(blob));self.heads={r['pc']for r in program['instructions']}
    def __getitem__(self,at):
        assert isinstance(at,int)
        if 0xa000<=at<0xc000:
            bank=self.A&127
            assert any(a<=at<b for a,b in self.allowed.get(bank,())),('Unretained score/table read',bank,hex(at))
            return self.images[bank][at&8191]
        if 0xc000<=at<0xe000:
            assert self.core[0]<=at<self.core[1],('Unowned native C read',hex(at))
            return self.images[self.C&127][at&8191]
        assert not 0x2000<=at<0x6000,('Unexpected IO read',hex(at))
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        assert isinstance(at,int);value&=255
        if at==0x5115:self.A=value;self.mappings.append(value);return
        assert at in(*C.ZP,3,4)or 0x100<=at<0x200 or 0x7400<=at<0x7528 or 0x7600<=at<0x7618,('Unowned compact write',hex(at),value)
        self.writes.add(at)
        if 0x7600<=at<0x7618:
            reg=at-0x7600;self.events.append((0x4000+reg,value));self.apu[reg]=value
            if reg==0x15 and value&16:self.samples.add(tuple(self.apu[16:20]))
        return list.__setitem__(self,at,value)


class CPU(O.NesMPU):
    def step(self):
        m=self.memory
        assert self.pc in m.heads,('Unassembled compact instruction or guard',hex(self.pc))
        assert m[self.pc]!=0,('Reached unsupported source branch or target',hex(self.pc))
        if self.pc==m.program['symbols']['PcReturn']:m.engine_end=(self.a,self.x,self.y,self.p&0xcf)
        return super().step()


def projected(m):
    return bytes(list.__getitem__(m,0x7400+a-0x500)if a>=0x500 else list.__getitem__(m,0x7500+C.ZP.index(a))for a in STATE)


def source_projection(m):return bytes(list.__getitem__(m,a)for a in STATE)


def invoke(memory,kind,a,number):
    pc=memory.component['APIs'][kind]
    cpu=CPU(memory=memory,pc=pc);flags=(0x65,0x24,0xe9)[number%3]
    cpu.a,cpu.x,cpu.y,cpu.p=a,0x37,0x59,flags
    caller_sp=(0xcf,0xdf,0xff)[number%3];cpu.sp=caller_sp
    list.__setitem__(memory,slice(0x100,0x200),bytes((i*37+number*13+11)&255 for i in range(256)))
    borrowed=(*C.ZP,3,4)
    for i,at in enumerate(borrowed):list.__setitem__(memory,at,(i*29+number*17+7)&255)
    before=bytes(list.__getitem__(memory,at)for at in borrowed)
    list.__setitem__(memory,0x7525,0xe7);list.__setitem__(memory,0x145,0xe7)
    memory.A=0xe7;memory.events=[];memory.mappings=[];memory.engine_end=None
    live=bytes(list.__getitem__(memory,slice(0x101+caller_sp,0x200)))
    cpu.stPushWord(0x7eff);low=cpu.sp
    for _ in range(200000):
        if(cpu.pc,cpu.sp)==(0x7f00,caller_sp):break
        low=min(low,cpu.sp);cpu.step()
    else:raise AssertionError(('Compact public API bound',kind,hex(cpu.pc)))
    assert(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp)==(a,0x37,0x59,flags|0x30,caller_sp),('Public AXYP/SP',kind,number)
    assert before==bytes(list.__getitem__(memory,at)for at in borrowed),'All19 borrowed ZP bytes'
    assert memory.A==0xe7 and memory.C==memory.layout['core_bank']|128 and list.__getitem__(memory,0x145)==0xe7
    assert live==bytes(list.__getitem__(memory,slice(0x101+caller_sp,0x200))),'Live caller stack'
    assert memory.engine_end is not None
    return cpu.processorCycles,low


def qualify_track(raw,component,layout,program,request,witness):
    source=O.RomBus(raw);reference=O.NesMPU(memory=source);port=Memory(raw,component,layout,program)
    costs=[];source_costs=[];writes=0;calls=0;digest=sha256();minimum=255;closure=None
    sequence=[('Reset',0xc542,0),('Request',0xc58d,request)]
    sequence += [('Play',0x80a2,0)]*(witness['first']+witness['period']*2)
    for index,(kind,entry,value)in enumerate(sequence):
        expected,source_cost,_=O.call(reference,entry,value)
        actual_cost,low=invoke(port,kind,value if kind=='Request'else 0xad,index)
        assert port.events==list(expected),('Exact ordered original APU',request,index,kind,port.events,expected)
        assert projected(port)==source_projection(source),('All273 source state bytes',request,index,kind,
            [(hex(at),x,y)for at,x,y in zip(STATE,source_projection(source),projected(port))if x!=y][:12])
        assert port.engine_end==(reference.a,reference.x,reference.y,reference.p&0xcf),('Native engine AXYP',request,index,kind,port.engine_end,(reference.a,reference.x,reference.y,reference.p&0xcf))
        for at,value in expected:digest.update(bytes((at&255,value)))
        writes+=len(expected);calls+=1;minimum=min(minimum,low)
        if kind=='Play':
            frame=index-2+1;costs.append(actual_cost);source_costs.append(source_cost)
            if frame==witness['first']:closure=O.state(source)
            if frame in(witness['first']+witness['period'],witness['first']+2*witness['period']):
                assert closure==O.state(source),('Fresh original complete-state recurrence',request,frame)
    return dict(passed=True,request=request,original_and_compact_calls=calls,play_calls=len(costs),ordered_APU_stores=writes,
        ordered_APU_SHA256=digest.hexdigest(),all273_source_bytes_and_engine_AXYP_exact=True,
        public_AXYP_SP_live_stack_all19_ZP_and_A_restored=True,all_score_reads_inside_allocated_native_pages_or_tables=True,
        original_complete_state_repeat_and_two_periods=True,source_mean_play_cycles=sum(source_costs)/len(source_costs),source_peak_play_cycles=max(source_costs),
        component_mean_play_cycles=sum(costs)/len(costs),component_peak_play_cycles=max(costs),minimum_SP=minimum,
        DMC_configs=sorted(map(list,port.samples)),all_writes_owned=True)


def main():
    q=json.loads(OUT.read_bytes())
    assert q.get('component')and q.get('profile_code')and q.get('profile_functions_SHA256')
    assert q.get('qualification_pending')or not q['passed']
    if q.get('failure'):
        q.setdefault('retained_attempts',[]).append(dict(SHA256=H(OUT.read_bytes()),failure=q.pop('failure')))
    q['passed']=False;q['qualification_pending']=True
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=O.SOURCE.read_bytes();assert H(raw)==q['original_ROM_SHA256']==O.EXPECTED
        component=q['component'];layout=q['layout']
        program=C.Assembly.assemble(component['assembly'],{'PC_CORE':(layout['core_PC'],layout['core_reservation'])})
        blob=program['images']['PC_CORE'];assert blob==bytes.fromhex(component['core_data'])and H(blob)==component['core_SHA256']
        q.setdefault('paired_tracks',{})
        for request in range(0x46,0x9b,4):
            if str(request)in q['paired_tracks']:continue
            row=qualify_track(raw,component,layout,program,request,q['tracks'][str(request)])
            q['paired_tracks'][str(request)]=row;save()
            print('PARODIUS_COMPACT_PAIRED '+hex(request)+' calls='+str(row['original_and_compact_calls'])+' stores='+str(row['ordered_APU_stores']),flush=True)
        configurations={tuple(v)for row in q['paired_tracks'].values()for v in row['DMC_configs']};samples=[]
        source=O.RomBus(raw);installed=C.ROM.read_bytes();assert H(installed)==C.CURRENT
        for rate,dac,start,length in sorted(configurations):
            cpu=0xc000+start*64;n=length*16+1;physical=source.physical(cpu)
            translated=(start+0xc4)&255;target=0xc000+translated*64
            assert 0xf140<=target<target+n<=0xf641
            a=C.Areas.Prior.C.off(43,target);payload=installed[a:a+n]
            assert payload==raw[16+physical:16+physical+n]
            samples.append(dict(source=[rate,dac,start,length],new4012=translated,existing_E43_CPU=[target,target+n],bytes=n,SHA256=H(payload)))
        q['sample_closure']=dict(passed=True,all22_complete_source_descriptors=samples,additional_sample_bytes=0,
            typed_hardware_writer_and_live_DMC_lifetime_still_pending=True)
        q['qualification']=dict(passed=True,tracks=22,total_calls=sum(r['original_and_compact_calls']for r in q['paired_tracks'].values()),
            total_ordered_APU_stores=sum(r['ordered_APU_stores']for r in q['paired_tracks'].values()),
            complete_source_state_plus_two_periods_each=True,all273_source_state_bytes_engine_AXYP_and_ordered_APU_exact=True,
            real_assembled_native_code_and_banked_score_pages=True,
            caller_AXYP_live_stack_all19_ZP_and_hardware_A_restore=True,
            source_request_domain=list(range(0x46,0x9b,4)),all_calls_Reset_Request_then_Play_no_source_pause_or_SFX=True,
            renderer_world_SFX_pause_owner_lifecycle_and_mixer_not_mounted=True,IRQ_NMI_DMA_native_and_performance_not_qualified=True)
        for p in(Path(__file__),Path(C.__file__),Path(O.__file__),Path(C.Assembly.__file__),ROOT/'tools/reference/sonic_sms_compact_cold_worker_1110.py'):
            q.setdefault('bindings',{})[p.relative_to(ROOT).as_posix()]=H(p.read_bytes())
        assert all(H((ROOT/path).read_bytes())==digest for path,digest in q['bindings'].items())
        q.update(passed=True,qualification_pending=False,writer_stopped=True,
            scope='Qualified source-only native score component: all22 original music requests from reset through complete source recurrence and two periods. No allocated host lease, ROM, worldSFX/mixer/lifecycle/IRQ/NMI/native/DMA/cadence delivery claim.')
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('PARODIUS_COMPACT_COMPONENT_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
