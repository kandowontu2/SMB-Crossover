"""Measure frozenbc final wait; assemble an unexecuted, in-grant design only."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,importlib,json,time,traceback
import observe_music_c108_cadence_1225 as O

KEY='Music_C108_final_wait_causal_1225'
FROZEN='1c14003507fcf0163f3b3e09d2cedd63c08810f098eebb40632520f7d8ff7c16'


def trace_types(original,prior,obj,CT,target,reference=None,periodic=True):
    BaseBus,BaseCPU=original(prior,obj,CT,target,reference,periodic);z=obj['symbols']
    heads={z[n]:n for n in('MusicExit','BlockingExit','Loaded','PopZ','Vblank','Restore')}
    heads.update({z['Vblank']-3:'discard_status_before_wait',z['Vblank']+5:'after_wait_scroll_setup'})
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            self.tail=False;self.tail_heads=[];self.tail_io=[];self.tail_status=[];self.tail_counts=Counter()
            self.tail_cycles=Counter();self.tail_dots=Counter();self.tail_start=None
            super().__init__(*a,**kw)
        def __getitem__(self,at):
            capture=at==0x2002 and self.tail
            before=self.cadence.vblank_flag if capture else None
            value=super().__getitem__(at)
            if capture:
                row=dict(point=self.cadence_point,dots=self.cadence.dots,before_flag=before,value=value)
                if len(self.tail_status)<4 or value&128:self.tail_status.append(row)
                self.tail_counts['status_reads']+=1
            return value
        def __setitem__(self,at,value):
            if self.tail and at in(0x2000,0x2001,0x139,0x775,0x77a,0x4015,0x5115,0x5116):
                if len(self.tail_io)>=1024:raise RuntimeError('Tail IO bound')
                self.tail_io.append(dict(point=self.cadence_point,dots=self.cadence.dots,address=at,value=value&255,in_NMI=self.cadence.in_nmi))
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        def step(self):
            m=self.memory
            if not isinstance(m,Bus):return super().step()
            point=CT.point(self);tag,pc=point
            if point==(0xec,z['MusicExit']):m.tail=True;m.tail_start=dict(dots=m.cadence.dots,cycles=self.processorCycles)
            if m.tail:
                allowed=tag==(0xec if pc in(z['MusicExit'],z['BlockingExit'])else 4 if pc==z['Loaded']else 0x8e)
                label=heads.get(pc)if allowed else None
                if label and(label not in('Vblank','PopZ')or not any(r['label']==label for r in m.tail_heads)):
                    m.tail_heads.append(dict(label=label,point=point,dots=m.cadence.dots,cycles=self.processorCycles,
                        regs=list(CT.regs(self)),ZP00_07=bytes(O.physical(m,i)for i in range(8)).hex(),
                        hardware_NMI=m.cadence.hardware_on,busy=O.physical(m,0x139),disable=O.physical(m,0x775),
                        maps=list(m.rawtags),shadowA=O.physical(m,0x145),vblank=m.cadence.vblank_flag))
                before_cycles=self.processorCycles;before_dots=m.cadence.dots
            try:result=super().step()
            except O.LoadReturned:
                if m.tail:m.tail_heads.append(dict(label='Load_return',point=point,dots=m.cadence.dots,cycles=self.processorCycles,regs=list(CT.regs(self))))
                raise
            if m.tail:
                key=f'{tag:02X}:{pc:04X}';m.tail_counts[key]+=1
                m.tail_cycles[key]+=self.processorCycles-before_cycles;m.tail_dots[key]+=m.cadence.dots-before_dots
            return result
    return Bus,CPU


FINAL_WAIT='''
.segment "HELPER"
MusicPublishWait:
 lda #$3d
 sta $016c
 lda #$a0
 sta $016d
 lda #$be
 jsr $015a
 lda ReadSite0+1
 cmp #<Pulse
 bne FinalBlockingWait
 lda $dff0
 sbc #99
 lsr a
 bne FinalBlockingWait
 ldx #7
FinalSaveZ:
 lda $00,x
 pha
 dex
 bpl FinalSaveZ
 inc $0775
 bit $2002
 lda #0
 sta $0139
 lda $0779
 sta $2000
FinalNativeWait:
 lda $0139
 bpl FinalNativeWait
 ldx #0
FinalPopZ:
 pla
 sta $00,x
 inx
 cpx #8
 bne FinalPopZ
 jmp MusicExit
FinalBlockingWait:
 bit $2002
FinalBlockingPoll:
 bit $2002
 bpl FinalBlockingPoll
 rts
'''


def design(module,p):
    """No candidate code executes or image is composed here."""
    asm=module.A.Parent.Study.S.Token.Reader.L.W.Routes.S.M.assemble
    obj=asm(p['source']+FINAL_WAIT,p['layout']);before=p['obj']['images'];after=obj['images']
    assert all(after[k]==v for k,v in before.items()if k!='HELPER')
    assert after['HELPER'][:len(before['HELPER'])]==before['HELPER']
    extra=after['HELPER'][len(before['HELPER']):];assert len(extra)==82
    z=obj['symbols'];assert z['MusicPublishWait']==0xaf32+len(before['HELPER'])
    return dict(assembled_only=True,executed=False,new_ROM_image=False,helper_extra_bytes=len(extra),
        helper_parent_bytes=len(before['HELPER']),helper_total_bytes=len(after['HELPER']),helper_capacity=206,
        helper_unused_bytes=206-len(after['HELPER']),helper_hex=extra.hex(),
        source=FINAL_WAIT,symbols={n:z[n]for n in('MusicPublishWait','FinalNativeWait','FinalBlockingWait')},
        A14_wiring_design='Retarget the existing15-byte final publisher FarCall descriptor fromBE:A03D toEC:MusicPublishWait without length change; remove/pad exactly the existing8-byte BIT/BIT/BPL wait. Original publisher runs first via nested genuine FarCall. No caller ZP is borrowed for operands.',
        admission='ReadSite0low must equalPulse. CMP equality provesC1 for SBC99; DFF0-99 shiftedright is zero only for committed tags99/100 (scores10/11). This rejects stalePulse afterSunny/legacy loads and current nonadmittedFetch. No new flag/RAM allocation.',
        ZP_contract='After native publisher, push all8 restored caller ZP bytes on the genuine current stack; restoreall8 before JMPMusicExit. No borrowed ZP pointer. Register/flags outerLoad frame remains pending.',
        normal_service='Temporary INC0775 keeps rendering off; clearPPUSTATUS once before enablingNMI, publish139=0 andMirrorCtrl hardwareon, then poll139 until genuine nativeNMI returns139FF. No controller polling or input/clock repair. SharedMusicExit then disableshardware and retires temporary775/mirror state.',
        blockers=['Code-size design only; A14 descriptor/wait edits are not assembled or executed here.',
            'Scalarbc helper exit publishesAshadow8E while still executingROMA108: do not execute this wrapper onbc without separately fixing the known late-latched map hazard. Fast parent keepsEC coherent throughRTS.',
            'At final wait the committed score is nowvalid; genuineNMI may consume/play completeRAM5/6 unlike muted partial-load NMIs. Bind full audio path, all8ZP restoration, native clock/input progression, allSMC/maps/CHR/PPU and DMC/IRQ bounds anew.',
            'Prove exact wrapper A14 FarCall ingress/nestedFarCall016A=0 argument and SMC restoration, valid cache-tag admission acrosscold/warm/foreign/retry, stack floor, status/control edge ordering and full postwaitMain continuation.',
            'No hardware phase, playback, sourcequalification, production or installation claim.'])


def run(a):
    start=time.monotonic();assert O.H(Path(O.__file__).read_bytes())==FROZEN
    raw,image,p,binding=O.reviewed_inputs(a);path=a.output/'receipt.json';initial=json.loads(path.read_bytes())
    assert KEY not in initial
    frozen={k:O.H(O.J(v))for k,v in initial.items()}
    q=dict(binding,source_only=True,passed=False,source_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=O.H(Path(__file__).read_bytes()),frozen_observer_SHA256=FROZEN)
    def save():
        current=json.loads(path.read_bytes());assert {k:O.H(O.J(v))for k,v in current.items()if k!=KEY}==frozen
        current[KEY]=q;t=path.with_suffix('.tmp');t.write_text(json.dumps(current,separators=(',',':'))+'\n');t.replace(path)
    try:
        C=importlib.import_module(O.CANDIDATE_MODULE);q['bc_code_size_design']=design(C,p)
        Fast=importlib.import_module('study_music_c108_pair_speed_layout_1225');fast=Fast.program()
        q['fast_code_size_design']=design(C,fast);save()
        original=O.observer_types
        def factory(*args,**kwargs):return trace_types(original,*args,**kwargs)
        with patch.object(O,'observer_types',factory):m=O.actual_start(image,p['obj'],'STEVE HERMANN',11,periodic=True)
        q.update(normal_NMIs=len(m.cadence_effects),last_normal_NMI=m.cadence_effects[-1],
            tail_heads=m.tail_heads,tail_IO=m.tail_io,status_reads=m.tail_status,status_read_count=m.tail_counts['status_reads'],
            per_PC={k:dict(instructions=v,CPU_cycles=m.tail_cycles[k],phase_dots=m.tail_dots[k])for k,v in m.tail_counts.items()if k!='status_reads'},
            timing_scope='Same source Phase:89342dots/frame, fixed514DMA upper envelope, instruction-boundary IO, no subcycle/parity/hardware qualification. Absolute source phases are not native frame578.',
            source_trace_passed=True)
    except BaseException as e:
        q.update(failure=repr(e),traceback=traceback.format_exc()[-7000:]);save();raise
    q['seconds']=round(time.monotonic()-start,3);save();print('C108_FINAL_WAIT_TRACE',q['normal_NMIs'],q['status_read_count'],q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--root-reviewed-sha',default='UNREVIEWED')
    a.add_argument('--fallback-receipt',type=Path,default=O.ROOT/'docs/qa/music-c108-nonadmitted-1225.json');a.add_argument('--fallback-key')
    a.add_argument('--reader-closure',type=Path,default=O.ROOT/'docs/qa/music-c108-readers-1225.json');a.add_argument('--reader-closure-key')
    a.add_argument('--reader-closure-sha',default=O.CLOSURE_SHA);run(a.parse_args())
