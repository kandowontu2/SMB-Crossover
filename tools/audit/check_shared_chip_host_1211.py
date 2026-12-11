"""Actual source-mapped Chip host/mixer qualification; one aggregate only."""
import argparse
from collections import Counter, deque
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_shared_chip_host_1211 as C

T=C.Old.T
ROOT=C.ROOT
OUT=ROOT/'build/chip-music-host-1211/receipt.json'


class Recorder:
    def __init__(self):
        p=C.program(); self.s=p['host']['symbols']; self.core=p['core']['symbols']
        plan=json.loads((ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['chip']
        self.source=ROOT/plan['source']; raw=self.source.read_bytes()
        assert C.H(raw)==C.Old.Chip.Core.SOURCE_SHA
        self.original=C.Old.Chip.Core.OriginalBus(raw,0x8000)
        self.cpu=C.Old.Chip.Core.NesMPU(memory=self.original)
        self.pending=None; self.calls=0; self.starts=[]; self.writes=0
        self.digest=sha256(); self.recent=deque(maxlen=16); self.minimum=255
        self.heads=Counter(); self.last=None
        self.borrow=None; self.acquires=0; self.callback=None; self.callback_cases=0
    def watch(self,c):
        self.last=c; here=T.point(c); m=c.memory
        self.minimum=min(self.minimum,c.sp)
        self.recent.append((*here,c.sp,c.a,c.x,c.y,c.p))
        if self.callback and (c.pc,c.sp)==self.callback['stop']:
            row=self.callback
            assert (c.a,c.x,c.y,c.p&0xcf)==row['registers'],('Actual callback physical AXYP',row,(*here,c.a,c.x,c.y,c.p))
            self.callback=None;self.callback_cases+=1
        if here[0]!=0xe5:return
        self.heads[c.pc]+=1
        if c.pc==self.s['Ch24Acquire']:
            self.original=C.Old.Chip.Core.OriginalBus(self.source.read_bytes(),0x8000)
            self.cpu=C.Old.Chip.Core.NesMPU(memory=self.original)
            self.acquires+=1
        if c.pc==self.s['Ch24Borrow'] and c.x==5:
            self.borrow=T.peek(m,0xe3,0xe9)
        if c.pc==self.s['Ch24Queues'] and self.borrow is not None:
            assert T.peek(m,0xe3,0xe9)==self.borrow,'All six borrowed audio ZP restored'
            self.borrow=None
        if c.pc in (self.core['Ch23PAF99'],self.core['Ch23P8000']):
            assert self.pending is None
            init=c.pc==self.core['Ch23PAF99']
            if init:
                # Acquisition clears the original numeric state, before the
                # real original init. Track changes preserve original state.
                if not self.starts:
                    self.original[0xc0:0xd9]=bytes(25)
                    self.original[0x700:0x780]=bytes(128)
                self.starts.append(c.a+1)
            expected,_=C.Old.Chip.Core.call(self.cpu,0xaf99 if init else 0x8000,
                                          a=c.a,x=c.x,y=c.y,p=c.p)
            self.pending=dict(expected=expected['events'],actual=[],init=init)
        elif c.pc==self.s['Ch24Release']:
            assert self.pending is not None
            row=self.pending
            assert row['actual']==row['expected'],('Actual callbacks/original ordered APU',self.calls,row)
            assert T.peek(m,0x7400,0x7480)==bytes(self.original[0x700:0x780]),('Original numeric RAM',self.calls)
            assert T.peek(m,0x7480,0x7499)==bytes(self.original[0xc0:0xd9]),('Original numeric ZP',self.calls)
            assert all(not(a==0x4015 and v&16) for a,v in row['actual'])
            for a,v in row['actual']:self.digest.update(bytes((a&255,a>>8,v)))
            self.calls+=1; self.writes+=len(row['actual']); self.pending=None
        else:
            callbacks={'Ch24Status':0x4015,'Ch24Store00Y':0x4000+c.y,
                       'Ch24Store01':0x4001,'Ch24Store05':0x4005}
            for name,address in callbacks.items():
                if c.pc==self.s[name]:
                    assert self.callback is None
                    ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
                    self.callback=dict(stop=((ret+1)&65535,c.sp+2),
                        registers=(c.a,c.x,c.y,c.p&0xcf),entry=c.pc)
                    if self.pending is not None:self.pending['actual'].append((address,c.a))
    def result(self):
        assert self.pending is None
        return dict(original_calls=self.calls,original_starts=self.starts,
            ordered_APU_writes=self.writes,ordered_digest=self.digest.hexdigest(),
            original_numeric_state_exact=True,driver_heads=len(self.heads),minimum_SP=self.minimum,
            acquisitions=self.acquires,actual_callbacks_AXYP_preserved=self.callback_cases,
            six_borrowed_ZP_restored_each_call=self.borrow is None)


class CPU(T.AuditCPU):
    recorder=None
    def step(self):
        if type(self).recorder:type(self).recorder.watch(self)
        m=self.memory
        if T.point(self)[0]==0x9d and 0xa920<=self.pc<0xa92d:
            # The December2 checker predates the delivered Parodius pause
            # DAC guard. Admit only its exact current13B official heads.
            assert m.bundle['raw'][C.off(29,0xa920):C.off(29,0xa92d)]==bytes.fromhex('08ae376fe0f0f0038d11402860')
            assert self.pc in (0xa920,0xa921,0xa924,0xa926,0xa928,0xa92b,0xa92c)
            mode=self.disassemble[m[self.pc]][1];old=m.audit_fetch
            m.audit_fetch=(self.pc,self.pc+T.SIZES.get(mode,1),T.point(self))
            try:return T.Strict.Strict.step(self)
            finally:m.audit_fetch=old
        if T.point(self)[0]==0xe5 and 0xd1b0<=self.pc<0xdc24:
            m=self.memory; op,mode=self.disassemble[m[self.pc]]
            if op in ('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR') and mode!='acc':
                lo=m[self.pc+1]
                if mode in ('zpg','zpx','zpy'):at=(lo+(self.x if mode=='zpx' else self.y if mode=='zpy' else 0))&255
                elif mode in ('abs','abx','aby'):
                    at=(lo+256*m[self.pc+2]+(self.x if mode=='abx' else self.y if mode=='aby' else 0))&65535
                elif mode=='iny':at=(m[lo]+256*m[(lo+1)&255]+self.y)&65535
                elif mode=='inx':
                    ptr=(lo+self.x)&255;at=m[ptr]+256*m[(ptr+1)&255]
                else:raise AssertionError(('Unexpected original store mode',self.pc,op,mode))
                assert 0x7400<=at<0x74a4 or 0xe3<=at<0xe9,('Original driver unowned write',hex(self.pc),hex(at))
        return super().step()


def host_call(m):
    """Declared audio-consumer-only host call after genuine acquisition."""
    m.raw_page(1,0xe4);m.raw_page(2,0xe5)
    T.N.put(m,CurrentBankC=0xe5)
    c=CPU(memory=m,pc=C.program()['host']['symbols']['Ch24Host'])
    c.a,c.x,c.y,c.p,c.sp=0xa7,53,91,0x31,224;c.stPushWord(0x5aff)
    T.execute(c,(0x5b00,224),bound=200000)
    return c.processorCycles


def snapshot(m,r):
    return dict(owner=T.N.get(m,'XgAudioCharacter'),secondary=T.N.get(m,'RgAudioCharacter'),
        song=T.N.get(m,'RgAudioSong'),request=T.N.get(m,'RgAudioRequest'),
        silence=T.N.get(m,'RgAudioSilenced'),enable=T.N.get(m,'GuestNativeEnable'),
        calls=r.calls,starts=len(r.starts),acquires=r.acquires)


def smoke(image,name,extended=False):
    r=Recorder(); CPU.recorder=r
    m=T.Q.P.start(image,name)
    assert T.N.get(m,'XgAudioCharacter')==0xf1 and T.N.get(m,'RgAudioCharacter')==14
    assert r.calls and r.starts[0]==2
    for _ in range(3):T.B.main_step(m,0)
    rows=[]
    if extended:
        # Real Start edges pause and resume gameplay. NMI end registers and
        # all33 SMC bytes are checked by the established normal_nmi runner.
        T.B.main_step(m,16)
        assert T.N.get(m,'GamePauseStatus')&1
        before=r.calls;work=T.peek(m,0x7400,0x74aa)
        for _ in range(45):T.B.main_step(m,0)
        assert r.calls==before and T.peek(m,0x7400,0x74aa)==work
        rows.append(dict(phase='natural_Start_pause45updates',state=snapshot(m,r)))
        T.B.main_step(m,16);T.B.main_step(m,0)
        assert not(T.N.get(m,'GamePauseStatus')&1) and r.calls>before
        rows.append(dict(phase='natural_Start_resume',state=snapshot(m,r)))
        # Legal one-hot queues are the established area/event audio API.
        # Pending cues survive a paused update, and event wins over area.
        T.N.put(m,GamePauseStatus=1,AreaMusicQueue=2,EventMusicQueue=0)
        before=r.calls;host_call(m)
        assert r.calls==before and T.N.get(m,'RgAudioRequest')==4
        T.N.put(m,AreaMusicQueue=4,EventMusicQueue=1);host_call(m)
        assert r.calls==before and T.N.get(m,'RgAudioRequest')==15
        T.N.put(m,GamePauseStatus=0);host_call(m)
        assert r.starts[-1]==15 and r.calls==before+1
        rows.append(dict(phase='paused_cues_event_priority_resume',state=snapshot(m,r)))
        T.N.put(m,AreaMusicQueue=128,EventMusicQueue=0);before=r.calls;host_call(m)
        assert r.calls==before and T.N.get(m,'RgAudioSilenced')==1
        for _ in range(4):host_call(m)
        assert r.calls==before
        T.N.put(m,AreaMusicQueue=1);host_call(m)
        assert r.starts[-1]==2
        rows.append(dict(phase='silence_holds_then_area_restarts',state=snapshot(m,r)))
        # Every declared original role is exercised through actual host and
        # real fixed mixer callbacks, preserving borrowed ZP each update.
        costs=[]
        for field,table in (('AreaMusicQueue',[2,4,5,8,12,13,14]),
                            ('EventMusicQueue',[15,16,11,11,11,11,10])):
            for index,track in enumerate(table):
                fields=dict(AreaMusicQueue=0,EventMusicQueue=0);fields[field]=1<<index
                T.N.put(m,**fields)
                host_call(m);assert r.starts[-1]==track
                for _ in range(128):costs.append(host_call(m))
        rows.append(dict(phase='all7area_and7event_roles_128plays_each',state=snapshot(m,r),
                         mean_host_cycles=sum(costs)/len(costs),peak_host_cycles=max(costs)))
        # The secondary owner is essential: native roster owners may update
        # Rg song state while leaving the history owner tag unchanged.
        T.N.put(m,RgAudioCharacter=3,RgAudioSong=99,RgAudioRequest=0)
        before=r.acquires;host_call(m)
        assert r.acquires==before+1 and r.starts[-1]==2
        T.N.put(m,XgAudioCharacter=0xfc,RgAudioCharacter=14)
        before=r.acquires;host_call(m)
        assert r.acquires==before+1 and r.starts[-1]==2
        rows.append(dict(phase='both_owner_mismatch_apis_force_fresh_acquire',state=snapshot(m,r)))
        T.N.put(m,OperMode=0);before=r.calls;work=T.peek(m,0x7400,0x74aa)
        host_call(m)
        assert r.calls==before and T.peek(m,0x7400,0x74aa)==work
        assert T.N.get(m,'GuestNativeEnable')==0
        rows.append(dict(phase='title_audio_API_mutes_without_driver_advance',state=snapshot(m,r)))
    return dict(passed=True,name=name,source=r.result(),phases=rows,
                genuine_cold_menu_Start=True,mode=T.N.get(m,'OperMode'))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--stage',choices=('smoke','all'),default='smoke')
    args=ap.parse_args()
    raw=C.Old.parent(); image=C.compose(raw)
    previous=json.loads(args.output.read_bytes()) if args.output.exists() else {}
    retained=list(previous.get('retained_failures',[]))
    if 'failure' in previous:retained.append(dict(failure=previous['failure'],bindings=previous.get('bindings',{})))
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,retained_failures=retained,
           construction=C.describe(raw),stages={})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():
        q['bindings']={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())
            for p in (__file__,C.__file__,C.Old.__file__,C.Old.Current.__file__,T.__file__,
                      C.Old.Chip.__file__,C.Old.Chip.Core.__file__)}
        args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save();print('CHIP_CONSTRUCTION '+json.dumps(q['construction']),flush=True)
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            for name in ('CHIP','DALE'):
                q['stages'][name]=smoke(image,name,args.stage=='all');save()
                print('CHIP_HOST '+json.dumps(q['stages'][name]),flush=True)
        q['passed']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        if CPU.recorder:q['failure']['recent']=list(CPU.recorder.recent)
        save();raise
    save();print('CHIP_HOST_DONE '+C.H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
