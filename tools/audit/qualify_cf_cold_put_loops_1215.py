"""Current v7 CF prefix prototype: complete codec/transaction stages.

Fixtures remain in memory. No compressor, file-tree recovery, emulator or ROM
writer. All source data/art, full commit/retire and native caller code stay
literal; only the fixed512-byte owned mounted prefix can differ.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import study_cf_cold_put_loops_1215 as Change

Base,Stream,Mount,T,N,W=Change.Base,Change.Stream,Change.Mount,Change.T,Change.N,Change.W
H=Change.H


def image_info(raw,new=False):
    if new:
        code,labels,meta=Change.program(raw);length=meta['code_bytes']
    else:
        _,labels,_=Base.bind(raw);code=raw;length=351
    archive=code[Base.AT:Base.AT+15360]
    return dict(prefix=archive[:512],archive=archive,labels=labels,kernel_bytes=length)


def kernel_case(info,fault,status):
    m=Stream.KernelMemory(info,fault,status)
    # Retain compact actual device traces rather than per-instruction dumps.
    class Sink:
        def append(self,value):pass
    m.writes=Sink();zp=bytes((i*29+17)&255 for i in range(10));m.data[0x80:0x8a]=zp
    c=Stream.Z.Base.NesMPU(memory=m,pc=Stream.ORIGIN);c.a,c.x,c.y,c.p,c.sp=83,71,109,0x31,224;c.stPushWord(0x5aff)
    prefix_memory=[0]*65536;prefix_memory[0xa000:0xa200]=info['prefix']
    from py65.disassembler import Disassembler
    dis=Disassembler(Stream.Z.Base.NesMPU(memory=prefix_memory));pc=info['labels']['PutByte'];compare=set()
    while pc<0xa000+info['kernel_bytes']:
        n,text=dis.instruction_at(pc)
        if text=='CMP ($85,X)':compare.add(pc)
        pc+=n
    compared=[];minimum=c.sp
    for steps in range(16000000):
        if(c.pc,c.sp)==(0x5b00,224):break
        if c.pc in compare:compared.append((m.cbank,(m.data[0x83]|m.data[0x84]<<8)&8191))
        minimum=min(minimum,c.sp);c.step()
    else:raise AssertionError(('Actual CF codec bound',fault,status,c.pc))
    assert bytes(m.data[0x80:0x8a])==zp and m.cbank==m[0x7da1]==0xce and not c.sp!=224
    assert bytes(m.ram[2][:480])==info['prefix'][:480],'Executing code immutable'
    physical=[bytes(v)for v in m.ram];physical[2]=info['prefix'][:480]+physical[2][480:]
    row=dict(fault=fault,PPU_status=status,accepted=bool(c.p&1),AXYP_SP=T.regs(c),cycles=c.processorCycles,
        minimum_SP=minimum,PPUDATA_reads=m.ppu_reads,stores=len(m.output_writes),compares=len(compared),maps=m.maps)
    state=(bytes(m.data),tuple(physical),m.high,m.low,m.address,m.latch,m.buffer,m.cbank,tuple(m.output_writes),tuple(compared),tuple(m.maps))
    return row,state


def kernels(raw,save):
    infos=[image_info(raw,new)for new in(False,True)];rows=[]
    cases=[(None,status)for status in(0,0x40,0x80,0xc0)]
    cases.extend((fault,0x40)for fault in((1,0),(1,1023),(1,8191),(2,1280),(2,4096),(2,8160),(2,8191),(3,0),(3,8191)))
    for fault,status in cases:
        pairs=[kernel_case(info,fault,status)for info in infos]
        a,b=(p[0]for p in pairs)
        assert all(a[k]==b[k]for k in('accepted','AXYP_SP','PPUDATA_reads','stores','compares','maps')),(fault,status,'Public failure/stream parity',a,b)
        # Only the known mounted code bytes differ; kernel-private Mode/Page/
        # Result and all restored native ZP/physical payload remain identical.
        normalized=[]
        for index,(row,state)in enumerate(pairs):
            data,physical,*tail=state;physical=list(physical)
            physical[2]=infos[0]['prefix'][:480]+physical[2][480:]
            data=bytearray(data);data[0x100:0x101+224]=bytes(225)
            normalized.append((bytes(data),tuple(physical),*tail))
        assert normalized[0]==normalized[1],('Complete kernel state/payload/source/readback order',fault,status)
        assert bool(a['accepted'])==(fault is None)
        if fault is None:assert a['stores']==a['compares']==23296
        rows.append(dict(parent=a,candidate=b,saved_cycles=a['cycles']-b['cycles'],all_retained_state_and_source_write_compare_order_exact=True));save(rows)
        print('CF_PUT_KERNEL',fault,status,rows[-1]['saved_cycles'],flush=True)
    return dict(passed=True,cases=rows,unmasked_PPU_status_domain=[0,64,128,192],persistent_readback_faults=9,
        public_AXYP_SP_and_failure_unwind_exact=True,every_store_and_compare_retained=True,all8WRAM_and_borrowed_ZP_restored=True)


def compare_models(a,b,ca,cb,label):
    assert T.regs(ca)==T.regs(cb),(label,'Raw public ABI')
    native=[i for lo,hi in((0,0x17b),(0x101+ca.sp,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native,(label,'Full persistent native/SMC/live stack',native[:32])
    assert a.ram==b.ram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.low_bank==b.low_bank
    assert a.vram==b.vram and a.ppuctrl==b.ppuctrl and a.toggle==b.toggle and a.buffer==b.buffer and a.ppu_addr==b.ppu_addr
    assert a.ppu_log==b.ppu_log and a.ppu_reads==b.ppu_reads and a.joint_io_writes==b.joint_io_writes
    assert not a.blocked and not b.blocked


def fields(m,form):
    Mount.M.fields(m);N.put(m,SelectedCharacter=31,FmGroups=form<<3,CurrentPlayer=0,
        PlayerStatus=0,PlayerSize=1,PlayerFacingDir=1,GamePauseStatus=0)


def forms(raw,image,save):
    rows=[]
    with T.context(),patch.object(N,'Bus',Base.Profile.Bus64),patch.object(W,'ControllerBus',Base.Profile.Bus64),\
         patch.object(N,'NesMPU',Base.Current.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Base.Current.CurrentAuditCPU):
        for form in range(4):
            models=[];cpus=[];costs=[]
            for source in(raw,image):
                m=N.fresh(dict(W.Symbols.bundle(),raw=source));fields(m,form);Mount.M.clear(m)
                c=Mount.M.invoke(m,0xbf38,115);assert c.p&1
                assert bytes(m.ram[2][:1280])==b'\xff'*1280
                expected=bytearray(source[Base.Tail.COOKIE_SITES[0]:Base.Tail.COOKIE_SITES[0]+16]);expected[2]=form
                assert bytes(m.ram[2][0x1fe0:0x1ff0])==expected
                models.append(m);cpus.append(c);costs.append(c.processorCycles)
            compare_models(*models,*cpus,('Full cold',form))
            scenes=[];scene_cpus=[]
            for m in models:
                Mount.M.clear(m);before=m.ppu_reads;c=Mount.M.invoke(m,0xbfcb,115)
                assert not c.p&1 and m.ppu_reads==before and m.ram[2][0x2e1]==1 and m.ram[2][0x2e0]==form
                scenes.append(c.processorCycles);scene_cpus.append(c)
            compare_models(*models,*scene_cpus,('Public15 scene constructor',form))
            retired=[];reloads=[];reload_cpus=[]
            for m in models:
                Mount.M.clear(m);at=W.location(m.bundle,'CfRetire');target=W.address(m.bundle,'CfRetire');bank=(at-16)//8192
                c=Mount.M.invoke(m,target,bank);assert m.ram[2][0x1fe0]==0
                retired.append(dict(bank=bank,PC=target,AXYP_SP=T.regs(c),cycles=c.processorCycles))
                fields(m,form);Mount.M.clear(m);c=Mount.M.invoke(m,0xbf38,115);assert c.p&1;reloads.append(c.processorCycles);reload_cpus.append(c)
            compare_models(*models,*reload_cpus,('Actual retirement and full reload',form))
            row=dict(form=form,cold_CPU=costs,cold_saved=costs[0]-costs[1],scene_constructor_CPU=scenes,
                actual_retirement=retired,reload_CPU=reloads,reload_saved=reloads[0]-reloads[1],
                all_native_8WRAM_SMC_live_stack_PPU_hardware_maps_exact=True)
            assert row['cold_saved']==row['reload_saved']==1046925
            rows.append(row);save(rows);print('CF_PUT_FORM',form,row['cold_saved'],flush=True)
    return dict(passed=True,rows=rows,actual_public15_constructors=4,actual_retire_full_reloads=4)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',choices=('kernel','forms'),required=True);a=ap.parse_args()
    raw=T.ROM.read_bytes();image,_,meta=Change.program(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    key='CF_cold_put_loops_qualification_1215';q=outer.get(key,{})
    if q.get('prototype_SHA256')!=H(image):q={}
    q.update(parent_SHA256=H(raw),prototype_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        prototype_source_SHA256=H(Path(Change.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
    outer[key]=q
    def checkpoint(rows):
        q[a.stage]=dict(passed=False,rows=rows);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    q[a.stage]=kernels(raw,checkpoint)if a.stage=='kernel'else forms(raw,image,checkpoint)
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('CF_PUT_STAGE_PASSED',a.stage,flush=True)


if __name__=='__main__':main()
