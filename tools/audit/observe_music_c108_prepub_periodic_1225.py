"""Root-authorized exact6aa periodic source adapter, never native/install."""
from pathlib import Path
from collections import Counter
from types import SimpleNamespace
from unittest.mock import patch
import argparse,inspect,json,time,traceback
import study_music_c108_prepub_wait_layout_1225 as C
import observe_music_c108_cadence_1225 as O
import qualify_music_c108_nonadmitted_1225 as Store
import audit_music_c108_publisher_entry_flags_1225 as Flags

H,J=O.H,O.J
CHILD='6aa38b43e3d6f4b0ab0a14ee8f5a3636d306a1ed37664dda0ddd5f0907514a67'
SOURCE='c5e5d2ebf9aad52074bb3d181d4bdfe02d9556bf9e860e6e21042b889de5c471'
OBSERVER='1c14003507fcf0163f3b3e09d2cedd63c08810f098eebb40632520f7d8ff7c16'
PREFIX='Music_C108_prepub_periodic_1225_'
PROOFS={
 'Music_C108_prepub_wait_layout_1225':'bdbdaa7d4f0a2287630585fba191eee1b679ce016844d95b4089e455532a4bdf',
 'Music_C108_prepub_nonadmitted_public32_1225':'2870c04876d6fc5c651ec4a6ed6aad5e26582828d41c1c90721b1270c4cb5caa',
 'Music_C108_prepub_forced_NMI_heads_1225_start10':'40298bb52bdec8ca14a8335de2cabb26c385a3ad61cec0c12803abe975255ac7',
 'Music_C108_prepub_forced_NMI_heads_1225_start11':'74d61e9c0134a6ee945894c9ec23730cadae8947e77717670b9b58b527ebf29f',
 'Music_C108_original_publisher_entry_flags_1225':'ae589d09d5ead528caa117861f952ab09b8a6e5f77bcc0fa29e1470561b2667c',
 'Music_C108_prepub_original_flag_binding_1225':'5b01644e3b44d50078a1b07571a63908c9e337b9a1ccb32a15b24823660d41bb'}
READER_KEY='Music_C108_prepub_wait_reader_exclusion_1225'
READER='50db21a4d07e88bd41ab4a167c3b9e2ebc5c24b3a32df36ab473e1baa0227e80'
ORIGINAL_TYPES=O.observer_types;ORIGINAL_INTERRUPT=O.check_interrupt


def publisher_inputs(m,CT):
    names=('OperMode','CrossoverMenuState','ReloadCHRBank','VRAM_Buffer_AddrCtrl','SelectedCharacter',
        'InvHudActive','InvHudPhysical','SsChrActive','SsChrPhysical')
    return dict(CHR12=bytes(O.physical(m,0x147+i)for i in range(12)).hex(),
        X5_modes_upper=bytes(O.physical(m,0x73e0+i)for i in range(15)).hex(),
        native={n:CT.N.get(m,n)for n in names})


