"""Limited source approval: nonadmitted public32 before forced NMI probes."""
from pathlib import Path
from collections import Counter
from unittest.mock import patch
import argparse,json,time,traceback,inspect
import study_music_c108_prepub_wait_layout_1225 as C
import qualify_music_c108_pair_speed_1225 as Speed

V,R,T=Speed.V,Speed.R,Speed.T;H=Speed.H
KEY='Music_C108_prepub_nonadmitted_public32_1225'
CHILD='6aa38b43e3d6f4b0ab0a14ee8f5a3636d306a1ed37664dda0ddd5f0907514a67'
SOURCE='c5e5d2ebf9aad52074bb3d181d4bdfe02d9556bf9e860e6e21042b889de5c471'


def save(path,q):
    with patch.object(Speed.F,'KEY',KEY):Speed.F.save(path,q)


def observers(p,active):
    Native=R.CPU
    class Bus(V.Bus):
        def __init__(self,*a,**kw):
            self.loans=[];self.wrapper_rows=[];self.publisher_rows=[];self.outer_rows=[];self.carry_rows=[]
            self.wrapper_active=False;self.wrapper_return_A=None;self.publisher_return=None;self.probe_P=0;self.probe_SP=0
            super().__init__(*a,**kw)
        def __setitem__(self,at,value):
            kind=active.get('kind');armed=getattr(self,'observe',False)and kind in('fast','child')
            omit=False;row=None
            if armed and at==0x5115:
                obj=active['obj'];z=obj['symbols'];tag,pc=self.point
                loans={z['Extended']+4:('decode_enter',0xec),z['Extended']+10:('decode_restore',0x8e),z['Single']+5:('decode_exit',0xec)}
                if tag==4 and pc in loans:
                    name,wanted=loans[pc];assert value==wanted and self.low_bank==0 and self.rawtags[2]==self[0x7da1]==4
                    assert not self.ppuctrl&128 and self.probe_P&4
                    if name=='decode_enter':assert self.rawtags[1]==self[0x145]==0x8e
                    elif name=='decode_restore':assert self.rawtags[1]==0xec and self[0x145]==0x8e
                    else:assert self.rawtags[1]in(5,6)and self[0x145]==0xec
                    omit=True;row=dict(name=name,point=self.point,value=value,hardware_before=self.rawtags[1],shadow=self[0x145],SP=self.probe_SP)
                if kind=='child'and pc==0x166 and tag==-1 and value==0xec:
                    assert self[0x16c]|self[0x16d]<<8==z['MusicPublishWait']
                    assert self.rawtags[1]==0x8e and self[0x145]==0xec and not self.wrapper_active
                    assert self.low_bank==0 and self.rawtags[2]==self[0x7da1]==4 and not self.ppuctrl&128 and self.probe_P&4
                    self.wrapper_active=True;omit=True;row=dict(name='publisher_wrapper_enter',point=self.point,value=value,hardware_before=0x8e,shadow=0xec,SP=self.probe_SP)
                elif kind=='child'and pc==0x175 and tag==-1 and value==0xec:
                    assert self.wrapper_active and self.rawtags[1]==0xbe and self[0x145]==0xec
                    assert self[0x16c]|self[0x16d]<<8==0xa03d and self.wrapper_return_A is not None
                    assert not self.ppuctrl&128 and self.probe_P&4
                    omit=True;row=dict(name='nested_publisher_restore_EC',point=self.point,value=value,hardware_before=0xbe,shadow=0xec,SP=self.probe_SP)
                elif kind=='child'and pc==0x175 and tag==-1 and value==0x8e and self.wrapper_active:
                    assert self.rawtags[1]==0xec and self[0x145]==0x8e and self.publisher_return is not None
                    self.wrapper_active=False
            if omit:
                self.observe=False
                try:result=super().__setitem__(at,value)
                finally:self.observe=True
                row['hardware_after']=self.rawtags[1];self.loans.append(row);return result
            return super().__setitem__(at,value)
    class CPU(Native):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def step(self):
            m=self.memory
            if isinstance(m,Bus)and m.observe:
                pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1
                m.point=(tag,pc);m.probe_P=self.p;m.probe_SP=self.sp
                if active.get('kind')=='child':
                    z=p['obj']['symbols'];word=lambda off:m[0x101+self.sp+off]|m[0x102+self.sp+off]<<8
                    if tag==0xec:
                        assert not m.ppuctrl&128 and self.p&4 and m.low_bank==0 and m.rawtags[2]==m[0x7da1]==4
                        assert m[pc]==p['obj']['images']['HELPER'][pc-0xaf32]
                    if(tag,pc)==(0xec,z['MusicPublishWait']):
                        call,=[r['pc']for r in p['obj']['instructions']if r['segment']=='LOAD'and r['op']=='JSR'and r.get('operand')==0x15a]
                        assert m.wrapper_active and m[0x145]==0xec and self.a==m[0x16a]==0
                        assert word(0)==0x16d and m[0x103+self.sp]==0x8e and word(3)==call+2
                        m.wrapper_return_A=None;m.publisher_return=None
                        m.wrapper_rows.append(dict(regs=[self.a,self.x,self.y,self.p,self.sp],stack5=bytes(m[0x101+self.sp+i]for i in range(5)).hex(),SMC33=bytes(m[0x15a:0x17b]).hex(),target=active['target']))
                    if(tag,pc)==(0xec,z['FinalBlockingPublisher']):
                        assert m.wrapper_active
                    if(tag,pc)==(0xbe,0xa03d)and m.wrapper_active:
                        assert self.a==m[0x16a]==0 and m[0x145]==0xbe
                        assert word(0)==0x16d and m[0x103+self.sp]==0xec and word(3)==z['NativePublisher']+14
                        m.publisher_rows.append(dict(entry_regs=[self.a,self.x,self.y,self.p,self.sp],stack7=bytes(m[0x101+self.sp+i]for i in range(7)).hex(),SMC33=bytes(m[0x15a:0x17b]).hex()))
                    if pc==0x16e and tag==-1 and m.wrapper_active:
                        if m.rawtags[1]==0xbe:
                            m.wrapper_return_A=self.a;m.publisher_return=(self.a,self.x,self.y)
                        elif m.rawtags[1]==0xec:
                            assert m.publisher_return==(self.a,self.x,self.y)
                            assert self.a==m.wrapper_return_A==m[0x179]and self.p&1==0
                            m.outer_rows.append(dict(regs=[self.a,self.x,self.y,self.p,self.sp],original_publisher_AXY=m.publisher_return,SMC33=bytes(m[0x15a:0x17b]).hex()))
                    if(tag,pc)==(0x8e,z['Vblank']-2):
                        assert not self.p&1 and not m.wrapper_active and not m.ppuctrl&128
                        m.carry_rows.append(dict(P=self.p,SP=self.sp,carry=0,target=active['target']))
            return super().step()
    return Bus,CPU


