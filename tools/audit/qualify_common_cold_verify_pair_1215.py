"""Genuine menu/Start common-worker routes and byte-progress failure checks."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_common_cold_verify_pair_1215 as Change
import qualify_prince_cold_bit_reader_isr_1215 as Prior

Base,T,N,W=Prior.Base,Prior.T,Prior.N,Prior.Base.W
Clone=Prior.Clone
PARENT=Change.Build.PARENT
SPECS=('EXCITEBIKE','PRINCE PERSIA','BUB','DONKEY KONG JR','MINI MARIO','GETSU FUMA','SONIC','JAY MCCRAY','STEVE HERMANN','MEGA GIANT MARIO')


class AtWorker(Exception):
    def __init__(self,cpu):self.cpu=cpu


class Bus(Base.Bus):
    copy_active=False
    def __getitem__(self,at):
        before=self.ppu_addr if at==0x2007 else None
        value=super().__getitem__(at)
        if self.copy_active and isinstance(at,int):
            if at==0x2007:self.copy_ppu.append((before,value))
            if self.copy_pc in self.copy_compare_heads and 0xc000<=at<0xe000:
                index=self.copy_compares;self.copy_compares+=1
                if index==self.copy_fault:self.copy_fault_hits+=1;return value^1
        return value


class CPU(Base.CPU):
    def step(self):
        self.memory.copy_pc=self.pc
        return super().step()


def seed(raw,name):
    class Capture(CPU):
        def step(self):
            if self.pc==0xaf40 and self.memory.rawtags[1]==0xfb:raise AtWorker(self)
            return super().step()
    with T.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',Capture),\
         patch.object(T.Q.P.O.UI.F,'NesMPU',Capture),patch.object(T.B.Profile,'normal_nmi',Base.Profile.normal_nmi),\
         patch.object(T.Q.P.E,'Cold',Base.LongCold):
        try:T.Q.P.start(raw,name)
        except AtWorker as found:c=found.cpu
        else:raise AssertionError(('Actual common worker not reached',name))
    m=c.memory
    assert len(m.ram)==8 and c.p&4 and N.get(m,'NmiDisable')==255
    assert N.get(m,'DisableScreenFlag')and not N.get(m,'Mirror_PPUMASK')&0x18
    ptr=m[6]+256*m[7];data=bytes(m[ptr+i]for i in range(3+2*m[ptr]))
    assert 1<=data[0]<=9 and data[1]<=data[0]and data[2]>0
    return c,dict(name=name,SelectedCharacter=N.get(m,'SelectedCharacter'),descriptor_pointer=ptr,
        descriptor_hex=data.hex(),rows=data[0],code_rows=data[1],zero_pages=data[2],
        entry_AXYP_SP=list(T.regs(c)),rawtags=list(m.rawtags))


def compare_heads(code):
    if code[Change.AT:Change.AT+139]==Change.images()[0]:return {0xafb4}
    _,_,program,_=Change.Build.program();begin=program['symbols']['BbColdVerifyByte']
    return {i['pc']for i in program['instructions']if i['segment']=='BB_COLD_PROPOSAL'and begin<=i['pc']<0xafc9 and i['op']=='CMP'and i['mode']=='iny'and i['operand']==3}


def execute(original,raw,fault=None,callback=None):
    m=Clone.clone(original.memory);m.bundle=dict(m.bundle,raw=raw);m.raw_page(1,m.rawtags[1])
    m.copy_active=True;m.copy_pc=original.pc;m.copy_ppu=[];m.copy_compare_heads=compare_heads(raw)
    m.copy_compares=0;m.copy_fault=fault;m.copy_fault_hits=0
    for name in('writes','ram_writes','ppu_log','blocked'):getattr(m,name).clear()
    c=CPU(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
    ret=(m[0x100+((c.sp+1)&255)]+256*m[0x100+((c.sp+2)&255)]+1)&65535;stop=ret,(c.sp+2)&255
    minimum=c.sp
    for steps in range(1500000):
        if(c.pc,c.sp)==stop:break
        if callback:callback(c)
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Actual common worker bound',T.point(c)))
    m.copy_active=False
    return c,dict(AXYP_SP=list(T.regs(c)),CPU=c.processorCycles,instructions=steps,minimum_SP=minimum,
        PPU_reads=len(m.copy_ppu),PPU_order_SHA256=Change.H(json.dumps(m.copy_ppu,separators=(',',':')).encode()),
        verified_bytes=m.copy_compares,fault_hits=m.copy_fault_hits)


def equal(a,b,left,right,label):
    assert left['AXYP_SP']==right['AXYP_SP']and left['minimum_SP']==right['minimum_SP'],(label,'Raw public registers',left,right)
    assert a.ram==b.ram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches,(label,'8WRAM/maps')
    assert a.ppu_log==b.ppu_log and a.copy_ppu==b.copy_ppu and a.vram==b.vram and a.ppuctrl==b.ppuctrl,(label,'Exact source reread order')
    assert a.ram_writes==b.ram_writes and not a.blocked and not b.blocked,(label,'Ordered private writes')
    sp=left['AXYP_SP'][4]
    for lo,hi in((0,0x100),(0x145,0x17b),(0x101+sp,0x8000)):
        assert T.peek(a,lo,hi)==T.peek(b,lo,hi),(label,'Native/live stack',hex(lo))


def run(output,stage):
    raw=T.ROM.read_bytes();assert Change.H(raw)==PARENT
    image=Change.compose(raw);assert Change.inverse(image,PARENT)==raw and Change.compose(image)==image
    path=output/'receipt.json';outer=json.loads(path.read_bytes());key='Common_cold_verify_pair_'+stage+'_1215'
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),rows=[])
    outer[key]=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    names=SPECS if stage=='routes'else('EXCITEBIKE',)
    with T.context():
        for name in names:
            original,entry=seed(raw,name)
            tests=(None,)if stage=='routes'else(0,1,254,255,256,entry['rows']*512,entry['rows']*1024-2,entry['rows']*1024-1)
            for fault in tests:
                c,left=execute(original,raw,fault);d,right=execute(original,image,fault)
                equal(c.memory,d.memory,left,right,(name,fault))
                assert bool(c.p&1)==bool(d.p&1)==(fault is None)
                expected=entry['rows']*1024 if fault is None else fault+1
                assert left['verified_bytes']==right['verified_bytes']==expected
                assert left['fault_hits']==right['fault_hits']==(fault is not None)
                q['rows'].append(dict(entry=entry,fault_byte=fault,parent=left,candidate=right,
                    CPU_saved=left['CPU']-right['CPU'],public_progress_ordered_fresh_source_native_8WRAM_PPU_maps_exact=True))
                save();print('COMMON_PAIR',stage,name,fault,left['CPU']-right['CPU'],flush=True)
    q.update(passed=True,retained_staged_owner_correction='84:BE4B/BEF8 is Mega Giant Mario, bound by bisect_giant_cold_start_1111.py/probe_mega_giant_first_pickup_1123.py. Earlier inventory comment called it Gimmick; ordinary MrGimmick Start did not observe AF40 and is not claimed as an affected cold route.',scope='Actual current archive/menu/Start entry captured before AF40. Exact original saved caller frame resumes to the actual worker return. No synthetic descriptor or replacement caller. All source2007 reads/order, memory writes, final maps/state and raw AXYP/SP are equal. Routes cover seven registered descriptors plus actual stack-staged Jay/Steve/MegaGiant. Faults stop at the exact failing byte before next source read, including both pair positions and page ends. No arbitrary descriptor contract.')
    save();return q


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--stage',choices=('routes','faults'),required=True);a=p.parse_args();run(a.output,a.stage)
