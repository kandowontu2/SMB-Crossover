"""Passive actual joined FIFO Start constructor costs. No ROM/native output."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import audit_jay_start_admission_1215 as A
import study_jay_fifo32_current_1215 as Joined
import study_shared_main_calls_1203 as Main
import compose_sunny_events_1212 as Sunny
import study_boot_splash_layout_1214 as Splash
import compose_zelda2_loader_workspace_1214 as Workspace
import study_music_fetch_1215 as Fetch

R,T,N,C=A.R,A.T,A.N,A.C
H=lambda b:sha256(b).hexdigest()

WAIT_SOURCE='''
.segment "WAIT"
WaitNormalNMI:
 php
 pha
 txa
 pha
 lda $00
 pha
 lda $01
 pha
 inc $0775
 lda $077a
 pha
 lda #0
 sta $5113
 sta $0139
 lda $0779
 sta $2000
AwaitNMI:
 bit $0139
 bpl AwaitNMI
 lda $0779
 and #$7b
 sta $2000
 pla
 sta $077a
 dec $0775
ActiveBank:
 lda #0
 sta $5113
 pla
 sta $01
 pla
 sta $00
 pla
 tax
 pla
 plp
 rts
'''


class Done(Exception):pass


def snapshot(m):
    return dict(A.state(m),cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
        maps=list(m.rawtags),low=m.low_bank,Mirror_PPUMASK=N.get(m,'Mirror_PPUMASK'),
        ReloadCHRBank=m[0x146],PPUCTRL=m.ppuctrl,PPUDATA_reads=m.ppu_reads)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--persist-docs',action='store_true');a=p.parse_args()
    raw=Joined.joined.pending.Inputs.S.T.ROM.read_bytes();image=Joined.compose(raw);_,_,info=Joined.reference()
    boot=Sunny.boot_component((83,89,11,3));bootcode=boot['images']['SY_ROM_BOOT']
    splash=Splash.Host.assemble(Splash.CORE+Splash.INIT,{'CORE':(0xda65,155),'INIT':(0xdb00,256)})
    assert bootcode.count(bytes.fromhex('2000d9'))==1
    bootcode=bootcode.replace(bytes.fromhex('2000d9'),b'\x20'+splash['symbols']['Setup'].to_bytes(2,'little'))
    actualboot=image[C.off(62,0xa154):C.off(62,0xa154)+len(bootcode)]
    assert actualboot==bootcode
    generic=Workspace.program(Fetch.restore(image),relocated=True)['new'];gz=generic['symbols']
    assert image[C.off(14,0xa2ec):C.off(14,0xa580)]==generic['images']['HOOK']
    targets={(0xbe,v):k for k,v in boot['symbols'].items()if k in('SyRomBoot','SyCold','SyColdAllowed','SyWarm','SyRestore','SyRomBootDone')}
    targets.update({(4,v):k for k,v in [(0xd900,'RAM4_D900'),(0xd800,'RAM4_D800'),(0xd767,'RAM4_D767'),(0xdb00,'RAM4_DB00')]})
    for name in('Game','GameLoad','LoadIfNeeded','Cold','Route','More','Dispatch','Extended','Decode','OldDecode','Loaded','Restore','Confirm'):
        if name in gz:targets[(0x8e if gz[name]<0xc000 else 4,gz[name])]='Generic_'+name
    targets[(0xec,info['frontend_labels']['SceneGate'])]='SceneGate'
    targets[(1,0xb800)]='PrivateMountBoot'
    targets[(1,info['labels']['BootOrContinue'])]='BootOrContinue'
    carry,=[r['pc']+2 for r in generic['instructions']if r['op']=='INC'and r.get('operand')==1]
    waiter=Workspace.Routes.S.M.assemble(WAIT_SOURCE,{'WAIT':(0xd900,225)})
    assert len(waiter['images']['WAIT'])==67
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{}
    q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(A,Joined,Joined.joined)},
        current_constructor_SHA256=H(bootcode),current_constructor_symbols=boot['symbols'],generic_symbols=gz,
        generic_instructions=generic['instructions'],wait_prototype=dict(source=WAIT_SOURCE,bytes=len(waiter['images']['WAIT']),symbols=waiter['symbols'],hex=waiter['images']['WAIT'].hex(),mounted=False,allocation_granted=False),rows=[])
    outer['Jay_pre_lives_constructors_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    oldbus,oldcpu=R.Bus,R.CPU
    class Bus(oldbus):
        def __init__(self,*args,**kwargs):
            self.cost_armed=False;self.cost_main=-1;self.cost_point=None;self.cost_events=[];self.cost_clock=0;self.cost_first7=None
            self.cost_next=None;self.cost_tokens=Counter();self.cost_token_max=0;self.cost_nmi_cuts=[];self.cost_seen_pages=set();self.cost_page_clock=0
            super().__init__(*args,**kwargs)
        def __setitem__(self,at,v):
            hit=self.cost_armed and isinstance(at,int)and at>=0x8000 and self.rawtags[(at-0x8000)//8192]==4 and at&8191 in range(0x1ff0,0x1ff4)
            before=bytes(self.ram[4][0x1ff0:0x1ff4]).hex()if hit else None
            super().__setitem__(at,v)
            if hit and len(self.cost_events)<240:self.cost_events.append(dict(event='cookie_write',main=self.cost_main,clock=self.cost_clock,point=self.cost_point,address=at,value=v,before=before,after=bytes(self.ram[4][0x1ff0:0x1ff4]).hex()))
    class CPU(oldcpu):
        def step(self):
            m=self.memory
            if m.cost_armed:
                here=(m.rawtags[(self.pc-0x8000)//8192]if self.pc>=0x8000 else -1,self.pc)
                m.cost_point=here;m.cost_clock=self.processorCycles
                if here==(4,gz['Next']):
                    if m.cost_next is not None:
                        delta=self.processorCycles-m.cost_next;m.cost_token_max=max(m.cost_token_max,delta);m.cost_tokens[delta]+=1
                    m.cost_next=self.processorCycles
                if here==(4,carry):
                    page=(m.low_bank,m[1])
                    if page not in m.cost_seen_pages:
                        m.cost_seen_pages.add(page)
                        fork=R.Fork.clone(m);fork.cost_armed=False
                        assert m[0x775]==0
                        fork[0x775]=1
                        fork[0x139]=0
                        cut=CPU(memory=fork,pc=self.pc);cut.a,cut.x,cut.y,cut.p,cut.sp=self.a,self.x,self.y,self.p,self.sp
                        saved_low=fork.low_bank;fork[0x5113]=0
                        before=dict(ppu_addr=fork.ppu_addr,toggle=fork.toggle,buffer=fork.buffer,upper=fork.upper,CHR=list(fork.chr_latches),maps=list(fork.rawtags),smc=T.peek(fork,0x15a,0x17b).hex(),ZP=T.peek(fork,0,4).hex(),reads=fork.ppu_reads)
                        log_start=len(fork.writes)
                        stop=cut.pc,cut.sp;cut.nmi()
                        for _ in range(100000):
                            if(cut.pc,cut.sp)==stop:break
                            cut.step()
                        else:raise AssertionError('Actual token NMI bound')
                        after=dict(ppu_addr=fork.ppu_addr,toggle=fork.toggle,buffer=fork.buffer,upper=fork.upper,CHR=list(fork.chr_latches),maps=list(fork.rawtags),smc=T.peek(fork,0x15a,0x17b).hex(),ZP=T.peek(fork,0,4).hex(),reads=fork.ppu_reads)
                        m.cost_nmi_cuts.append(dict(page=page,SP=self.sp,P=self.p,low_during_decode=saved_low,before=before,after=after,cycles=cut.processorCycles,work_cycles_since_previous_page=self.processorCycles-m.cost_page_clock,AXYP_preserved=[cut.a,cut.x,cut.y,cut.p]==[self.a,self.x,self.y,self.p],IO=[r for r in fork.writes[log_start:]if r[0]>=0x2000 and r[0]<0x6000]))
                        m.cost_page_clock=self.processorCycles
                if here in targets:
                    name=targets[here]
                    if name in('RAM4_D800','RAM4_D900')or len(m.cost_events)<240:
                        m.cost_events.append(dict(event='entry',name=name,main=m.cost_main,clock=self.processorCycles,point=here,regs=[self.a,self.x,self.y,self.p,self.sp],state=snapshot(m),code=T.peek(m,self.pc,self.pc+16).hex()))
            return super().step()
    normal=R.Probe.I.Hot.normal_nmi
    def nmi(m):
        if m.cost_armed and N.get(m,'OperMode')==1 and N.get(m,'ScreenRoutineTask')==7:
            m.cost_first7=snapshot(m);raise Done
        return normal(m)
    with T.context(),patch.object(R,'Bus',Bus),patch.object(R,'CPU',CPU),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',nmi):
        title=R.full_menu(image,0);N.put(title,NmiDisable=255);T.Q.P.O.UI.key(title,64);A.title_ready(title)
        q['title_state']=snapshot(title)
        identities=R.Probe.I.Current.Cadence.Previous.roster(image)
        for name in('JAY MCCRAY','STEVE HERMANN'):
            m=R.Fork.clone(title);m.cost_armed=False;A.open_select(m);nav=A.navigate(m,name,identities,image)
            row=dict(name=name,navigation=nav,before_Start=snapshot(m),Mains=[],events=[])
            m.cost_armed=True;m.cost_main=0;m.cost_events=[];m.cost_next=None;m.cost_tokens=Counter();m.cost_token_max=0;m.cost_nmi_cuts=[];m.cost_seen_pages=set();m.cost_page_clock=0
            try:
                for index in range(32):
                    m.cost_main=index;before=snapshot(m);trace=Main.Calls()
                    cycles,ncycles=T.B.main_step(m,16 if index==0 else 0,trace)
                    row['Mains'].append(dict(index=index,before=before,after=snapshot(m),cycles=cycles,NMI_cycles=ncycles,
                        top_calls=Main.summary(trace.closed,24),top_pages=[dict(tag=b,pc=pc,cycles=n)for(b,pc),n in trace.regions.most_common(8)]))
                    print('PRE_LIVES_MAIN',name,index,cycles,before['task'],snapshot(m)['task'],flush=True)
            except Done:pass
            assert m.cost_first7 is not None
            row.update(events=m.cost_events,first_Task7=m.cost_first7,token_cycles_histogram=dict(m.cost_tokens),maximum_token_cycles=m.cost_token_max,token_normal_NMI_cuts=m.cost_nmi_cuts)
            row['maximum_page_work_cycles']=max(cut['work_cycles_since_previous_page']for cut in m.cost_nmi_cuts)
            row['post_last_page_Main_work_cycles']=row['Mains'][0]['cycles']-m.cost_page_clock
            q['rows'].append(row);save()
    q['passed']=True;q['scope']='Unmodified joined32 actual serial Start from reconstructed native Task14 title, complete initialized reset archive banks, through first ordinary Task7 NMI. Main timing is source CPU, not physical cadence. Ordered actual entries, full cookie values and JSR inclusive scopes are passive.'
    save()
    if a.persist_docs:(C.ROOT/'docs/qa/jay-pre-lives-constructors-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
