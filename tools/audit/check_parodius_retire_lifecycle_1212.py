"""Numeric cold/event/Vic/reacquire source check for the Parodius area host.

Uses genuine cold/menu/Start initialization and strict CurrentCPU. Later
queue/variant changes are explicit audio API fixtures, not gameplay claims.
"""
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_parodius_area_1212 as C
import check_mario_native_music_1211 as Flat
import check_parodius_retire_1212 as Ownership

ROOT,H,T,Core=C.ROOT,C.H,Flat.T,C.Core
OUT=ROOT/'build/parodius-retire-lifecycle-1212/receipt.json'


class Recorder:
    def __init__(self,image):
        self.p=C.program()['pa'];self.s=self.p['symbols'];self.image=image
        self.source=None;self.reference=None;self.pending=None
        self.calls=Counter();self.requests=[];self.intents=0;self.digest=sha256();self.owned_reads=Counter()
        self.heads={row['pc']for row in self.p['instructions']if row['bank']==43}
        self.fragments=[(Core.off(row['bank'],row['PC']),Core.off(row['bank'],row['PC'])+len(row['data']))for row in self.p['fragments']]
        self.old_helpers=((42,0xbcb9,0xbd8f),(51,0xb400,0xb54c),(103,0xb812,0xb958))
        self.NativeEntries={self.s['PcNative'+kind]:(kind,entry)for kind,entry in(('Reset',0xc542),('Request',0xc58d),('Play',0x80a2))}

    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        for bank,lo,hi in self.old_helpers:
            assert not(tag==bank|128 and lo<=pc<hi),('Retired old helper entered',tag,pc)
        if tag==0xab and 0xf641<=pc<0xfe11:
            assert pc in self.heads,('Old player or score page executed in E43',pc)
            if pc==self.s['OM23WriteApu']:
                assert m.rawtags[2]==0xaa and self.pending is not None
        if self.pending and(pc,c.sp)==self.pending['stop']:
            pending=self.pending
            assert pending['actual']==pending['expected'],('Original ordered source intents',pending['kind'],pending['actual'],pending['expected'])
            assert Core.projected(m)==Core.Qualified.source_projection(self.source),('All273 source bytes',pending['kind'])
            a,x,y,p=pending['entry']
            assert(c.a,c.x,c.y,c.p)==(a,x,y,p|0x30),('Public native API return ABI',pending['kind'])
            for at,value in pending['actual']:self.digest.update(bytes((at&255,value)))
            self.intents+=len(pending['actual']);self.calls[pending['kind']]+=1;self.pending=None
        if tag==0xaa and pc in self.NativeEntries:
            assert self.pending is None
            kind,entry=self.NativeEntries[pc]
            if kind=='Reset':
                original=Core.Native.O.SOURCE.read_bytes();assert H(original)==Core.Native.O.EXPECTED
                self.source=Core.Native.O.RomBus(original);self.reference=Core.Native.O.NesMPU(memory=self.source)
            assert self.reference is not None
            expected,_,_=Core.Native.O.call(self.reference,entry,c.a if kind=='Request'else 0)
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.pending=dict(kind=kind,stop=((ret+1)&65535,c.sp+2),expected=list(expected),actual=[],entry=(c.a,c.x,c.y,c.p))
            if kind=='Request':self.requests.append(c.a)
        if tag==0xab and pc==self.s['OM23WriteApu']:
            self.pending['actual'].append((0x4000+c.x,c.a))

    def data_read(self,m,address):
        current=getattr(m,'pa_read_context',None)
        if not current or not 0x8000<=address<=0xffff:return
        tag,pc,lo,hi=current
        if lo<=address<hi:return
        physical=m.rawtags[(address-0x8000)//8192]
        if not physical&128:return
        at=Core.off(physical&127,address)
        if not any(a<=at<b for a,b in self.fragments):return
        native=tag==0xaa and 0xc819<=pc<0xda4b
        writer=tag==0xab and pc in self.heads and Core.off(43,0xf641)<=at<Core.off(43,0xf6ce)
        assert native or writer,('New ownership read from retired physical stream area',tag,pc,physical,address)
        self.owned_reads[(tag,physical)]+=1

    def result(self):
        assert self.pending is None
        return dict(calls=dict(self.calls),requests=self.requests,original_ordered_APU_intents=self.intents,
            original_ordered_APU_SHA256=self.digest.hexdigest(),all273_source_bytes_each_call_exact=True,
            old_helper_or_old_player_fetches=0,unowned_new_score_or_core_data_reads=0,
            typed_read_counts=[dict(reader_tag=a,data_tag=b,reads=n)for(a,b),n in sorted(self.owned_reads.items())])


class CPU(Flat.CurrentCPU):
    recorder=None
    def step(self):
        r=type(self).recorder;m=self.memory
        if not isinstance(m,T.AuditBus):return super().step()
        tag,pc=T.point(self)
        if r:r.watch(self)
        if pc>=0x8000 and tag&128:opcode=m.bundle['raw'][Core.off(tag&127,pc)]
        else:opcode=list.__getitem__(m,pc)
        mode=self.disassemble[opcode][1];size=T.SIZES.get(mode,1)
        previous=getattr(m,'pa_read_context',None);fetch=m.audit_fetch
        m.pa_read_context=(tag,pc,pc,pc+size);m.audit_fetch=(pc,pc+size,(tag,pc))
        try:return super().step()
        finally:m.pa_read_context=previous;m.audit_fetch=fetch


def state(m):
    return dict(owner=T.N.get(m,'XgAudioCharacter'),Rg=T.N.get(m,'RgAudioCharacter'),
        E=m.rawtags[3],variant=T.N.get(m,'VvVariant'),selection=T.N.get(m,'XgAudioSelection'))


def run(image,name):
    r=Recorder(image);CPU.recorder=r;m=T.Q.P.start(image,name);cold=state(m)
    assert cold['owner']==0xf0 and cold['E']==0xab and cold['Rg']==18
    assert r.requests and r.requests[0]==C.TRACKS[C.NAMES.index(name)][0]
    assert r.calls['Play']>0
    rows=[]

    def tick(fields=None):
        if fields:T.N.put(m,**fields)
        before=r.calls['Play'];T.clear(m);T.normal_nmi(m)
        assert r.calls['Play']-before<=1,'One original play per complete NMI'
        assert r.pending is None
        return r.calls['Play']-before

    for role,bit,request in zip(C.ROLES,(1,2,4,8,16),C.TRACKS[C.NAMES.index(name)]):
        tick(dict(AreaMusicQueue=bit,EventMusicQueue=0));assert r.requests[-1]==request
        for _ in range(3):assert tick()==1
        assert state(m)['owner']==0xf0 and m.rawtags[3]==0xab
        rows.append(dict(kind='area_audio_API',queue=bit,request=request,plays=r.calls['Play']))
    # Every event-bit, intro, Star and Silence must leave native F0. A quiet
    # following queue keeps that legacy choice until a new valid area cue.
    for field,bit in [('EventMusicQueue',1<<i)for i in range(8)]+[('AreaMusicQueue',32),('AreaMusicQueue',64),('AreaMusicQueue',128)]:
        tick(dict(AreaMusicQueue=0,EventMusicQueue=0));before=r.calls['Play']
        tick({field:bit});assert state(m)['owner']!=0xf0 and m.rawtags[3]==0xff
        for _ in range(3):assert tick()==0
        assert r.calls['Play']==before
        rows.append(dict(kind='legacy_fallback',field=0 if field=='AreaMusicQueue'else 1,queue=bit,owner=state(m)['owner'],E=m.rawtags[3]))
        before_init=r.calls['Reset'];tick(dict(AreaMusicQueue=1,EventMusicQueue=0))
        assert r.calls['Reset']==before_init+1 and r.requests[-1]==C.TRACKS[C.NAMES.index(name)][0]
        assert state(m)['owner']==0xf0 and m.rawtags[3]==0xab
        assert tick()==1
    original_variant=T.N.get(m,'VvVariant');before=r.calls['Play']
    tick(dict(VvVariant=0,AreaMusicQueue=1,EventMusicQueue=0))
    assert state(m)['owner']==0xfe and m.rawtags[3]==0xff
    for _ in range(3):assert tick()==0
    assert r.calls['Play']==before
    rows.append(dict(kind='Vic_switch_audio_API',variant=0,owner=state(m)['owner'],E=m.rawtags[3]))
    before_init=r.calls['Reset'];tick(dict(VvVariant=original_variant,AreaMusicQueue=1,EventMusicQueue=0))
    assert r.calls['Reset']==before_init+1 and r.requests[-1]==C.TRACKS[C.NAMES.index(name)][0]
    for _ in range(4):assert tick()==1
    assert state(m)['owner']==0xf0 and m.rawtags[3]==0xab
    return dict(passed=True,hero=name,cold=cold,final=state(m),cases=rows,source=r.result(),
        natural_cold_menu_Start=True,injected_later_queue_and_variant_APIs=True,
        gameplay_or_controller_earned_Vic_switch_claim=False)


def main():
    before=Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,Downloads_writes=0,bindings=before,rows=[])
    if OUT.exists():
        previous=json.loads(OUT.read_text())
        q['prior_fixture_failures']=previous.get('prior_fixture_failures',[])
        if 'failure' in previous:q['prior_fixture_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),**previous['failure']))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=Core.ROM.read_bytes();assert H(raw)==C.PARENT
        image=C.compose(raw);assert C.inverse(image)==raw;q.update(parent_SHA256=H(raw),candidate_SHA256=H(image))
        original_get=T.AuditBus.__getitem__
        def get(bus,address):
            value=original_get(bus,address)
            if isinstance(address,int) and CPU.recorder:CPU.recorder.data_read(bus,address)
            return value
        with ExitStack() as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU))
            stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            stack.enter_context(patch.object(T.AuditBus,'__getitem__',get))
            for name in C.NAMES:
                q['rows'].append(run(image,name));save();print('PARODIUS_RETIRE_COLD '+name+' PASS',flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(passed=True,bindings_unchanged_at_end=True)
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        CPU.recorder=None;q['writer_stopped']=True;save();print('PARODIUS_RETIRE_COLD_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
