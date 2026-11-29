"""Reproduce current FF validation source CPU, cold callers and native ISR pairs."""
import argparse,json
from pathlib import Path
import compose_ff_validation_1130 as B


def qualify(parent):
    import sys,json
    from pathlib import Path
    from collections import Counter
    from unittest.mock import patch
    sys.path.insert(0,str(Path('tools/audit').resolve()))
    import check_ff_header_pair_1124 as F
    import check_legacy_ui_weapon_dispatch_1130 as Q
    import check_shared_resolver_tail_1130 as Shared
    import profile_sonic_empty_cpu_1110 as O
    N,W=Q.N,Q.W
    raw=parent
    F.check_allocation(raw)
    trial=bytearray(raw)
    for at,old,new in F.edits():
     assert raw[at:at+len(old)]==old
     trial[at:at+len(new)]=new
    paired=bytes(trial)
    pass_at=F.offset(0xb48e)
    assert raw[pass_at:pass_at+5]==bytes.fromhex('68284c2daa')
    trial[pass_at:pass_at+5]=bytes.fromhex('4c2faaeaea')
    trial=bytes(trial)
    seam=trial
    proven_retargets=[(0xb5f3,0x6c,0x76),(0xb62d,0xba,0xc4)]
    q=bytearray(trial)
    for pc,before,after in proven_retargets:
     assert raw[F.offset(pc)]==before and raw[F.offset(pc-1)]==0x4c
     q[F.offset(pc)]=after
    trial=bytes(q)
    assert B.compose(raw)==trial and B.inverse(trial)==raw
    allocation=B.ownership(raw)
    header=raw[F.offset(0xaf0e):F.offset(0xaf0e)+16]
    plain=F.component_controls(raw,paired)
    bundle=W.Symbols.bundle()
    legal_maps=[0,1,2,3]+list(range(128,256))
    cases=0;deltas=Counter()
    def execute(code,entry,owner=22,p=0x69,arg=0x81,x=0x76,y=0x24,bankc=221,bad=None,stage=(8,0,0,0)):
     m=Q.seed(code,bundle)
     N.put(m,SelectedCharacter=owner,CurrentBank=190,CurrentBankC=bankc,
           GameEngineSubroutine=stage[0],GamePauseStatus=stage[1],TimerControl=stage[2],MmDeathFlag=stage[3])
     m.raw_page(1,190);m.raw_page(2,bankc)
     value=bytearray(header)
     if bad is not None:value[bad]^=1
     m.ram[3][0x1fe0:0x1ff0]=value
     m.writes.clear();m.ram_writes.clear();m.ppu_log.clear()
     c=N.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=arg,x,y,p,224;c.stPushWord(0x5aff)
     for _ in range(1000):
      if(c.pc,c.sp)==(0x5b00,224):return c,Q.state(m),tuple(z for z in m.writes if not 0x100<=z[0]<0x200)
      assert m[c.pc],('unit BRK',hex(c.pc));c.step()
     raise AssertionError(('unit bound',hex(c.pc)))
    rows=[]
    for bankc in legal_maps:
     for p in (0x20,0x69,0xed):
      for entry in (0xaa2d,0xb46e):
       for bad in (None,0,15):rows.append(dict(entry=entry,bankc=bankc,p=p,bad=bad))
    for p in range(256):
     for arg in (0,0x81,255):
      for bad in (None,7):
       rows.append(dict(entry=0xb46e,p=p,arg=arg,bad=bad))
    for owner in range(256):
     if owner!=22:rows.append(dict(entry=0xb46e,owner=owner,p=owner^0x31))
    for stage in ((0,0,0,0),(7,0,0,0),(9,0,0,0),(8,1,0,0),(8,2,0,0),(8,0,1,0),(8,0,255,0),(8,0,0,1),(8,0,0,255)):
     for p in (0x20,0x69,0xed):rows.append(dict(entry=0xb46e,p=p,stage=stage))
    for opts in rows:
     a,sa,wa=execute(raw,**opts);z,sz,wz=execute(trial,**opts)
     assert(a.a,a.x,a.y,a.p,a.sp)==(z.a,z.x,z.y,z.p,z.sp),('unit AXYP',opts,(a.a,a.x,a.y,a.p),(z.a,z.x,z.y,z.p))
     assert sa==sz,('unit state',opts)
     assert wa==wz,('unit ordered nonstack writes',opts)
     cases+=1;deltas[opts['entry'],opts.get('bad')is None,opts.get('owner',22)==22]+=z.processorCycles-a.processorCycles
    def boot(code,select):
     b=dict(bundle,raw=code)
     with patch.object(N,'Bus',W.ControllerBus):m=O.UI.seed(b,21)
     for _ in range(select):O.UI.key(m,32)
     identity=(N.get(m,'SelectedCharacter'),N.get(m,'FfVariant'),O.UI.menu_name(m)[0])
     assert identity[0]==22
     start=O.UI.key(m,16)
     N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=start['A'],x=start['X'],y=start['Y'],p=start['P'])
     N.invoke(m,'PauseRoutine',a=0)
     for cold in range(300):
      if tuple(N.get(m,n)for n in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176):break
      O.main_step(m,0)
     else:raise AssertionError(('cold',select))
     for _ in range(4):O.main_step(m,0)
     return m,identity

    # Execute the outer service all the way to its unchanged private-call/fallback
    # boundary.  Every new trusted jump is after its own full16-byte check.
    svc_pairs=0
    def svc(code,entry,owner,p,arg,x,y,bankc,bad,stage):
     m=Q.seed(code,bundle)
     N.put(m,SelectedCharacter=owner,CurrentBank=190,CurrentBankC=bankc,
           GameEngineSubroutine=stage[0],GamePauseStatus=stage[1],TimerControl=stage[2],MmDeathFlag=stage[3])
     m.raw_page(1,190);m.raw_page(2,bankc)
     value=bytearray(header)
     if bad is not None:value[bad]^=1
     m.ram[3][0x1fe0:0x1ff0]=value
     c=N.NesMPU(memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=arg,x,y,p,224;c.stPushWord(0x5aff)
     for _ in range(2000):
      if c.pc in (0xac0d,0x15a):
       return((c.pc,c.a,c.x,c.y,c.p,c.sp),bytes(m[0x101+c.sp:0x200]),bytes(m[0x15a:0x17b]),Q.state(m))
      assert m[c.pc],('svc BRK',hex(c.pc));c.step()
     raise AssertionError('svc bound')
    for entry in (0xb5eb,0xb625):
     opts=[(22,p,arg,x,y,221,None,(8,0,0,0))for p in range(256)for arg in (0,0x81,255)for x in (0,5)for y in (0,1,6)]
     opts +=[(22,p,0,0,1,bankc,bad,(8,0,0,0))for bankc in legal_maps for bad in (0,7,15)for p in (0x20,0x69,0xed)]
     opts +=[(owner,owner^0x31,0x81,0,1,221,None,(8,0,0,0))for owner in range(256)if owner!=22]
     opts +=[(22,p,0x81,0,1,221,None,stage)for p in range(256)for stage in ((7,0,0,0),(9,0,0,0),(8,1,0,0),(8,0,1,0),(8,0,0,1))]
     for opt in opts:
      assert svc(raw,entry,*opt)==svc(trial,entry,*opt),('svc boundary mismatch',hex(entry),opt)
      svc_pairs+=1
    cuts=[];cutkeys=set();check_maps=Counter();callers=Counter()
    class Trace:
     def __init__(self,m,capture):self.m=m;self.capture=capture
     def run(self,c,stop):
      m=self.m
      for _ in range(500000):
       if(c.pc,c.sp)==stop:return
       tag=m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else-1
       if(tag,c.pc)==(190,0xaa2d):
        check_maps[N.get(m,'CurrentBankC'),m.rawtags[2]]+=1
        ret=m[0x100+((c.sp+1)&255)]|m[0x100+((c.sp+2)&255)]<<8
        callers[ret+1]+=1
       if self.capture and tag==190 and(0xaa2d<=c.pc<0xaa6e or 0xbff5<=c.pc<0xc000 or 0xb46e<=c.pc<0xb497 or 0xb5eb<=c.pc<0xb5f5 or 0xb625<=c.pc<0xb62f or 0xaf76<=c.pc<0xaf86 or 0xafc4<=c.pc<0xafd4):
        key=(tag,c.pc,c.sp,c.p&4)
        if key not in cutkeys:cutkeys.add(key);cuts.append(Shared.clone(c))
       assert m[c.pc],('main BRK',hex(c.pc),m.rawtags);c.step()
      raise AssertionError('main bound')
    openings=[]
    for select in range(4):
     old,ident=boot(raw,select);new,ident2=boot(trial,select);assert ident==ident2
     totals=Counter();counts=Counter()
     phases=[('idle',0,8),('walk',1,8),('jump',129,1),('air',1,8),('attack',64,1),('release',0,8)]
     for phase,pad,count in phases:
      for _ in range(count):
       a,na=O.main_step(old,pad,Trace(old,False));z,nz=O.main_step(new,pad,Trace(new,True))
       assert Q.state(old)==Q.state(new),('cold application',select,phase)
       assert na==nz,('normal NMI',select,phase)
       totals[phase]+=z-a;counts[phase]+=1
     openings.append(dict(selection_cycle=select,identity=ident,mean_Main_delta={n:totals[n]/counts[n]for n in counts}))
    def isr_view(c):
     m=c.memory
     return((c.a,c.x,c.y,c.p&0xef,c.sp,c.pc),bytes(m[0x101+c.sp:0x200]),bytes(m[0x15a:0x17b]),bytes(m[3:11]),tuple(m.rawtags),tuple(bytes(z)for z in m.ram))
    isrs=Counter();reconciled=Counter();minimum=255
    for sample in cuts:
     for kind in ('busy_NMI',)+(('IRQ',)if not sample.p&4 else()):
      c=Shared.clone(sample);ref=Shared.clone(sample,raw);before=isr_view(c);stop=c.pc,c.sp;expected=list(before)
      if bytes(c.memory[c.pc:c.pc+3])==bytes.fromhex('8d1651'):
       assert c.a==c.memory[0x7da1]
       maps=list(before[4]);maps[2]=c.memory[0x7da1];expected[4]=tuple(maps)
      for z in (c,ref):
       z.memory.writes.clear();z.memory.ram_writes.clear();z.memory.ppu_log.clear()
       if kind=='busy_NMI':z.nmi()
       else:z.irq()
       for _ in range(100000):
        if(z.pc,z.sp)==stop:break
        minimum=min(minimum,z.sp)
        assert z.memory[z.pc],('ISR BRK',kind,hex(z.pc),z.memory.rawtags)
        z.step()
       else:raise AssertionError(('ISR bound',kind,hex(z.pc)))
      assert isr_view(c)==isr_view(ref),('paired ISR',kind,hex(sample.pc))
      if isr_view(c)[4]!=before[4]:reconciled[kind,sample.pc]+=1
      else:expected[4]=before[4]
      assert isr_view(c)==tuple(expected),('foreground restore',kind,hex(sample.pc))
      assert c.memory.writes==ref.memory.writes and c.memory.ram_writes==ref.memory.ram_writes and c.memory.ppu_log==ref.memory.ppu_log
      isrs[kind]+=1
    proof=dict(passed=True,source_only=True,outputs=0,parent=F.H(raw),pair_only=F.H(paired),pair_and_stage=F.H(seam),final_with_trusted=F.H(trial),trusted_service_boundary_pairs=svc_pairs,
     checker_component=plain,normal_map_stage_pairs=cases,legal_maps=len(legal_maps),
     openings=openings,actual_checker_entry_maps=[[a,b,n]for(a,b),n in check_maps.items()],
     actual_checker_callers=[[hex(pc),n]for pc,n in callers.items()],
     isr=dict(counts=dict(isrs),cuts=len(cuts),minimum_SP=minimum,existing_5116_reconciliations=[[k,hex(pc),n]for(k,pc),n in reconciled.items()]))
    proof['ownership']=allocation
    proof['source_SHA256']={Path(m.__file__).name:F.H(Path(m.__file__).read_bytes())for m in(B,F)}
    return trial,proof


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--parent',type=Path,default=Path('build/prince-brick-current-1130/candidate.nes'))
    ap.add_argument('--math-parent',type=Path)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args()
    image,proof=qualify(args.parent.read_bytes())
    if args.math_parent:
        import compose_shared_small_math_1130 as Math
        raw=args.parent.read_bytes();math_parent=args.math_parent.read_bytes()
        assert B.H(raw)==B.PARENT and B.H(image)==B.CANDIDATE
        assert Math.transform(raw)==math_parent and B.H(math_parent)==Math.CANDIDATE
        combined=Math.transform(image)
        assert B.compose(math_parent)==combined and B.inverse(combined)==math_parent
        assert Math.inverse(combined,expected_parent=B.CANDIDATE)==image
        assert B.inverse(Math.inverse(combined,expected_parent=None))==raw
        proof['qualified_FF_only']=dict(parent=B.H(raw),candidate=B.H(image))
        proof['math_commutation']=dict(passed=True,math_parent=B.H(math_parent),
            FF_then_math_equals_math_then_FF=True,full_inverse_to_6e=True)
        proof['parent']=B.H(math_parent);image=combined
    proof['candidate_SHA256']=B.H(image)
    proof['outputs']=2 if args.output else 0
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        candidate=args.output/'candidate.nes'
        if candidate.exists():assert candidate.read_bytes()==image,'Frozen FF candidate differs'
        else:candidate.write_bytes(image)
        (args.output/'receipt.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps(proof,separators=(',',':')),flush=True)


if __name__=='__main__':main()
