"""Complete32 nonadmitted public calls of the frozen C108 alternative.

Compare AEC2, the frozen A-window control and the exact C108 child. No NMI is
injected. Only four new verified A108 loan writes are projected from I/O.
All other projections are the frozen A-window qualifier's existing contract.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,time,traceback
import study_music_c108_pulse_alternative_1225 as C
import qualify_music_awindow_outputs_1225 as V

H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_nonadmitted_public32_1225'
CANDIDATE_SOURCE='d3b530b1116537021070c004dd3fca3add2942f2bf5bfcd7e0f4ccc8cfa2bd42'
CANDIDATE='bc1c87a07acca526c37ffd1527a5681fa936700c3a7c4584ceb5d07d192546f9'
CONTROL_SOURCE='4a63d0869191bdf420ab53c1a04810f8bd228a9a06c5db521cf7360021a94c91'
R,T=V.R,V.T


def save(path,q):
    old=path.read_bytes();text=old.decode();decoder=json.JSONDecoder();at=text.index('{')+1;found=False
    while True:
        while text[at].isspace():at+=1
        if text[at]=='}':break
        key,after=decoder.raw_decode(text,at);at=after
        while text[at].isspace():at+=1
        assert text[at]==':';at+=1
        while text[at].isspace():at+=1
        value,end=decoder.raw_decode(text,at)
        if key==KEY:
            text=text[:at]+json.dumps(q,separators=(',',':'))+text[end:];found=True;break
        at=end
        while text[at].isspace():at+=1
        if text[at]==',':at+=1
        else:assert text[at]=='}'
    if not found:
        end=text.rfind('}');text=text[:end]+(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(q,separators=(',',':'))+text[end:]
    new=text.encode();parsed=json.loads(new);original=json.loads(old)
    assert {k:v for k,v in parsed.items()if k!=KEY}=={k:v for k,v in original.items()if k!=KEY}
    temp=path.with_name('receipt.nonadmitted.tmp');temp.write_bytes(new)
    assert path.read_bytes()==old,'Aggregate changed during atomic update'
    temp.replace(path)


def observers(p,active):
    z=p['obj']['symbols'];base_bus=V.Bus;base_cpu=R.CPU
    loans={z['Extended']+4:('entry_enter',0xec,0x8e,0x8e),
        z['Extended']+10:('entry_restore',0x8e,0xec,0x8e),
        z['Single']+5:('exit_enter',0xec,0x8e,0xec),
        z['Single']+11:('exit_restore',0x8e,0xec,0x8e)}
    class Bus(base_bus):
        def __init__(self,*args,**kw):
            self.loan_rows=[];self.map_rows=[];self.helper_counts=Counter();self.helper_heads=Counter()
            self.helper_phase=None;self.entry_frame=None;self.gate_frame=None;self.first_token_wait=False
            self.preparation_rows=[];self.exit_rows=[];self.dead_X_rows=[];self.probe_P=0;self.probe_SP=0
            super().__init__(*args,**kw)
        def __setitem__(self,at,value):
            armed=getattr(self,'observe',False)and active.get('kind')=='C108'
            if armed and at in(0x145,0x5115):
                self.map_rows.append(dict(point=self.point,address=at,value=value&255,A_before=self.rawtags[1],
                    shadow_before=self[0x145],P=self.probe_P,SP=self.probe_SP,PPUCTRL=self.ppuctrl,low=self.low_bank))
            if armed and at==0x5115 and tuple(self.point)[0]==4 and self.point[1]in loans:
                name,wanted,hardware,shadow=loans[self.point[1]]
                assert value==wanted and self.rawtags[1]==hardware and self[0x145]==shadow,(name,value,self.rawtags[1],self[0x145])
                assert self.low_bank==0 and self.rawtags[2]==self[0x7da1]==4
                assert not(self.ppuctrl&128)and self.probe_P&4
                row=dict(name=name,point=self.point,address=at,value=value,A_before=hardware,shadow_before=shadow,
                    P=self.probe_P,SP=self.probe_SP,PPUCTRL=self.ppuctrl,low=self.low_bank)
                # Retain the actual write in the underlying peripheral log; omit
                # only this proved adapter event from V's comparable I/O list.
                prior=self.observe;self.observe=False
                try:result=super().__setitem__(at,value)
                finally:self.observe=prior
                row.update(A_after=self.rawtags[1],shadow_after=self[0x145]);self.loan_rows.append(row)
                return result
            return super().__setitem__(at,value)
    class CPU(base_cpu):
        def step(self):
            m=self.memory
            if isinstance(m,Bus)and m.observe and active.get('kind')=='C108':
                pc=self.pc;tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1
                m.point=(tag,pc);m.probe_P=self.p;m.probe_SP=self.sp
                if tag==0xec and z['MusicPrepare']<=pc<0xaf32+p['sizes']['HELPER']:
                    assert not(m.ppuctrl&128)and self.p&4 and m.low_bank==0
                    assert m.rawtags[2]==m[0x7da1]==4
                    assert m[pc]==p['obj']['images']['HELPER'][pc-0xaf32]
                    m.helper_heads[(m.helper_phase,m[0x145],m.rawtags[1])]+=1
                    if pc==z['MusicPrepare']:
                        assert self.x==active['target']and m[0x145]==0x8e and m.ram[4][0x1ff0]==0
                        m.helper_phase='entry';m.helper_counts['prepare']+=1;m.entry_frame=(self.sp,self.y)
                    if pc==z['MusicGate']:
                        assert self.a==self.x==active['target'];m.helper_counts['gate']+=1
                        m.gate_frame=(self.sp,self.x,self.y,len(m.writes))
                    if pc==z['MusicRefuse']+2:
                        assert self.a==z['Fetch']&255
                        assert(self.sp,self.x,self.y,len(m.writes))==m.gate_frame
                        m.helper_counts['gate_refuse']+=1
                    if pc==z['MusicExit']-1:
                        selector=p['obj']['images']['SPLIT'][active['target']-6]
                        assert self.a==selector and self.x==0x8e and(self.sp,self.y)==m.entry_frame
                        assert m[0xda26]==m[0xda27]==0 and m[z['Index']+1]==selector&127
                        assert m[z['RefillCall']+1]|m[z['RefillCall']+2]<<8==z['Refill']
                        assert m[z['ReadSite0']+1]|m[z['ReadSite0']+2]<<8==z['Fetch']
                        m.preparation_rows.append(dict(tag=active['target'],raw_selector=self.a,SP=self.sp,Y=self.y,X=self.x))
                        m.first_token_wait=True
                    if pc==z['MusicExit']:
                        assert m[0x145]==0xec and m[z['ReadSite0']+1]==z['Fetch']&255
                        m.helper_phase='exit';m.helper_counts['exit']+=1
                    if pc==z['MusicGate']-1:
                        assert m[0x145]==self.x==0x8e
                        m.exit_rows.append(dict(SP=self.sp,Y=self.y,X=self.x,PPUCTRL=m.ppuctrl,Mirror=m[0x77a],Disable=m[0x775],NmiDisable=m[0x139]))
                if tag==4 and m.first_token_wait and pc in(z['ReadSite0']+5,z['Match']):
                    assert self.x==0x8e
                    m.dead_X_rows.append(dict(first_token_TAX_PC=pc,raw_X=self.x,header_A=self.a,SP=self.sp))
                    m.first_token_wait=False
            return super().step()
    return Bus,CPU


def run(output):
    started=time.monotonic();path=output/'receipt.json';old=json.loads(path.read_bytes());prior=old.get(KEY,{})
    history=prior.get('failed_histories',[])
    if prior.get('failure'):history=history+[dict(source_SHA256=prior.get('source_SHA256'),failure=prior['failure'],rows=prior.get('rows',[]))]
    assert H(Path(C.__file__).read_bytes())==CANDIDATE_SOURCE and H(Path(V.__file__).read_bytes())==CONTROL_SOURCE
    installed=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes';raw=installed.read_bytes();assert H(raw)==C.A.PIN
    p=C.program();records,grant=C.local_records(raw,p);image=C.apply(raw,records);assert H(image)==CANDIDATE and C.apply(image,records,True)==raw
    control=p['parent'];aw=C.A.compose(raw,control);assert H(aw)==V.CHILD
    z=p['obj']['symbols'];assert z['Pulse']>>8==z['Fetch']>>8 and(z['Pulse']&255)!=(z['Fetch']&255)
    q=dict(source_only=True,nonadmitted_only=True,passed=False,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),frozen_candidate_source_SHA256=CANDIDATE_SOURCE,
        control_qualifier_SHA256=CONTROL_SOURCE,parent_SHA256=H(raw),awindow_control_SHA256=H(aw),candidate_SHA256=H(image),
        same_high_page_and_distinct_low_proved=True,Pulse=z['Pulse'],Fetch=z['Fetch'],exact_preimage_and_inverse=True,
        NMI_executions=0,admitted_cases=0,rows=[],failed_histories=history)
    active={};Bus,CPU=observers(p,active);observed=[]
    class CapturingBus(Bus):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);observed.append(self)
    try:
        with T.context(),patch.object(V,'Bus',CapturingBus),patch.object(R,'CPU',CPU):
            for target in range(16):
                for warm in(False,True):
                    active.update(kind='AEC2',target=target,warm=warm)
                    a,left=V.execute(raw,control['before'],target,warm,False,control['record'][1])
                    active['kind']='A-window'
                    b,middle=V.execute(aw,control['after'],target,warm,True,control['record'][2])
                    active['kind']='C108'
                    c,right=V.execute(image,p['obj'],target,warm,True,records[-1][2]);m=observed[-1]
                    for label,other in(('AEC2',a),('A-window',b)):
                        different=[k for k in c if c[k]!=other[k]]
                        assert not different,('Complete public comparison',target,warm,label,different,
                            {k:[other[k],c[k]]for k in different if k not in('IO','remaining_PPU_reads')})
                    helper=not warm and target>=6
                    assert dict(m.helper_counts)==({'prepare':1,'gate':1,'gate_refuse':1,'exit':1}if helper else{})
                    assert len(m.loan_rows)==(4 if helper else 0)and len(m.preparation_rows)==len(m.exit_rows)==len(m.dead_X_rows)==int(helper)
                    assert not m.first_token_wait
                    q['rows'].append(dict(target=target,warm=warm,AEC2=left,Awindow=middle,child=right,
                        child_minus_Awindow_cycles=right['cycles']-middle['cycles'],helper_counts=dict(m.helper_counts),
                        exact_extra_loan_IO=m.loan_rows,map_transition_rows=m.map_rows,
                        helper_head_classes=[dict(phase=k[0],shadow=k[1],hardware=k[2],heads=n)for k,n in m.helper_heads.items()],
                        common_preparation=m.preparation_rows,blocking_exit=m.exit_rows,first_token_X_kill=m.dead_X_rows))
                    save(path,q);print('C108_NONADMITTED',target,warm,right['cycles']-middle['cycles'],flush=True)
                    observed.clear()
        q.update(passed=True,cases=32,seconds=round(time.monotonic()-started,3),
            exact_public_AXYP_SP_PC_native_live_RAM_SMC_stack_all8RAM_PPU_CHR=True,
            exact_normalized_ordered_IO_and_source_read_order=True,all_new_transient_maps_NMIoff_I1_low0_C4=True,
            common_preparation_and_private_X8E_first_token_kill=True,
            scope='Complete detached actual LoadIfNeeded calls, all16 tags cold/warm. Native menu state0 refuses both10/11. No actual Start, NMI/IRQ execution, faults/retries or installation qualification.',
            IO_projection='Only four precise C4 STA/STX5115 A108 entry/restore events are removed after validating actual before/after hardware/shadow/I/PPUCTRL/low/SP. Existing frozen A-window output-map projection remains exact; every other ordered I/O byte is compared.',
            pending='Admitted actual Start10/11 and full interrupt/cadence/visible/failure/public cleanup gates remain separate.')
        save(path,q)
    except BaseException as error:
        q.update(failure=repr(error)[:7000],traceback=traceback.format_exc()[-10000:],seconds=round(time.monotonic()-started,3));save(path,q);raise
    assert H(Path(C.__file__).read_bytes())==CANDIDATE_SOURCE and H(Path(V.__file__).read_bytes())==CONTROL_SOURCE
    assert H(Path(__file__).read_bytes())==q['source_SHA256']and installed.read_bytes()==raw
    print('C108_NONADMITTED_COMPLETE',CANDIDATE,q['seconds'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);run(ap.parse_args().output)
