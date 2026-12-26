"""Real serial browser and naturally reached gameplay callers; no state edits.

Use the existing initialized native source fixtures, then controller ports
only for browser navigation. Gameplay is initialized by the existing genuine
Start fixture on AEC2; missing cold/game callers are explicitly unavailable.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,time,traceback
import qualify_music_c108_nonadmitted_1225 as F
import qualify_music_shared_fetch_context_1221 as Context

C,V,R,T=F.C,F.V,F.R,F.T
P=C.A.Parent.P;N=P.N
H=F.H
KEY='Music_C108_foreign_callers_1225'
GAME_ENTRY_CAPTURES=[]
GAME_ENTRY_EVENTS=[]


def save(path,q):
    with patch.object(F,'KEY',KEY):F.save(path,q)


class PhysicalView:
    def __init__(self,m):self.m=m;self.ram=m.ram
    def __getitem__(self,at):
        return self.ram[4][at&8191]if 0xc000<=at<0xe000 else self.m[at]


def classes(p,active):
    Bus0,CPU0=F.observers(p,active)
    class Bus(Bus0):
        def __init__(self,*args,**kwargs):
            self.foreign_census=False;self.foreign_captured=False;self.foreign_pending=None;self.foreign_loads=[]
            self.foreign_minimum=255;self.foreign_final=None
            super().__init__(*args,**kwargs)
    class CPU(CPU0):
        def __init__(self,*args,**kw):
            super().__init__(*args,**kw);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def step(self):
            m=self.memory;pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1
            if isinstance(m,Bus):
                obj=active['obj'];z=obj['symbols']
                m.point=(tag,pc)
                if m.foreign_census and not m.foreign_captured and tag==0x8e and pc==z['Game']and N.get(m,'OperMode')==1:
                    m.foreign_captured=True
                    first=(m[0x101+self.sp]|m[0x102+self.sp]<<8)+1
                    GAME_ENTRY_EVENTS.append(dict(first_return=first,SP=self.sp,mode=1,menu=N.get(m,'CrossoverMenuState')))
                    if first==0x16e:
                        stop=((m[0x104+self.sp]|m[0x105+self.sp]<<8)+1,(self.sp+5)&255)
                        GAME_ENTRY_CAPTURES.append((R.Fork.clone(m),(self.a,self.x,self.y,self.p,self.sp),pc,stop))
                if m.observe:
                    m.foreign_minimum=min(m.foreign_minimum,self.sp)
                    if m.foreign_pending and(pc,self.sp)==m.foreign_pending['stop']:
                        row=m.foreign_pending;assert [self.a,self.x,self.y,self.p]==row['entry_AXYP']
                        assert bytes(m[i]for i in range(8)).hex()==row['entry_ZP8']
                        row['public_return_exact']=True;m.foreign_loads.append(row);m.foreign_pending=None
                    if tag==0x8e and pc==z['LoadIfNeeded']:
                        assert m.foreign_pending is None
                        target=self.a;ret=(m[0x101+self.sp]|m[0x102+self.sp]<<8)+1
                        cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex();wanted=m[z['Tags']+target]
                        m.foreign_pending=dict(target=target,warm=m.ram[4][0x1ff0]==wanted,cookie=cookie,
                            mode=N.get(m,'OperMode'),menu=N.get(m,'CrossoverMenuState'),
                            entry_AXYP=[self.a,self.x,self.y,self.p],entry_SP=self.sp,
                            entry_ZP8=bytes(m[i]for i in range(8)).hex(),stop=(ret,(self.sp+2)&255))
                    if tag==4 and 0xda2c<=pc<0xdbfe and m.foreign_pending:
                        assert not(m.ppuctrl&128)and self.p&4
                    if active['kind']=='C108'and tag==4 and pc==p['obj']['symbols']['Pulse']:
                        raise AssertionError('Foreign caller reached admitted Pulse')
            result=super().step()
            if isinstance(m,Bus)and m.observe:
                idle=T.W.address(m.bundle,'IdleLoop')
                if(self.pc,self.sp)==(idle+12,252):m.foreign_final=[self.a,self.x,self.y,self.p,self.sp,self.pc]
            return result
    return Bus,CPU


def reset_observer(m):
    m.observe=False;m.io=[];m.source_reads=[];m.loan_rows=[];m.map_rows=[];m.helper_counts=Counter();m.helper_heads=Counter()
    m.helper_phase=None;m.entry_frame=None;m.gate_frame=None;m.first_token_wait=False
    m.preparation_rows=[];m.exit_rows=[];m.dead_X_rows=[];m.foreign_pending=None;m.foreign_loads=[]
    m.foreign_minimum=255;m.foreign_final=None;m.foreign_census=False


def rebind(m,raw):
    m.bundle=dict(m.bundle,raw=raw)
    for i,tag in enumerate(m.rawtags[:]):
        if tag&128:m.raw_page(i,tag)


def project(m,obj,new,packet,initial_split,regs):
    assert m.foreign_pending is None and regs is not None and m.foreign_minimum>0x7a
    cold=[r for r in m.foreign_loads if not r['warm']and r['target']]
    assert len(cold)<=1
    logical=validation=None
    if cold:logical,validation=V.static_mount(PhysicalView(m),obj,new,initial_split)
    z=obj['symbols'];output=z['OldDecode']+3 if new else z['OldDecode']
    restore={r['pc']for r in obj['instructions']if r['op']=='STA'and r.get('operand')==0x5115 and z['OldDecode']<r['pc']<0xdbfe}-{output}
    io=[]
    for row in m.io:
        at,val=row['address'],row['value'];point=tuple(row['point'])
        if cold and point==(4,output)and at==(0x5115 if new else 0x5113):
            assert val in(5,6);io.append(('output-map',val))
        elif cold and new and point[0]==4 and point[1]in restore and at==0x5115:
            assert val==row['CurrentBank']==0x8e
        else:io.append((at,val))
    sites=V.mount_sites(obj);mount=[];remaining=[]
    for point,addr,val,upper,chrstate in m.source_reads:
        if point[0]==0x8e and point[1]in sites:mount.append((addr,val,upper,chrstate))
        else:remaining.append((addr,val,upper,chrstate))
    if cold:
        count=510 if new else 491
        assert len(mount)==count+1 and bytes(r[1]for r in mount[1:])==packet[:count]
        assert [r[0]for r in mount]==list(range(0x1e00,0x1e00+count+1))
    else:assert not mount
    ram=[]
    for bank,b in enumerate(m.ram):
        data=bytearray(b)
        if bank==4 and cold:
            for lo,hi in((0x1a2c,0x1bfe),(0x1767,0x1780),(0x1943,0x1956)):data[lo:hi]=bytes(hi-lo)
        ram.append(H(data))
    native=T.peek(m,0,0x17b)+T.peek(m,0x101+regs[4],0x8000)
    state=dict(regs=regs,native_live_SHA256=H(native),RAM=ram,logical=logical,maps=list(m.rawtags),banks=list(m.banks),low=m.low_bank,
        PPU=[m.ppuctrl,m.ppu_addr,m.toggle,m.buffer,m.upper,m.lastset],CHR=list(m.chr_latches),VRAM=H(m.vram),IO=io,remaining_reads=remaining)
    summary=dict(loads=m.foreign_loads,minimum_SP=m.foreign_minimum,static_mount=validation,loan_rows=m.loan_rows,
        helper_counts=dict(m.helper_counts),public_continuation_complete=True,mount_reads=len(mount),remaining_reads=len(remaining),
        normalized_IO_SHA256=H(V.J(io)),remaining_read_SHA256=H(V.J(remaining)),
        state={k:v for k,v in state.items()if k not in('IO','remaining_reads')})
    return state,summary


def compare(seed,active,variants,p,target,label,pad=None,call=None):
    rows=[];baseline=None;kept=None
    for kind,raw,obj,new,packet in variants:
        active.update(kind=kind,obj=obj,target=target);m=R.Fork.clone(seed);reset_observer(m);rebind(m,raw)
        initial_split=bytes(m.ram[4][0x1943:0x1956]);m.observe=True
        if call is None:
            cycles,ncycles=T.B.main_step(m,pad,Context.Frames.Q.ISR.Prior.Long.LongCold());regs=m.foreign_final
        else:
            entry,state,stop=call;c=active['CPU'](memory=m,pc=entry);c.a,c.x,c.y,c.p,c.sp=state
            for _ in range(8000000):
                if(c.pc,c.sp)==stop:break
                c.step()
            else:raise AssertionError('Foreign public continuation bound')
            cycles,ncycles=c.processorCycles,0;regs=[c.a,c.x,c.y,c.p,c.sp,c.pc]
        m.observe=False;state,row=project(m,obj,new,packet,initial_split,regs)
        assert any(r['target']==target for r in m.foreign_loads),(label,kind,'No requested public loader call',m.foreign_loads)
        assert all(r['mode']!=0 or r['menu']!=2 for r in m.foreign_loads)
        if kind=='C108':
            cold=sum(not r['warm']and r['target']>=6 for r in m.foreign_loads)
            assert m.helper_counts['gate_refuse']==cold and len(m.loan_rows)==4*cold
        if baseline is None:baseline=state;kept=m
        else:
            diff=[k for k in state if state[k]!=baseline[k]]
            assert not diff,(label,kind,diff,{k:[baseline[k],state[k]]for k in diff if k not in('IO','remaining_reads')})
        row.update(kind=kind,cycles=cycles,normal_NMI_cycles=ncycles);rows.append(row)
    return kept,dict(label=label,target=target,passed=True,versions=rows)


def run(output,stage):
    begun=time.monotonic();path=output/'receipt.json';prior=json.loads(path.read_bytes()).get(KEY,{})
    q=dict(prior)if prior else dict(source_only=True,native_qualified=False,installed=False,Mesen=False,ROM_files=0,stages={},failures=[])
    assert H(Path(C.__file__).read_bytes())==F.CANDIDATE_SOURCE
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.A.PIN
    p=C.program();records,_=C.local_records(raw,p);image=C.apply(raw,records);assert H(image)==F.CANDIDATE
    control=p['parent'];aw=C.A.compose(raw,control)
    variants=[('AEC2',raw,control['before'],False,control['record'][1]),('A-window',aw,control['after'],True,control['record'][2]),('C108',image,p['obj'],True,records[-1][2])]
    active=dict(kind='AEC2',obj=control['before']);Bus,CPU=classes(p,active);active['CPU']=CPU
    q.update(candidate_SHA256=H(image),frozen_candidate_source_SHA256=F.CANDIDATE_SOURCE,source_SHA256=H(Path(__file__).read_bytes()),
        source_context_SHA256=H(Path(Context.__file__).read_bytes()),prior32_frozen_SHA256=H(V.J(json.loads(path.read_bytes())[F.KEY])))
    results=[];unavailable=[]
    try:
        with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(R,'CPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.Q.P.E,'Cold',Context.Frames.Q.ISR.Prior.Long.LongCold):
            if stage=='browser':
                m=R.full_menu(raw,0)
                def main(pad):return T.B.main_step(m,pad,Context.Frames.Q.ISR.Prior.Long.LongCold())
                debug_presses=[0]
                def press(pad):
                    main(pad)
                    if debug_presses[0]<12:
                        print('FOREIGN_SERIAL',pad,{k:N.get(m,k)for k in('SavedJoypad1Bits','CrossoverMenuPressed','CrossoverMenuButtons','CrossoverMenuState','OperMode_Task')},getattr(m,'serial_index',None),flush=True)
                    debug_presses[0]+=1;main(0)
                main(0)  # Finish the initialized fixture's first busy Main before serial input.
                for _ in range(128):
                    if N.get(m,'OperMode_Task')==3:break
                    main(0)
                else:raise AssertionError('Initialized title Main task did not become ready')
                press(64)
                for _ in range(128):
                    if(N.get(m,'OperMode'),N.get(m,'OperMode_Task'),N.get(m,'CrossoverMenuState'),N.get(m,'DisableScreenFlag'))==(0,3,0,0):break
                    main(0)
                else:raise AssertionError(('Serial Back did not reach initialized title',P.A.state(m)if hasattr(P,'A')else [N.get(m,k)for k in('OperMode','OperMode_Task','CrossoverMenuState','DisableScreenFlag')]))
                for key in(4,16,4,4,4,128):press(key)
                for _ in range(16):
                    if N.get(m,'CrossoverMenuState')==8 and N.get(m,'DisableScreenFlag')==0:break
                    main(0)
                else:raise AssertionError('Serial native BGM route unavailable')
                for target,hero in((11,71),(10,70)):
                    for _ in range(128):
                        if N.get(m,'SoundTestHero')==hero:break
                        press(8)
                    else:raise AssertionError(('Serial BGM row unavailable',hero))
                    m,row=compare(m,active,variants,p,target,f'BGM row{hero} cold',128);results.append(row)
                    main(0)
                    m,row=compare(m,active,variants,p,target,f'BGM row{hero} warm',128);results.append(row)
                    main(0);press(16)
                    active.update(kind='AEC2',obj=control['before'])
            else:
                for target,name in((10,'JAY MCCRAY'),(11,'STEVE HERMANN')):
                    active.update(kind='AEC2',obj=control['before'],target=target);GAME_ENTRY_CAPTURES.clear();GAME_ENTRY_EVENTS.clear()
                    # Read-only observer records a real Mode1 public entry if
                    # one exists during the existing initialized Start fixture.
                    original_init=Bus.__init__
                    def init(self,*args,**kw):original_init(self,*args,**kw);self.foreign_census=True
                    with patch.object(Bus,'__init__',init):m=T.Q.P.start(raw,name)
                    m.foreign_census=True
                    for _ in range(8):T.B.main_step(m,0,Context.Frames.Q.ISR.Prior.Long.LongCold())
                    if not GAME_ENTRY_CAPTURES:
                        unavailable.append(dict(name=name,target=target,observed_entries=GAME_ENTRY_EVENTS[:],reason='No supported Mode1 Game FarCall entry naturally captured during initialized Start plus8 gameplay Mains. No cache/header/state edit made.'))
                    else:
                        seed,state,entry,stop=GAME_ENTRY_CAPTURES[0]
                        _,row=compare(seed,active,variants,p,target,f'{name} real Mode1 Game',call=(entry,state,stop));results.append(row)
                        if all(r['warm']for r in row['versions'][0]['loads']):unavailable.append(dict(name=name,target=target,reason='Actual Mode1 call was warm; no genuine cold gameplay call manufactured.'))
            q['stages'][stage]=dict(passed=True,rows=results,unavailable=unavailable,seconds=round(time.monotonic()-begun,3),observed_source_SHA256=q['source_SHA256'])
            q['passed']=set(q['stages'])=={'browser','gameplay'}and all(s['passed']for s in q['stages'].values())
            q['scope']='After existing initialized native source fixtures, actual serial BGM Mains and naturally reached Mode1 public Game calls. Cold/warm labels come from actual cache state; no forced cache invalidation or extra logical writes to create the tested caller. No admitted Pulse/NMI, native cadence or installation claim.'
            save(path,q)
    except BaseException as error:
        q['failures'].append(dict(stage=stage,error=repr(error),traceback=traceback.format_exc()[-7000:],source_SHA256=q['source_SHA256']))
        q['stages'][stage]=dict(passed=False,rows=results,unavailable=unavailable);q['passed']=False;save(path,q);raise
    assert H(V.J(json.loads(path.read_bytes())[F.KEY]))==q['prior32_frozen_SHA256']
    print('C108_FOREIGN_CONTEXT',stage,len(results),unavailable,round(time.monotonic()-begun,3),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',choices=('browser','gameplay'),required=True)
    a=ap.parse_args();run(a.output,a.stage)
