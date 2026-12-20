"""Passive actual Start/Main/NMI tuple census before the first SceneGate.

No frontend/ROM changes or Pump execution. Old foreign37 RAM1 is produced by
the actual foreign constructor, then retained through a public title return.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import deque
import argparse,json
from check_tmnt_render_oa import location
import study_jay_typed_nmi_bridge_v2_1215 as Bridge

C,Current,R,T,N=Bridge.C,Bridge.Current,Bridge.R,Bridge.T,Bridge.N
H=lambda b:sha256(b).hexdigest()


class AtFirstTask7(Exception):pass


def state(m):
    return dict(mode=N.get(m,'OperMode'),mode_task=N.get(m,'OperMode_Task'),task=N.get(m,'ScreenRoutineTask'),
        menu=N.get(m,'CrossoverMenuState'),selected=m[0x6002],variant=m[0x730b],NmiDisable=N.get(m,'NmiDisable'),job=m.ram[1][0x1fcb])


def identity_without_job(row):return row['mode']==1 and row['task']==7 and row['selected']==16 and row['variant']&96 in(32,64)


def displayed_name(m):
    # The ordinary NMI consumed the name packet during the release frame.
    # Read its actual2328 destination instead of the now-empty queue.
    return ''.join(str(v)if v<10 else chr(v+55)if v<36 else' 'if v==36 else f'<{v:02X}>'for v in m.vram[0x2328:0x2339]).strip()


def navigate(m,target,identities,raw):
    # Current menu tables have moved since the retained DBG. Discover edges
    # through the actual menu leaf on in-memory forks, then use real serial
    # controller Mains for the chosen route. No logical task/state is set.
    start=N.get(m,'CrossoverMenuIndex');wanted=identities[target]['slot'];queue=deque([(R.Fork.clone(m),[])]);seen={start}
    while queue:
        machine,path=queue.popleft();slot=N.get(machine,'CrossoverMenuIndex')
        if slot==wanted:break
        for pad in(8,4,2,1):
            fork=R.Fork.clone(machine);N.put(fork,NmiDisable=255)
            T.Q.P.O.UI.key(fork,pad);R.Probe.I.Hot.normal_nmi(fork)
            nxt=N.get(fork,'CrossoverMenuIndex')
            if nxt not in seen:seen.add(nxt);queue.append((fork,path+[pad]))
    else:raise AssertionError(('No menu route',target,start,wanted))
    for pad in path:
        T.B.main_step(m,pad,R.Probe.I.Hot.Main.Calls());T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
    for _ in range(16):
        if displayed_name(m)==target:break
        T.B.main_step(m,32,R.Probe.I.Hot.Main.Calls());T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
    else:raise AssertionError(('Actual alternate navigation',target,displayed_name(m),state(m)))
    assert N.get(m,'CrossoverMenuState')==2
    assert m[0x6002]==identities[target]['raw']
    assert all(m[check['address']]==check['value']for check in identities[target]['checks'])
    return dict(slot=wanted,directions=path,selected_name=displayed_name(m))


def title_ready(m):
    for frames in range(128):
        T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
        if(N.get(m,'OperMode'),N.get(m,'OperMode_Task'),N.get(m,'CrossoverMenuState'),N.get(m,'CrossoverTitleDrawn'),N.get(m,'DisableScreenFlag'))==(0,3,0,1,0):return frames+1
    raise AssertionError(('Actual title ready bound',state(m)))


def open_select(m):
    T.B.main_step(m,16,R.Probe.I.Hot.Main.Calls());T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
    for _ in range(16):
        if N.get(m,'CrossoverMenuState')==2 and N.get(m,'DisableScreenFlag')==0:return
        T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
    raise AssertionError(('Actual select open',state(m)))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--persist-docs',action='store_true');a=ap.parse_args()
    raw=Current.pending.Inputs.S.T.ROM.read_bytes();image,info=Bridge.current_frame(raw)
    bundle=T.W.Symbols.bundle();addresses={name:T.W.address(bundle,name)for name in('OperMode','OperMode_Task','ScreenRoutineTask','NmiDisable','NativeRareGameMenuRoutineCore::ChkContinue','GameLoop')}
    identities=R.Probe.I.Current.Cadence.Previous.roster(image)
    bill=[n for n in identities if 'BILL' in n and 'BILLY'not in n];assert len(bill)==1,bill
    foreign=[n for n,v in identities.items()if v['raw']==37];assert foreign
    names=(bill[0],'JAY MCCRAY','STEVE HERMANN');foreign_name=foreign[0]
    watch_addresses={addresses[n]:n for n in('OperMode','OperMode_Task','ScreenRoutineTask','NmiDisable')}
    old_bus,old_cpu=R.Bus,R.CPU
    class Bus(old_bus):
        def __init__(self,*args,**kw):
            self.admission_armed=False;self.admission_seq=0;self.admission_events=[];self.admission_nmis=[];self.admission_unsafe=[]
            self.admission_point=None;self.admission_opcode=None;self.admission_scene=None;self.admission_heads=0
            self.admission_first7=None;self.admission_fifth=False;self.admission_job_events=[]
            super().__init__(*args,**kw)
        def __setitem__(self,at,value):
            active=self.admission_armed and self.admission_scene is None and isinstance(at,int)and at in watch_addresses
            before=state(self)if active else None
            job_write=(self.admission_armed and self.admission_scene is not None and isinstance(at,int)and 0x8000<=at<0x10000 and self.rawtags[(at-0x8000)//8192]==1 and at&8191==0x1fcb)
            super().__setitem__(at,value)
            if active:
                self.admission_seq+=1
                row=dict(seq=self.admission_seq,write=watch_addresses[at],value=value,point=self.admission_point,opcode=self.admission_opcode,before=before,after=state(self))
                if at!=addresses['NmiDisable']or value in(0,255):self.admission_events.append(row)
            if job_write and len(self.admission_job_events)<8:
                self.admission_job_events.append(dict(point=self.admission_point,value=value,task=N.get(self,'ScreenRoutineTask'),fifth_page_verified=self.admission_fifth))
    class CPU(old_cpu):
        def step(self):
            m=self.memory
            if isinstance(m,Bus)and m.admission_armed:
                m.admission_point=T.point(self);m.admission_opcode=bytes(m[self.pc+i]for i in range(3)).hex()
                row=state(m)
                if m.admission_scene is None:m.admission_heads+=1
                if m.admission_scene is None and identity_without_job(row)and not row['NmiDisable']&128:
                    if len(m.admission_unsafe)<8:m.admission_unsafe.append(dict(point=m.admission_point,state=row))
                if m.admission_point==(0xec,info['frontend_labels']['SceneGate'])and row['mode']==1:
                    m.admission_scene=dict(point=m.admission_point,state=row,RAM1_SHA256=H(m.ram[1]))
                if m.admission_scene is not None and m.admission_point==(1,info['labels']['BootOrContinue'])and not m.admission_fifth:
                    assert bytes(m.ram[1][0x1c00:0x1d00])==info['header'][1024:1280]
                    m.admission_fifth=True
            return super().step()
    q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,source_SHA256=H(Path(__file__).read_bytes()),
        parent_SHA256=H(raw),frame_SHA256=H(image),symbols=addresses,foreign37_name=foreign_name,rows=[])
    q['source_dependencies']={str(Path(module.__file__).name):H(Path(module.__file__).read_bytes())for module in(Bridge,Current,Bridge.Screen,Current.compact)}
    q['mounted_header_template_SHA256']=H(info['header']);q['frontend_SHA256']=H(info['frontend_source'])
    q['actual_commit_contexts']=[dict(bank=bank,pc=pc,bytes=image[C.off(bank,pc):C.off(bank,pc)+length].hex())for bank,pc,length in((59,0xa216,5),(9,0xbc29,20),(126,0x87d2,29),(127,0xe410,12))]
    assert q['actual_commit_contexts'][0]['bytes']=='a2b18e3f07'
    q['staging_sequence']=[177,88,0]
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{};outer['Jay_Start_admission_1215']=q
    def save():
        a.output.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();normal=R.Probe.I.Hot.normal_nmi
    def nmi(machine):
        if machine.admission_armed:
            row=state(machine);row['counterfactual_stale_job1_admits']=identity_without_job(row)
            if machine.admission_scene is None:machine.admission_nmis.append(row)
            elif row['mode']==1 and row['task']==7:
                row.update(RAM1_header_hex=bytes(machine.ram[1][0x1fe0:0x1ff0]).hex(),
                    all_three_headers=[bytes(machine.ram[b][0x1fe0:0x1ff0]).hex()for b in(1,2,3)],
                    RAM1_kernel_prefix_hex=bytes(machine.ram[1][0x1800:0x1836]).hex(),
                    RAM1_kernel_SHA256=H(machine.ram[1][0x1800:0x1d00]),
                    original54byte_boot_prefix_matches=bytes(machine.ram[1][0x1800:0x1836])==info['header'][:54],
                    fifth_page_independently_readback_verified=machine.admission_fifth,
                    typed_gate_with_actual_job=identity_without_job(row)and row['job']==1)
                machine.admission_first7=row;machine.admission_armed=False;raise AtFirstTask7
        return normal(machine)
    with T.context(),patch.object(R,'Bus',Bus),patch.object(R,'CPU',CPU),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',nmi):
        # Ordinary actual title reconstruction yields its genuine ScreenTask.
        clean=R.full_menu(image,0);N.put(clean,NmiDisable=255);T.Q.P.O.UI.key(clean,64);title_ready(clean)
        print('START_ADMISSION_TITLE',state(clean),foreign_name,flush=True)
        foreign_seed=T.Q.P.start(image,foreign_name)
        foreign_bank=bytes(foreign_seed.ram[1]);q['foreign37_stage_RAM1_SHA256']=H(foreign_bank)
        q['foreign37_stage_job']=foreign_seed.ram[1][0x1fcb]
        N.invoke(foreign_seed,'NativeRareRunGameOverCore::TerminateGame');title_ready(foreign_seed)
        q['foreign37_title_RAM1_SHA256']=H(foreign_seed.ram[1]);save()
        for history,seed in(('clean_title',clean),('old_foreign37',foreign_seed)):
            for name in names:
                m=R.Fork.clone(seed);m.admission_armed=False
                open_select(m);navigation=navigate(m,name,identities,image)
                initial=state(m);ram_before=H(m.ram[1])
                m.admission_seq=0;m.admission_events=[];m.admission_nmis=[];m.admission_unsafe=[];m.admission_scene=None;m.admission_heads=0
                m.admission_first7=None;m.admission_fifth=False;m.admission_job_events=[]
                m.admission_armed=True
                try:
                    T.B.main_step(m,16,R.Probe.I.Hot.Main.Calls())
                    for _ in range(80):T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
                except AtFirstTask7:pass
                assert m.admission_scene is not None,('No actual SceneGate',name,history,state(m))
                assert m.admission_first7 is not None,('No first actual Task7',name,history,state(m))
                publications=[r for r in m.admission_events if r['write']=='OperMode'and r['value']==1]
                assert len(publications)==1,(name,history,publications)
                mode1_nmis=[r for r in m.admission_nmis if r['mode']==1]
                assert mode1_nmis
                reset_writes=[r for r in m.admission_events if r['write']=='ScreenRoutineTask']
                row=dict(name=name,history=history,navigation=navigation,before_Start=initial,RAM1_before_Start_SHA256=ram_before,
                    mode1_publication=publications[0],task_writes=reset_writes,normal_NMI_tuples=m.admission_nmis,
                    first_Mode1_NMI=mode1_nmis[0],SceneGate_before_first_instruction=m.admission_scene,
                    first_Task7_NMI=m.admission_first7,job_publications_after_SceneGate=m.admission_job_events,
                    all_reached_instruction_heads=m.admission_heads,unsafe_normal_admission_heads=m.admission_unsafe,
                    Task_at_Mode1_commit=publications[0]['after']['task'],Task_at_first_Mode1_NMI=mode1_nmis[0]['task'],
                    actual_Task_reset_before_Mode1=any(r['value']==0 and r['seq']<publications[0]['seq']for r in reset_writes),
                    source_instruction_bindings=[])
                for event in [publications[0],*reset_writes]:
                    tag,pc=event['point'];assert tag&128
                    actual=image[C.off(tag&127,pc):C.off(tag&127,pc)+3].hex()
                    assert actual==event['opcode']
                    row['source_instruction_bindings'].append(dict(point=event['point'],bytes=actual,write=event['write']))
                assert not row['unsafe_normal_admission_heads']
                assert not any(r['counterfactual_stale_job1_admits']for r in m.admission_nmis)
                assert all(r['task'] in(177,88,0)for r in mode1_nmis)
                if name in('JAY MCCRAY','STEVE HERMANN'):
                    assert row['first_Task7_NMI']['job']==1 and row['first_Task7_NMI']['original54byte_boot_prefix_matches']and row['first_Task7_NMI']['fifth_page_independently_readback_verified']
                q['rows'].append(row);save()
                print('START_ADMISSION',history,name,row['Task_at_Mode1_commit'],row['Task_at_first_Mode1_NMI'],row['actual_Task_reset_before_Mode1'],flush=True)
    q['passed']=True
    q['scope']='Passive actual serial-controller Main Start from native Task14 title/select through first Task7 NMI. Actual B1 staging marker precedes Mode1 publication; normal NMIs see B1,58,0 before SceneGate, never7. Actual foreign37 RAM1 retained through public TerminateGame/title (not controller-earned GameOver). No task/frame/job fabrication. Before SceneGate every reached head and normal NMI excludes even hypothetical stalejob1; first real Task7 records header state and verified mounted code for actualjob1.'
    save()
    if a.persist_docs:(C.ROOT/'docs/qa/jay-start-admission-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