def run(output):
    start=time.monotonic();assert H(Path(C.__file__).read_bytes())==SOURCE
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==C.F.B.A.PIN
    p=C.program();records,grant,parent,image=C.local_records(raw,p);assert H(image)==CHILD and C.F.B.apply(image,records,True)==parent
    aw=p['parent'];active={};Bus,CPU=observers(p,active);captured=[]
    class Capture(Bus):
        def __init__(self,*a,**kw):super().__init__(*a,**kw);captured.append(self)
    execute,runner_SHA=Speed.runner(Capture);path=output/'receipt.json';old=json.loads(path.read_bytes()).get(KEY,{})
    histories=old.get('histories',[])
    if old.get('failure'):histories=histories+[dict(source_SHA256=old['source_SHA256'],failure=old['failure'],completed_cases=len(old['rows']))]
    models={str(Path(inspect.getfile(k)).resolve())for k in R.CPU.__mro__ if k is not object}
    before={k:H(Path(k).read_bytes())for k in models}
    q=dict(source_only=True,nonadmitted_only=True,passed=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        candidate_SHA256=CHILD,source_SHA256=H(Path(__file__).read_bytes()),frozen_candidate_source_SHA256=SOURCE,
        parent_SHA256=H(parent),AEC2_SHA256=H(raw),runner_SHA256=runner_SHA,rows=[],histories=histories,NMI_executions=0,model_files_before=before)
    try:
        with T.context(),patch.object(V,'Bus',Capture),patch.object(R,'CPU',CPU):
            for target in range(16):
                for warm in(False,True):
                    active.update(kind='AEC2',obj=aw['before'],target=target,warm=warm)
                    a,left=V.execute(raw,aw['before'],target,warm,False,aw['record'][1])
                    active.update(kind='fast',obj=p['before']['obj'])
                    fast_records,_=C.F.B.local_records(raw,p['before'])
                    b,middle=execute(parent,p['before']['obj'],target,warm,True,fast_records[-1][2])
                    active.update(kind='child',obj=p['obj'])
                    full,_=C.F.B.local_records(raw,p)
                    c,right=execute(image,p['obj'],target,warm,True,full[-1][2]);m=captured[-1]
                    for name,other in(('AEC2',a),('3172',b)):
                        diff=[k for k in c if c[k]!=other[k]]
                        assert not diff,('Prepub public32',target,warm,name,diff,{k:[other[k],c[k]]for k in diff if k not in('IO','remaining_PPU_reads')})
                    cold=not warm;assert len(m.wrapper_rows)==len(m.publisher_rows)==len(m.outer_rows)==len(m.carry_rows)==int(cold)
                    assert not m.wrapper_active
                    q['rows'].append(dict(target=target,warm=warm,AEC2=left,fast=middle,child=right,
                        extra_verified_loans=m.loans,wrapper=m.wrapper_rows,publisher=m.publisher_rows,outer_return=m.outer_rows,carry=m.carry_rows))
                    save(path,q);print('PREPUB_PUBLIC32',target,warm,flush=True);captured.clear()
        q.update(passed=True,cases=32,complete_native_all8RAM_live_stack_SMC_flags_AXYP_SP_PC_PPU_CHR_IO_reads_exact=True,
            verified_IO_projection='Only three exact C4 decode EC loan writes and two exact native0166/0175 EC wrapper loan writes per cold invocation are omitted; original BE and8E publisher writes remain exact. Existing outputmap/Loaded projection unchanged.',
            wrapper_publisher_returnA_AXY_SMC_and_foreign_C0_exact=True)
    except BaseException as e:
        q.update(failure=repr(e),traceback=traceback.format_exc()[-8000:]);q['model_files_after']={k:H(Path(k).read_bytes())for k in models}
        assert q['model_files_after']==before;q['seconds']=round(time.monotonic()-start,3);save(path,q);raise
    q['model_files_after']={k:H(Path(k).read_bytes())for k in models};assert q['model_files_after']==before
    q['seconds']=round(time.monotonic()-start,3);save(path,q);print('PREPUB_PUBLIC32_COMPLETE',q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
