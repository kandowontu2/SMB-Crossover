"""New public32 observer for3172: nonadmitted source CPU only.

Frozen AEC2/A-window/bc1c controls retain their existing precise projections.
The new runner admits one Loaded restore and three explicitly verified loans.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,time,traceback,inspect
import study_music_c108_pair_speed_layout_1225 as S
import qualify_music_c108_nonadmitted_1225 as F

H=F.H;V,R,T=F.V,F.R,F.T
KEY='Music_C108_paired_speed_public32_1225'
CHILD='3172d1925fa36f9b1dc5e19d8251914f01daafbc7a4ddd1c015a7c42dc6836b7'
SOURCE='cdbbad30c0dd133c507d14a669d5c0f07228e6651b558c21b9756575f95a972f'


def save(path,q):
    with patch.object(F,'KEY',KEY):F.save(path,q)


def runner(bus):
    text=inspect.getsource(V.execute)
    old="""        restores=[r['pc']for r in obj['instructions']if r['op']=='STA'and r.get('operand')==0x5115
            and z['OldDecode']<r['pc']<0xdbfe]
        assert len(restores)==2 and output_site in restores
        restore_sites=set(restores)-{output_site};assert len(restore_sites)==1"""
    new="""        restores=[z['Loaded']+5]
        restore_sites=set(restores)
        assert m.bundle['raw'] and new"""
    assert text.count(old)==1;text=text.replace(old,new)
    old="if pc==z['Loaded']and new:assert m.rawtags[1]==m[0x145]==0x8e"
    assert text.count(old)==1;text=text.replace(old,"if pc==z['Loaded']+8 and new:assert m.rawtags[1]==m[0x145]==0x8e")
    old="assert outputs and len(restores)==(len(outputs)if new else 0)"
    assert text.count(old)==1;text=text.replace(old,"assert outputs and len(restores)==1")
    text=text.replace('child-only A14 restoration after one decoded bank','child-only A14 restoration at Loaded after all decoded banks')
    scope=dict(vars(V));scope['Bus']=bus;exec(compile(text,__file__+'::new-typed-Loaded-runner','exec'),scope)
    return scope['execute'],H(text.encode())


def observers(p,active,expected):
    z=p['obj']['symbols'];bc=p['before'];BaseBus,BaseCPU=F.observers(bc,active)
    restores=z['Loaded']+5;tags_pc=z['Loaded']+10
    end_decode=max(r['pc']for r in p['obj']['instructions']if r['segment']=='EXT'and r['op']=='RTS')
    inx,=[r['pc']for r in p['obj']['instructions']if r['segment']=='LOAD'and z['More']<=r['pc']<z['PageOne']and r['op']=='INX']
    loans={z['Extended']+4:('entry_enter',0xec),z['Extended']+10:('entry_restore',0x8e),z['Single']+5:('exit_enter',0xec)}
    class Bus(BaseBus):
        def __init__(self,*a,**kw):
            self.speed_banks=[];self.speed_bank=None;self.speed_window=False;self.speed_writes=0;self.speed_reads=Counter()
            self.speed_initial=[];self.speed_inx=[];self.speed_loaded=[];self.speed_helper=Counter();self.speed_exits=[]
            self.speed_gate_frame=None;self.speed_prepare_frame=None;self.speed_exit_frame=None;self.speed_X_wait=False;self.speed_X_rows=[]
            super().__init__(*a,**kw)
        def __getitem__(self,at):
            if isinstance(at,int)and getattr(self,'observe',False)and active.get('kind')=='paired'and self.speed_window and 0xa000<=at<0xc000:
                tag=self.rawtags[1];pc=self.point[1]
                if tag in(5,6):
                    assert pc in(z['Copy'],z['Copy']+8),('Unexpected RAMA read',self.point,at)
                    self.speed_reads['history']+=1
                elif tag==0xec:
                    assert z['MusicExit']<=at<z['MusicGate'],('Unexpected helper-window read',self.point,at)
                    assert self[0x145]==0xec;self.speed_reads['exit_ROM_instruction_or_operand']+=1
                else:
                    assert tag==self[0x145]==0x8e and pc==tags_pc and at==z['Tags']+active['target'],('A14 read before restore/Tags',self.point,at,tag)
                    self.speed_reads['restored_Tags']+=1
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            armed=getattr(self,'observe',False)and active.get('kind')=='paired'
            if armed and self.speed_window and at==4:assert self.speed_bank is not None,('04 write between banks',self.point)
            if armed and isinstance(at,int)and 0xa000<=at<0xc000 and self.rawtags[1]in(5,6):
                assert self.speed_bank==self.rawtags[1]and at==0xa000+self.speed_writes
                self.speed_writes+=1
            if armed and at in(0x145,0x5115):
                self.map_rows.append(dict(point=self.point,address=at,value=value&255,A_before=self.rawtags[1],shadow_before=self[0x145],P=self.probe_P,SP=self.probe_SP,PPUCTRL=self.ppuctrl))
            if armed and at==0x5115 and self.point[0]==4 and self.point[1]in loans:
                name,wanted=loans[self.point[1]];assert value==wanted and self.low_bank==0 and self.rawtags[2]==self[0x7da1]==4
                assert not(self.ppuctrl&128)and self.probe_P&4
                if name=='entry_enter':assert self.rawtags[1]==self[0x145]==0x8e
                elif name=='entry_restore':assert self.rawtags[1]==0xec and self[0x145]==0x8e
                else:assert self.rawtags[1]==self.speed_banks[-1]['bank']and self[0x145]==0xec
                row=dict(name=name,point=self.point,address=at,value=value,A_before=self.rawtags[1],shadow_before=self[0x145],P=self.probe_P,SP=self.probe_SP,PPUCTRL=self.ppuctrl)
                self.observe=False
                try:result=super().__setitem__(at,value)
                finally:self.observe=True
                row.update(A_after=self.rawtags[1],shadow_after=self[0x145]);self.loan_rows.append(row);return result
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        def step(self):
            m=self.memory;pc=self.pc;new=isinstance(m,Bus)and m.observe and active.get('kind')=='paired'
            if new:
                tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1;m.point=(tag,pc);m.probe_P=self.p;m.probe_SP=self.sp
                if tag==0x8e and pc==z['More']:assert self.x==255
                if tag==0x8e and pc==z['More']+6:
                    assert self.a==0 and self.x==255;m.speed_initial.append(dict(before04=m[4],X=self.x,P=self.p))
                if tag==0x8e and pc==inx:
                    assert self.x==255;m.speed_inx.append(dict(beforeX=self.x,beforeP=self.p))
                if tag==4 and pc==z['OldDecode']:
                    assert m[4]==0 and self.a in(5,6)and m.speed_bank is None
                    m.speed_window=True;m.speed_bank=self.a;m.speed_writes=0
                if tag==4 and pc==end_decode:
                    assert m.speed_bank is not None and m.speed_writes==8192 and(m[4],m[5])==(0,0xc0)
                    assert m.rawtags[1]==m[0x145]==m.speed_bank
                    digest=H(m.ram[m.speed_bank]);assert digest==expected[active['target'],m.speed_bank]
                    m.speed_banks.append(dict(bank=m.speed_bank,writes=m.speed_writes,final04=0,final05=0xc0,SHA256=digest));m.speed_bank=None
                if tag==4 and pc==z['Loaded']:
                    wanted=0xec if active['target']>=6 else m.speed_banks[-1]['bank']
                    assert m.rawtags[1]==m[0x145]==wanted
                    m.speed_loaded.append(dict(A_before=wanted,shadow_before=m[0x145],PC=pc))
                if tag==0xec and z['MusicPrepare']<=pc<0xaf32+119:
                    assert not(m.ppuctrl&128)and self.p&4 and m.low_bank==0 and m.rawtags[2]==m[0x7da1]==4
                    assert m[pc]==p['obj']['images']['HELPER'][pc-0xaf32]
                    assert m[0x145]==(0xec if z['MusicExit']<=pc<z['MusicGate']else 0x8e)
                    if pc==z['MusicPrepare']:
                        assert self.x==active['target'];m.speed_helper['prepare']+=1;m.speed_prepare_frame=(self.sp,self.y)
                    if pc==z['MusicGate']:
                        assert self.a==self.x==active['target'];m.speed_helper['gate']+=1;m.speed_gate_frame=(self.sp,self.x,self.y,len(m.writes))
                    if pc==z['MusicRefuse']+2:
                        assert self.a==z['Fetch']&255 and(self.sp,self.x,self.y,len(m.writes))==m.speed_gate_frame;m.speed_helper['refuse']+=1
                    if pc==z['MusicExit']-1:
                        selector=p['obj']['images']['SPLIT'][active['target']-6]
                        assert self.a==selector and self.x==0x8e and(self.sp,self.y)==m.speed_prepare_frame
                        assert m[0xda26]==m[0xda27]==0 and m[z['Index']+1]==selector&127
                        assert m[z['RefillCall']+1]|m[z['RefillCall']+2]<<8==z['Refill'];m.speed_X_wait=True
                    if pc==z['MusicExit']:
                        m.speed_helper['exit']+=1;m.speed_exit_frame=(self.sp,self.x,self.y)
                    if pc==z['MusicGate']-1:
                        assert(self.sp,self.x,self.y)==m.speed_exit_frame and m[0x145]==m.rawtags[1]==0xec
                        m.speed_exits.append(dict(SP=self.sp,X=self.x,Y=self.y,shadow=0xec,hardware=0xec))
                if tag==4 and m.speed_X_wait and pc in(z['ReadSite0']+5,z['Match']):
                    assert self.x==0x8e;m.speed_X_rows.append(pc);m.speed_X_wait=False
            result=super().step()
            if new:
                if pc==inx:assert self.x==0 and self.p&0x82==2
                if pc==tags_pc:m.speed_window=False
            return result
    return Bus,CPU


def run(output):
    start=time.monotonic();assert H(Path(S.__file__).read_bytes())==SOURCE
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==S.B.A.PIN
    p=S.program();records,_=S.B.local_records(raw,p);image=S.B.apply(raw,records);assert H(image)==CHILD and S.B.apply(image,records,True)==raw
    base=p['before'];bc_records,_=S.B.local_records(raw,base);bc=S.B.apply(raw,bc_records);assert H(bc)==S.BASE_IMAGE
    control=p['parent'];aw=S.B.A.compose(raw,control)
    expected={(r['tag'],r['bank']):r['output_SHA256']for r in S.zero_low_data(raw,p)['rows']}
    active={};Bus,CPU=observers(p,active,expected);captured=[]
    class Capture(Bus):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);captured.append(self)
    execute,runner_SHA=runner(Capture);path=output/'receipt.json';prior=json.loads(path.read_bytes()).get(KEY,{})
    history=prior.get('failed_histories',[])
    if prior.get('failure'):history=history+[dict(error=prior['failure'],source=prior['source_SHA256'],completed=len(prior['rows']))]
    q=dict(source_only=True,nonadmitted_only=True,passed=False,source_qualified=False,native_qualified=False,installed=False,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),frozen_candidate_source_SHA256=SOURCE,candidate_SHA256=CHILD,scalar_control_SHA256=S.BASE_IMAGE,
        parent_SHA256=H(raw),Awindow_control_SHA256=H(aw),new_typed_runner_SHA256=runner_SHA,rows=[],failed_histories=history,NMI_executions=0)
    try:
        with T.context(),patch.object(V,'Bus',Capture),patch.object(R,'CPU',CPU):
            for target in range(16):
                for warm in(False,True):
                    active.update(kind='AEC2',target=target,warm=warm);a,left=V.execute(raw,control['before'],target,warm,False,control['record'][1])
                    active['kind']='A-window';b,middle=V.execute(aw,control['after'],target,warm,True,control['record'][2])
                    active['kind']='C108';c,scalar=V.execute(bc,base['obj'],target,warm,True,bc_records[-1][2])
                    active['kind']='paired';d,right=execute(image,p['obj'],target,warm,True,records[-1][2]);m=captured[-1]
                    for name,state in(('AEC2',a),('A-window',b),('bc1c',c)):
                        diff=[k for k in d if d[k]!=state[k]];assert not diff,('Speed public32',target,warm,name,diff,{k:[state[k],d[k]]for k in diff if k not in('IO','remaining_PPU_reads')})
                    loaded=not warm and target!=0;helper=loaded and target>=6
                    assert len(m.speed_initial)==len(m.speed_inx)==len(m.speed_loaded)==int(loaded)
                    assert len(m.loan_rows)==3*int(helper)and len(m.speed_exits)==len(m.speed_X_rows)==int(helper)
                    assert len(m.speed_banks)==sum(t==target for t,_ in expected)if loaded else not m.speed_banks
                    assert not m.speed_window and m.speed_bank is None
                    q['rows'].append(dict(target=target,warm=warm,AEC2=left,Awindow=middle,scalar=scalar,child=right,
                        child_minus_scalar_cycles=right['cycles']-scalar['cycles'],child_minus_Awindow_cycles=right['cycles']-middle['cycles'],
                        initial04=m.speed_initial,INX=m.speed_inx,banks=m.speed_banks,Awindow_read_classes=dict(m.speed_reads),
                        helper_counts=dict(m.speed_helper),helper_loans=m.loan_rows,helper_coherent_RTS=m.speed_exits,Loaded_entry=m.speed_loaded,map_transitions=m.map_rows))
                    save(path,q);print('C108_PAIR_PUBLIC32',target,warm,q['rows'][-1]['child_minus_scalar_cycles'],q['rows'][-1]['child_minus_Awindow_cycles'],flush=True);captured.clear()
        q.update(passed=True,cases=32,seconds=round(time.monotonic()-start,3),
            public_state_native_live_stack_SMC_all8WRAM_PPU_CHR_exact=True,ordered_source_reads_and_typed_IO_exact=True,
            every_OldDecode_04zero_and8192_ordered_writes=True,helper_exit_EC_coherent_through_RTS=True,
            all_Awindow_reads_until_Tags_classified=True,
            scope='New32 nonadmitted detached public calls only. No prior masks changed, no periodic/admitted NMI, nativeMesen or installation. Root approval and fresh static reader closure required before periodic NMI.')
        save(path,q)
    except BaseException as error:
        q.update(failure=repr(error)[:6000],traceback=traceback.format_exc()[-8000:],seconds=round(time.monotonic()-start,3));save(path,q);raise
    assert H(Path(S.__file__).read_bytes())==SOURCE and H(Path(__file__).read_bytes())==q['source_SHA256']
    print('C108_PAIR_PUBLIC32_COMPLETE',CHILD,q['seconds'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);run(ap.parse_args().output)
