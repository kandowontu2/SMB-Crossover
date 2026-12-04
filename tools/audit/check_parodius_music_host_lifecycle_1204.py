"""Natural initialization and compact host lifecycle of the frozen v4 image.

Real controller pause/resume is distinguished from declared area/event/owner
audio APIs. Every reached source frame is checked in original write order.
No ROM writer, emulator, new RAM or asynchronous DMC timing claim.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import traceback
from unittest.mock import patch

from py65.devices.mpu6502 import MPU
import compose_shared_parodius_music_v4_1204 as C
import check_shared_parodius_music_current_1204 as OldCheck

T=OldCheck.T;ROOT=C.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'
SMOKE=ROOT/'docs/qa/parodius-music-v4-source-smoke-1204.json'
SMOKE_SHA='154ff8586e48bcea71d749cb18d052edd5b55fb99bd2441b274e8763a0fc0943'
CANDIDATE='faa184547b3ada51d1209bb071a61f2a57ca872da1ecd81d3963d3b171018b5a'


def source_themes():
    out=[]
    for theme in C.Data.inputs()[0]['themes']:
        streams={r['kind']:OldCheck.P.decode(OldCheck.P.unlz(bytes.fromhex(r['data']),r['raw_bytes']))[0]
                 for r in theme['compiled_streams']}
        out.append((theme['name'],streams))
    assert [n for n,_ in out]==['OCTOPUS','TWINBEE','PENTAROU']
    return out


class Recorder:
    def __init__(self):
        self.symbols=C.Data.actual_program()[0]['symbols'];self.themes=source_themes()
        self.starts=[];self.ticks=0;self.position=0;self.hero=None;self.pending=None
        self.digest=sha256();self.status_callers={};self.maps=[];self.last=None
    def watch(self,c):
        m=c.memory;here=T.point(c);s=self.symbols;self.last=c
        if here[0]==0xab:
            if here[1]==s['OM23Start']:
                assert c.x<3
                self.hero=c.x;self.position=0
                self.starts.append(dict(hero=self.themes[c.x][0],selected=m[0x6002],variant=m[0x5fea],
                    AreaQueue=m[0x101],EventQueue=m[0x102],OperMode=m[0x771]))
            elif here[1]==s['OM23Tick']:
                assert self.pending is None and self.hero is not None
                self.pending=[]
            elif here[1]==s['OM23WriteApu']:
                assert self.pending is not None
                self.pending.append((0x4000+c.x,c.a))
            elif here[1]==0xf81e and self.pending is not None:
                name,rows=self.themes[self.hero];n=len(rows['intro'])
                expected=rows['intro'][self.position]if self.position<n else rows['loop'][(self.position-n)%len(rows['loop'])]
                assert self.pending==list(expected),('Host ordered source frame',name,self.position,self.pending,expected)
                for a,v in self.pending:self.digest.update(bytes((a&255,a>>8,v)))
                self.ticks+=1;self.position+=1;self.pending=None
            elif here[1]==0xed0a:
                ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
                key=(m.rawtags[1],m[0x145],ret)
                self.status_callers[key]=self.status_callers.get(key,0)+1
                assert key[0]==0x9d and ret==0xa574,('Reached new-ED caller outside proved phase',key)
        op=m[c.pc]
        if op==0x8d and m[(c.pc+1)&65535]==0x17 and m[(c.pc+2)&65535]==0x51:
            self.maps.append(dict(tag=here[0],PC=here[1],E_value=c.a,owner=m[0x6f37],
                NativeEnable=m[0x72e5],CombinedEnable=m[0x72e6],BassActive=m[0x7c0b],Cv3Priority=m[0x715d]))
    def result(self):
        assert self.pending is None
        return dict(starts=self.starts,ordered_source_frames=self.ticks,
            ordered_source_digest=self.digest.hexdigest(),frame_position=self.position,
            status_callers=[dict(hardware_A=k[0],logical_A=k[1],return_word=k[2],count=v)
                            for k,v in self.status_callers.items()],E_publications=self.maps)


class CPU(T.AuditCPU):
    recorder=None
    def step(self):
        if type(self).recorder:type(self).recorder.watch(self)
        m=self.memory
        if T.point(self)[0]==0x9d and 0xa920<=self.pc<0xa92d:
            # The inherited December2 checker treated this formerly empty
            # mixer tail as forbidden. Only the now-granted exact13B routine
            # is an exception; official-opcode and fetch/read traps remain.
            code=C.V3.program()['helpers']['images']['OM24_PAUSE_DAC_GATE']
            assert m.bundle['raw'][C.off(29,0xa920):C.off(29,0xa92d)]==code
            heads={row['pc']for row in C.V3.program()['helpers']['instructions']
                   if row['segment']=='OM24_PAUSE_DAC_GATE'}
            assert self.pc in heads
            op=m[self.pc];mode=self.disassemble[op][1]
            previous=m.audit_fetch
            m.audit_fetch=(self.pc,self.pc+T.SIZES.get(mode,1),T.point(self))
            try:return T.Strict.Strict.step(self)
            finally:m.audit_fetch=previous
        return super().step()


def state(m,r):
    return dict(owner=m[0x6f37],E=m.rawtags[3],selection=m[0x731e],
        status=m[0x7320],pause_event=m[0x6f3c],host_pause=m[0x777],
        native=m[0x72e5],combined=m[0x72e6],source_ticks=r.ticks,
        source_starts=len(r.starts),source_position=r.position)


def lifecycle(image,name):
    r=Recorder();CPU.recorder=r
    m=T.Q.P.start(image,name)
    natural=state(m,r)
    assert natural['owner']==0xf0 and natural['E']==0xab and r.starts and r.ticks
    assert r.starts[0]['AreaQueue']==1 and r.starts[0]['EventQueue']==0
    rows=[dict(phase='genuine_cold_menu_Start_without_queue_injection',state=natural)]
    for _ in range(3):T.B.main_step(m,0)
    before=r.ticks
    T.B.main_step(m,16)
    assert m[0x777]&1,('Controller pause not earned',name,m[0x777])
    pause_start=r.ticks;starts=len(r.starts)
    for _ in range(45):T.B.main_step(m,0)
    paused=state(m,r)
    assert r.ticks==pause_start and len(r.starts)==starts and paused['owner']==0xf0 and paused['E']==0xab
    rows.append(dict(phase='natural_Start_pause_and45released_updates',state=paused))
    T.B.main_step(m,16)
    assert not(m[0x777]&1),('Controller resume not earned',name,m[0x777])
    T.B.main_step(m,0)
    resumed=state(m,r)
    assert r.ticks==pause_start+1 and len(r.starts)==starts and resumed['E']==0xab
    rows.append(dict(phase='natural_Start_resume_next_source_frame',state=resumed))
    # Declared host area/event APIs; do not pretend these are played levels.
    for label,fields in(('unbound_water_area',dict(AreaMusicQueue=2,EventMusicQueue=0)),
                         ('reacquire_ground',dict(AreaMusicQueue=1,EventMusicQueue=0)),
                         ('death_event',dict(AreaMusicQueue=0,EventMusicQueue=1)),
                         ('reacquire_after_event',dict(AreaMusicQueue=1,EventMusicQueue=0))):
        T.N.put(m,**fields);T.normal_nmi(m);now=state(m,r)
        if label.startswith('reacquire'):assert now['owner']==0xf0 and now['E']==0xab
        else:assert now['owner']!=0xf0 and now['E']!=0xab
        rows.append(dict(phase=label,declared_audio_API=True,state=now))
    # A completed title publication ends owner eligibility before legacy audio.
    T.N.put(m,OperMode=0)
    T.normal_nmi(m);released=state(m,r)
    assert released['owner']!=0xf0 and released['E']==0xff
    rows.append(dict(phase='title_mode_audio_API_release',declared_audio_API=True,state=released))
    return dict(passed=True,name=name,phases=rows,source=r.result(),
        exact_normal_NMI_AXYP_SP_and_all33_SMC=True,
        no_hardware_DMC_fetch_or_public_all_input_theorem=True)


def init_graph(raw,image):
    # Exact current SoundTestReset calls. Every callee is a memory-only short
    # graph; no nested JSR/JMP/indirect transfer/ED status is hidden here.
    roots=(0xf036,0xf054,0xe74b,0xe84f);out=[]
    sizes=T.SIZES
    for root in roots:
        todo=[root];seen=set();writes=[]
        while todo:
            pc=todo.pop()
            if pc in seen:continue
            assert root<=pc<root+96,(hex(root),hex(pc))
            seen.add(pc);at=C.off(127,pc);op=raw[at];mn,mode=MPU.disassemble[op]
            assert mn not in('???','BRK','JSR','JMP','RTI')
            n=sizes.get(mode,1);code=raw[at:at+n]
            assert image[C.off(43,pc):C.off(43,pc)+n]==code
            if mn=='RTS':continue
            if mode=='rel':todo.append(pc+2+int.from_bytes(code[1:2],'little',signed=True))
            if mn in('STA','STX','STY')and mode=='abs':
                target=int.from_bytes(code[1:3],'little');writes.append(target)
                assert target not in(0x5117,0x4015,0x4010,0x4012,0x4013)
            todo.append(pc+n)
        out.append(dict(root=root,heads=len(seen),code_SHA256=H(b''.join(raw[C.off(127,p):C.off(127,p)+sizes.get(MPU.disassemble[raw[C.off(127,p)]][1],1)]for p in sorted(seen))),absolute_stores=writes))
    reset=raw[C.off(99,0xa4da):C.off(99,0xa58c)]
    assert reset==image[C.off(99,0xa4da):C.off(99,0xa58c)]
    assert reset[:5]==bytes.fromhex('a9008d1540')
    calls=[(0xa4da+i,int.from_bytes(reset[i+1:i+3],'little'))for i in range(len(reset)-2)if reset[i]==0x20]
    assert calls==[(0xa557,0xf036),(0xa55c,0xf054),(0xa55f,0xe74b),(0xa562,0xe84f)]
    return dict(passed=True,SoundTestReset_literal_SHA256=H(reset),exact_calls=calls,callee_graphs=out,
        all_four_actual_initializers_no_ED_status_no_DMC_start=True,
        STOP_precedes_work_E_retained_until_next_universal_release=True,
        no_claim_STOP_instantly_flushes_DMC_hardware_buffer=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--names',nargs='+',default=['PENTAROU','OCTOPUS','TWINBEE']);args=ap.parse_args()
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==CANDIDATE and C.inverse(image)==raw
    assert H(SMOKE.read_bytes())==SMOKE_SHA
    q=json.loads(args.output.read_bytes())if args.output.exists()else dict(passed=False,source_qualified=False,stages={})
    if 'failure'in q:
        q.setdefault('retained_failures',[]).append(dict(failure=q.pop('failure'),
            executed_source_SHA256=q.get('source_SHA256',{}),candidate_SHA256=q.get('candidate_SHA256')))
    q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,ROM_files=0,Mesen=False,
        smoke=dict(path=SMOKE.relative_to(ROOT).as_posix(),SHA256=SMOKE_SHA))
    q['init_graph']=init_graph(raw,image)
    q['source_SHA256']={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in
        (Path(__file__),Path(C.__file__),Path(C.V3.__file__),Path(C.V2.__file__),
         Path(C.Old.__file__),Path(T.__file__),Path(OldCheck.__file__))}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
            for name in args.names:
                assert name not in q['stages'],'Completed cohort must not be replayed'
                q['stages'][name]=lifecycle(image,name);save()
                print('PARODIUS_HOST_LIFECYCLE '+json.dumps(dict(name=name,passed=True)),flush=True)
        q['passed']=all(n in q['stages']for n in('PENTAROU','OCTOPUS','TWINBEE'))
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        if CPU.recorder:
            r=CPU.recorder;q['failure']['source']=dict(starts=r.starts,ticks=r.ticks,position=r.position,maps=r.maps)
            if r.last:q['failure']['CPU']=dict(PC=r.last.pc,SP=r.last.sp,tags=r.last.memory.rawtags)
        save();raise
    save();print('PARODIUS_HOST_LIFECYCLE_DONE '+json.dumps(dict(passed=q['passed'],source_qualified=False,
        receipt_SHA256=H(args.output.read_bytes()))),flush=True)


if __name__=='__main__':main()