def types(prior,obj,CT,target,reference=None,periodic=True):
    BaseBus,BaseCPU=ORIGINAL_TYPES(prior,obj,CT,target,reference,periodic)
    if 'MusicPublishWait'not in obj['symbols']:return BaseBus,BaseCPU
    z=obj['symbols'];enable,=[r['pc']for r in obj['instructions']if r['segment']=='HELPER'and r['pc']>=z['MusicPublishWait']and r['op']=='STA'and r.get('operand')==0x2000]
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            self.prepub_context=False;self.prepub_caller_ZP=None;self.prepub_enable_rows=[];self.prepub_NMI_rows=[];self.prepub_NMI_reads=Counter()
            super().__init__(*a,**kw)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if self.cadence.in_nmi and isinstance(at,int)and at>=0x6000:
                if at<0x8000:key='lowRAM'+str(self.low_bank)
                else:
                    tag=self.rawtags[(at-0x8000)//8192];key=('ROM'if tag&128 else'RAM')+str(tag&127)
                self.prepub_NMI_reads[key]+=1
            return value
        def __setitem__(self,at,value):
            if at==0x2000 and self.cadence_point==(0xec,enable):
                assert value==O.physical(self,0x779)and value&128
                assert self.prepub_caller_ZP is not None and self.prepub_context
                assert O.physical(self,0x139)==0 and O.physical(self,0x775)==1
                assert self.rawtags[1]==O.physical(self,0x145)==0xec and self.rawtags[2]==O.physical(self,0x7da1)==4 and self.low_bank==0
                assert not self.cadence_ppu.mask&0x18
                # This is only observer admission metadata, immediately before
                # the real native write creates any rising hardware edge.
                self.cadence.enabled_span=True
                self.prepub_enable_rows.append(dict(point=self.cadence_point,dots=self.cadence.dots,
                    busy=O.physical(self,0x139),disable=O.physical(self,0x775),PPUMASK=self.cadence_ppu.mask,
                    saved_ZP=self.prepub_caller_ZP.hex(),publisher_inputs=publisher_inputs(self,CT)))
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        def step(self):
            m=self.memory
            if isinstance(m,Bus):
                point=CT.point(self)
                if point==(0xec,z['MusicPublishWait']):
                    m.prepub_context=True;m.prepub_caller_ZP=bytes(O.physical(m,i)for i in range(8))
                if point==(0xec,enable):
                    inputs=publisher_inputs(m,CT);Flags.assert_inputs(inputs)
                    # The accepted runtime domain stays the observed profile;
                    # all-history HUD/foreign audio producer closure is separate.
                    assert inputs['X5_modes_upper']=='800000000000000000000000000001',inputs
                    assert inputs['native']==dict(OperMode=0,CrossoverMenuState=2,ReloadCHRBank=0,VRAM_Buffer_AddrCtrl=0,
                        SelectedCharacter=16,InvHudActive=0,InvHudPhysical=0,SsChrActive=0,SsChrPhysical=0),inputs
                    assert self.p&4 and O.physical(m,0x139)==0
                    assert bytes(O.physical(m,0x101+self.sp+i)for i in range(8))==m.prepub_caller_ZP
                    assert m.ram[4][0x1ff0]in(99,100)
            return super().step()
    return Bus,CPU


def interrupt(cpu,z,CT,base_step):
    m=cpu.memory;live=getattr(m,'prepub_context',False)
    before=None
    if live:
        before=dict(upper=m.upper,CHR=list(m.chr_latches),lastset=m.lastset,inputs=publisher_inputs(m,CT))
        Flags.assert_inputs(before['inputs']);m.prepub_NMI_reads=Counter()
    ORIGINAL_INTERRUPT(cpu,z,CT,base_step)
    if live:
        after=dict(upper=m.upper,CHR=list(m.chr_latches),lastset=m.lastset,inputs=publisher_inputs(m,CT))
        row=dict(before=before,after=after,read_domains=dict(m.prepub_NMI_reads),normal_NMI_index=len(m.cadence_effects)-1,
            point=CT.point(cpu),phase_dots=m.cadence.dots)
        m.prepub_NMI_rows.append(row)
        if before!=after:raise O.FirstCounterexample('periodic_NMI_clobbered_live_publisher_inputs_upper_CHR',row)
        expected=[[0x4014,2],[0x4016,1],[0x4016,0],[0x5fff,1],[0x5015,0],[0x5204,0],[0x4015,0]]
        actual=[[r[1],r[2]]for r in m.cadence_effects[-1]['IO']if r[1]in(0x4014,0x4016,0x5fff,0x5015,0x5204,0x4015)]
        if actual!=expected:raise O.FirstCounterexample('complete_score_NMI_audio_IO_outside_observed_profile',dict(actual=actual,expected=expected,row=row))


def reviewed(args):
    assert args.root_reviewed_sha==CHILD
    assert H(Path(O.__file__).read_bytes())==OBSERVER and H(Path(C.__file__).read_bytes())==SOURCE
    initial=json.loads((args.output/'receipt.json').read_bytes())
    for key,digest in PROOFS.items():assert H(O.COMPACT(initial[key]))==digest,key
    closure=json.loads((O.ROOT/'build/music-page-wait-1215/receipt.json').read_bytes())[READER_KEY]
    assert H(O.COMPACT(closure))==READER and closure['passed']and closure['layout_candidate_SHA256']==CHILD
    assert initial['Music_C108_prepub_nonadmitted_public32_1225']['passed']
    for stage in('start10','start11'):assert initial['Music_C108_prepub_forced_NMI_heads_1225_'+stage]['passed']
    assert H(Path(Flags.__file__).read_bytes())==initial[Flags.KEY]['source_SHA256']
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.F.B.A.PIN
    p=C.program();changes,grant,parent,image=C.local_records(raw,p)
    assert H(image)==CHILD and C.F.B.apply(image,changes,True)==parent and grant['maximum_bytes']==206
    facade=SimpleNamespace(A=C.F.B.A)
    return raw,image,p,facade,dict(candidate_SHA256=CHILD,module_SHA256=SOURCE,frozen_observer_SHA256=OBSERVER,
        reviewed_proofs=PROOFS,reader_key=READER_KEY,reader_SHA256=READER,
        actual_prepub_enable='Only realSTA2000 at admitted helper after guardedtag, SaveZ8/1390/7751; metadata never writesgame state. OriginalMusicExit closes span.',
        exact_runtime_profile='ObservedMode15=80,00x13,01 incl73ED0; nativeMode0/menu2/raw16/Reload0/AddrCtrl0/HUD0/SS0. Broader producers remainseparate.')


def run(args):
    start=time.monotonic();raw,image,p,facade,binding=reviewed(args);path=args.output/'receipt.json';key=PREFIX+args.stage
    initial=json.loads(path.read_bytes());assert key not in initial
    target,name=(10,'JAY MCCRAY')if args.stage=='start10'else(11,'STEVE HERMANN')
    Frozen=O.importlib.import_module('qualify_music_shared_fetch_context_1221');models=set()
    for cls in Frozen.Frames.Q.ISR.Prior.CPU.__mro__:
        if cls is object:continue
        try:f=Path(inspect.getfile(cls)).resolve()
        except TypeError:continue
        if f.is_file():models.add(str(f))
    models.add(str(O.ROOT/'tools/audit/arthur_cache_host_controls_v1.py'));before={f:H(Path(f).read_bytes())for f in sorted(models)}
    q=dict(binding,source_only=True,passed=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),stage=args.stage,models_before=before,
        timing_model='UnchangedPhase89342dots/frame, fixed514DMA upperenvelope, instructionboundaryMMIO; no subcycle/parity/DMC/rasterhardware qualification.',
        immutable_checks=list(O.PROTECTED))
    def save():
        with patch.object(Store,'KEY',key):Store.save(path,q)
    try:
        with patch.object(O,'observer_types',types),patch.object(O,'check_interrupt',interrupt):
            control=facade.A.compose(raw,p['parent']);baseline=O.actual_start(control,p['parent']['after'],name,target,periodic=False)
            q.update(blocking_control=baseline.cadence_public_final,blocking_validation=baseline.cadence_public_validation,
                control_source_reads=len(baseline.cadence_source_trace),control_source_SHA256=H(J(baseline.cadence_source_trace)));save()
            print('PREPUB_PERIODIC_CONTROL_READY',args.stage,flush=True)
            m=O.actual_start(image,p['obj'],name,target,reference=baseline.cadence_source_trace)
            q.update(normal_NMIs=m.cadence_effects,phase_events=m.cadence.events,entry=m.cadence_call,final=m.cadence_final,
                candidate_public_final=m.cadence_public_final,candidate_validation=m.cadence_public_validation,
                prepub_enables=m.prepub_enable_rows,prepub_NMIs=m.prepub_NMI_rows,
                compressed_source_reads=len(m.cadence_source_trace),compressed_source_SHA256=H(J(m.cadence_source_trace)))
            assert len(m.cadence_source_trace)==len(baseline.cadence_source_trace)
            differences=[k for k in baseline.cadence_public_final if baseline.cadence_public_final[k]!=m.cadence_public_final[k]]
            if differences:raise O.FirstCounterexample('strict_Load_return_state',dict(fields=differences,
                parent={k:baseline.cadence_public_final[k]for k in differences},child={k:m.cadence_public_final[k]for k in differences}))
            assert len(m.prepub_enable_rows)==1 and m.prepub_NMI_rows
            q.update(passed=True,strict_Load_return_passed=True,normal_NMI_count=len(m.cadence_effects),
                pending='Both periodiccases mustpass before originalpendingMain/padrelease adapter. No generalphase/native/install promotion.')
    except BaseException as e:
        q.update(failure=repr(e),traceback=traceback.format_exc()[-9000:])
        if isinstance(e,O.FirstCounterexample):q['first_counterexample']=dict(kind=e.kind,detail=e.detail)
        raise
    finally:
        q['models_after']={f:H(Path(f).read_bytes())for f in sorted(models)};assert q['models_after']==before
        assert H(Path(O.__file__).read_bytes())==OBSERVER and H(Path(C.__file__).read_bytes())==SOURCE
        q['seconds']=round(time.monotonic()-start,3);save()
    print('PREPUB_PERIODIC_PASS',args.stage,q['normal_NMI_count'],len(q['prepub_NMIs']),q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',required=True,choices=('start10','start11'));a.add_argument('--root-reviewed-sha',required=True);run(a.parse_args())
