"""Current-child-preserving full source callers for the compact C116 guard.

Only the owned328B guard changes. No FIFO bridge, worker, emulator or ROM file
is emitted. Reuse the established actual Main/IRQ/NMI/imported-E fixtures.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import study_jay_nmi_funding_1215 as F
import qualify_menu_nmi_header_lifecycle_1215 as Life

Transport=F.T
Q,C,R,T,N=Transport.Q,Transport.C,Transport.R,Transport.T,Transport.N
H=lambda b:sha256(b).hexdigest()
PARENT='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'


def generic(raw,image):
    # Both images already contain the frozen header optimization. The older
    # Q.generic oracle intentionally expects that optimization to be absent
    # in its reference, so use its leaf runner with an equality obligation.
    rows=0;literal=0
    for control in range(256):
        for reload,mirror,pointer in((0,0x90,0x4af),(1,0x95,0x4fa),(2,0xb4,0x4af),(0x82,0x91,0x4fa)):
            a,b=(Q.leaf(data,control,reload,mirror,pointer)for data in(raw,image))
            assert a==b,('Unchanged generic UpdateScreen transport',control,reload,mirror,pointer)
            rows+=1
    for control in range(1,64):
        for mirror in(0x80,0x82,0x90,0x92,0xb0,0xb2):
            a,b=(Q.leaf(data,control,0x81,mirror,0x4af)for data in(raw,image))
            assert a==b,('Unchanged literal UpdateScreen transport',control,mirror)
            literal+=1
    return dict(passed=True,generic_cases=rows,literal_cases=literal,added_cycles=0,
        exact='Complete publicAXYP/SP, pointer/mirror, orderedPPUcontrol/address/data/scroll writes, instruction heads and cycles. Both sides use the already-installed frozen19B header.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--persist-docs',action='store_true');ap.add_argument('--constructors-only',action='store_true');args=ap.parse_args()
    raw=R.Probe.I.ROM.read_bytes();assert H(raw)==PARENT,'Exact current source caller preimage'
    image,program=F.compact(raw,True);at=C.off(116,C.PRE);p=C.program()
    assert raw[:at]==image[:at]and raw[at+328:]==image[at+328:]
    assert raw[C.off(116,p['helper']):C.off(116,p['helper'])+19]==image[C.off(116,p['helper']):C.off(116,p['helper'])+19]
    path=args.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{}
    prior=outer.get('jay_NMI_compact_actual_callers_1215')if args.constructors_only else None
    if prior:
        assert prior['passed']and prior['parent_SHA256']==H(raw)and prior['candidate_SHA256']==H(image)
        q=prior;q['earlier_stage_suite_source_SHA256']=q['source_SHA256'];q['source_SHA256']=H(Path(__file__).read_bytes())
        q['passed']=False;q['source_qualified']=False
    else:q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,source_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        funding_source_SHA256=H(Path(F.__file__).read_bytes()),
        exact_owned328_preimage_SHA256=H(raw[at:at+328]),modified_file_half_open=[at,at+328],
        child_preservation='All bytes outside owned328B and fixed19B header are literal; no historical UI composer is replayed.',
        no_bridge_or_worker=True,rows={})
    outer['jay_NMI_compact_actual_callers_1215']=q
    def save():
        args.output.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    if not prior:
        q['closure']=F.closure(program,True)
        q['HUD_controls']=Transport.hud(raw,image);save()
        print('JAY_COMPACT_HUD',q['HUD_controls']['cases'],flush=True)
        q['generic_transport']=generic(raw,image);save()
        print('JAY_COMPACT_GENERIC',q['generic_transport']['generic_cases'],q['generic_transport']['literal_cases'],flush=True)

    original_bus,original_cpu=R.Bus,R.CPU
    compare=Q.Compare.compare;strict_rows=q.get('strict_full_NMI_comparisons',0)if prior else 0
    heads={k:set(q.get('owned_normal_NMI_heads',{}).get(k,()))if prior else set()for k in('reference','compact')}
    flags={k:set(q.get('owned_normal_NMI_I_values',{}).get(k,()))if prior else set()for k in('reference','compact')}
    class Bus(original_bus):
        def __init__(self,*a,**kw):
            self.compact_io=[];self.compact_terminal=None
            super().__init__(*a,**kw)
        def __getitem__(self,address):
            result=super().__getitem__(address)
            if self.nmi_budget and isinstance(address,int)and address in(0x2002,0x2007):self.compact_io.append(('r',address,result))
            return result
        def __setitem__(self,address,value):
            if self.nmi_budget and isinstance(address,int)and(address in(0x2000,0x2001,0x2005,0x2006,0x2007,0x4014)or 0x4000<=address<=0x4017 or 0x5000<=address<=0x5015 or 0x5113<=address<=0x5130):
                self.compact_io.append(('w',address,value))
            super().__setitem__(address,value)
    class CPU(original_cpu):
        def step(self):
            m=self.memory;tag,pc=T.point(self)
            if m.nmi_budget and tag==0xf4 and C.PRE<=pc<C.PRE_END:
                key='compact'if m.bundle['raw']is image else'reference'
                heads[key].add(pc);flags[key].add(bool(self.p&4))
            result=super().step()
            if m.nmi_budget and(self.pc,self.sp)==(0x5b00,224):m.compact_terminal=T.regs(self)
            return result
    def exact(a,b):
        nonlocal strict_rows
        compare(a,b)
        assert a.compact_io==b.compact_io,'Ordered complete PPU/DMA/APU/MMC5 transport'
        assert a.compact_terminal==b.compact_terminal,'Whole normal-NMI terminal AXYP/SP/PC'
        assert(a.ppu_addr,a.toggle,a.buffer)==(b.ppu_addr,b.toggle,b.buffer),'PPU address/latch/read buffer'
        assert T.peek(a,0,0x100)==T.peek(b,0,0x100),'All ZP including live NmiR0/R1'
        assert T.peek(a,0x4ae,0x504)==T.peek(b,0x4ae,0x504),'Whole consumed queue'
        assert T.peek(a,0x1e1,0x200)==T.peek(b,0x1e1,0x200),'Live outer frame'
        strict_rows+=1
    with patch.object(R,'Bus',Bus),patch.object(R,'CPU',CPU),patch.object(Q.Compare,'compare',exact):
        if not prior:
            q['actual_Main_IRQ_and_imported_E']=Transport.busy_and_imported(raw,image);save()
            print('JAY_COMPACT_IMPORTED',q['actual_Main_IRQ_and_imported_E']['ISR_counts'],flush=True)
            def save_foreign(rows):q['actual_Main_generic_and_capture']=rows;save()
            q['actual_Main_generic_and_capture']=Life.foreign(raw,image,save_foreign)
        else:
            q['genuine_Parodius_constructor_NMIs']={}
            normal=R.Probe.I.Hot.normal_nmi
            for name in('OCTOPUS','TWINBEE','PENTAROU'):
                rows=[]
                def constructor_nmi(machine):
                    a,b=R.Fork.clone(machine),R.Fork.clone(machine);Q.swap(a,raw);Q.swap(b,image)
                    prior_fields=[machine[x]for x in(0x73ed,0x7d9e,0x774,0x4ae)]
                    cycles=[]
                    for m in(a,b):
                        m.compact_io=[];m.compact_terminal=None;m.nmi_budget=True
                        cycles.append(normal(m));m.nmi_budget=False
                    exact(a,b)
                    rows.append(dict(prior_upper_active_ctrl_queue=prior_fields,cycles=cycles))
                    return normal(machine)
                with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',constructor_nmi):
                    T.Q.P.start(raw,name)
                q['genuine_Parodius_constructor_NMIs'][name]=rows;save()
                print('JAY_COMPACT_CONSTRUCTOR',name,len(rows),sum(bool(r['prior_upper_active_ctrl_queue'][0]&128)for r in rows),flush=True)
    q['strict_full_NMI_comparisons']=strict_rows
    q['owned_normal_NMI_heads']={k:sorted(v)for k,v in heads.items()}
    q['owned_normal_NMI_I_values']={k:sorted(v)for k,v in flags.items()}
    assert heads['compact']and flags['compact']=={True}
    q['passed']=True;q['source_qualified']=True
    q['scope']='Compact pre-guard alone on exactA146: actual initialized menu Main callers, actual IRQ/busyNMI cuts, complete normalNMI underE109/E110/E127, genuine stageMain generic paths and explicit initialized Parodius capture trigger. Exact full PPU/DMA/APU/MMC5 I/O, terminal AXYP/live frame/SMC/ZP/queues/native/8WRAM/CHR/maps and PPU address/latch/readbuffer. No FIFO bridge/worker, physical PPU timing or native qualification.'
    save()
    if args.persist_docs:(C.ROOT/'docs/qa/jay-nmi-compact-callers-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JAY_COMPACT_CALLERS_PASS',H(image),strict_rows,flush=True)


if __name__=='__main__':main()
