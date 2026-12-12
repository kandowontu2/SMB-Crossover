"""Current NG host + safe swapped score layout + installed FF transport.

All construction and source fixtures stay in memory. No ROM/emulator writer.
"""
from collections import Counter
from functools import lru_cache
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
import json
import traceback

import component_ryu_host_current_1212 as Host
import compose_ryu_layout_1212 as Layout
import compose_ff_transport_1212 as Transport
import check_mario_native_music_1211 as Flat
import check_ryu_joint_host_1211 as Original

ROOT,H,off,ROM=Host.ROOT,Host.H,Host.off,Transport.ROM
PARENT=Layout.PARENT
OUT=ROOT/'build/ryu-current-1212/receipt.json'
T,N,B=Flat.T,Flat.N,Original.B


def row(raw,bank,pc,value,role):
    at=off(bank,pc);return dict(bank=bank,PC=pc,offset=at,before=bytes(raw[at:at+len(value)]),after=bytes(value),role=role)


@lru_cache(None)
def program():return Host.program()


def host_rows(raw):
    assert H(raw)==PARENT
    p=program();s=p['symbols'];rows=[]
    a={k:bytearray(b'\xea'*cap)for k,(pc,cap)in Host.SLOTS.items()}
    for key,blob in p['a']['images'].items():
        pc=p['host_slots'][key][0]
        target=next(k for k,(start,cap)in Host.SLOTS.items()if start<=pc and pc+len(blob)<=start+cap)
        start=Host.SLOTS[target][0];a[target][pc-start:pc-start+len(blob)]=blob
    for key,blob in a.items():rows.append(row(raw,102,Host.SLOTS[key][0],blob,key))
    gate='''
.segment "RY_RESIDENT"
lda SelectedCharacter
cmp #6
beq RyResidentNative
cmp #12
beq RyResidentNative
cmp #18
beq RyResidentNative
jmp RyGate19
RyResidentNative:
lda #$e6
jmp RyGateMap
.segment "RY_GATE_19"
RyGate19:
cmp #19
beq RyGateNative
jmp RyGate10
.segment "RY_GATE_10"
RyGate10:
cmp #10
beq RyGateNative
jmp $99fe
.segment "RY_GATE_NATIVE"
RyGateNative:
lda #$e6
jmp RyGateMap
.segment "RY_GATE_MAP"
RyGateMap:
sta $5115
jmp JPaPre
'''
    slots={'RY_RESIDENT':(0xdfe8,23),'RY_GATE_19':(0xc8f1,7),'RY_GATE_10':(0xc9aa,7),
           'RY_GATE_NATIVE':(0xc94b,7),'RY_GATE_MAP':(0xc01c,7)}
    g=Host.Joint.Kirby.V1.assemble(Host.Joint.declarations(s)+gate,slots)
    for k,(pc,cap)in slots.items():rows.append(row(raw,38,pc,bytes(g['images'][k]).ljust(cap,b'\xea'),k))
    rows.append(row(raw,55,0xcf14,p['wrapper']['images']['RY_WRAPPER'],'NG clear/track/latePlay wrapper'))
    for key,pc in(('RY_BRIDGE',0xfd52),('RY_MUX',0xfd66)):
        rows.append(row(raw,110,pc,p['bridge']['images'][key],key))
    rows.append(row(raw,110,0xfc81,p['status']['images']['RY_STATUS_RETURN'],'NG Av status return'))
    assert raw[off(110,0xed1a):off(110,0xed1a)+11]==bytes.fromhex('688d4501a99d8d15516860')
    rows.append(row(raw,110,0xed1a,b'\x4c'+s['RyStatusReturn'].to_bytes(2,'little')+b'\xea'*8,'E110 status footer'))
    return tuple(rows)


def records(raw):
    p=program();rows=tuple(sorted((*Layout.plan(raw,p['ry']),*host_rows(raw),*Transport.plan(raw)),key=lambda r:r['offset']))
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return rows


def compose(raw):
    assert H(raw)==PARENT
    image=Layout.apply(raw,records(raw))
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    return image


def inverse(image):
    # Restore host bytes independently, then let the layout's authenticated
    # source journal recover its old records and descriptors.
    v=bytearray(image);p=program();base=Host.Current.Fast.program()
    def put(bank,pc,data):v[off(bank,pc):off(bank,pc)+len(data)]=data
    for k,(pc,cap)in Host.SLOTS.items():put(102,pc,bytes(base['a']['images'][k]).ljust(cap,b'\xea'))
    for key,pc,cap in(('TN_RESIDENT',0xdfe8,23),('TN_GATE_OTHER',0xc8f1,7),
            ('TN_GATE_19',0xc94b,7),('TN_GATE_RELAY',0xc9aa,7)):
        put(38,pc,bytes(base['gate']['images'][key]).ljust(cap,b'\xea'))
    put(38,0xc01c,Host.Joint.selectors()[28:35])
    put(55,0xcf14,Layout.packed_before(off(55,0xcf14),len(p['wrapper']['images']['RY_WRAPPER'])))
    for pc,n in((0xfc81,len(p['status']['images']['RY_STATUS_RETURN'])),(0xfd52,20),(0xfd66,10)):
        put(110,pc,image[off(127,pc):off(127,pc)+n])
    put(110,0xed1a,bytes.fromhex('688d4501a99d8d15516860'))
    v=bytearray(Transport.apply(v,Transport.program()['records'],True))
    raw=Layout.apply(v,Layout._rows(v,p['ry']),True)
    if H(raw)!=PARENT:
        expected=Layout.parent()
        differences=[(i-16)//8192 for i,(a,b)in enumerate(zip(raw,expected))if a!=b]
        details=[[(i-16)//8192,hex(0xa000+((i-16)&8191)),a,b]for i,(a,b)in enumerate(zip(raw,expected))if a!=b][:20]
        raise AssertionError(('Source inverse differences',dict(Counter(differences)),details))
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    if H(raw)==PARENT:return raw
    try:return Transport.inverse(raw)
    except AssertionError:return inverse(raw)


class CPU(Flat.CurrentCPU):
    recorder=None
    def step(self):
        if isinstance(self.memory,T.AuditBus)and type(self).recorder:type(self).recorder.watch(self)
        return super().step()


class Recorder:
    def __init__(self,p):
        self.p=p;self.s=p['symbols'];self.ry=p['ry'];self.rs=self.ry['symbols'];_,self.raw,_=B.source()
        self.pending=None;self.read_return=None;self.reference=None;self.inits=[];self.plays=0;self.intents=0;self.reads=0
        self.apu={self.rs['RyApu%04X'%pc]:(op,at,mode)for pc,op,at,mode in self.ry['APU_sites']}
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.read_return and(pc,c.sp)==self.read_return:
            self.pending['inputs'].append(c.a);self.read_return=None
        if tag!=0xb7:return
        if pc in(self.rs['RyNativeInit'],self.rs['RyNativePlay']):
            assert self.pending is None and(c.x,c.y)==(0,0)
            init=pc==self.rs['RyNativeInit']
            if init:
                assert T.peek(m,0x7400,0x7414)==bytes(20)and T.peek(m,0x7600,0x7700)==bytes(256)
                self.reference=Original.Source(self.raw);self.inits.append(c.a)
            else:assert self.reference is not None;self.plays+=1
            self.pending=dict(init=init,a=c.a,p=c.p,events=[],inputs=[])
        if pc in self.apu:
            assert self.pending is not None
            op,at,mode=self.apu[pc]
            if op=='LDA':self.read_return=(pc+3,c.sp)
            else:self.pending['events'].append((at+(c.x if mode=='abx'else c.y if mode=='aby'else 0),c.x if op=='STX'else c.a))
        if pc==self.rs['JRyCoreReturn']:
            b=self.pending;assert b is not None and self.read_return is None
            self.reference.inputs=b['inputs'];self.reference.consumed=0
            ref,_,_,_=B.invoke(self.reference,self.ry,0xbfe0 if b['init']else 0x8000,b['a'],b['p'])
            assert self.reference.consumed==len(b['inputs'])and b['events']==self.reference.events
            assert T.peek(m,0x7400,0x740e)+T.peek(m,0x7600,0x7700)==B.projection(self.reference)
            assert(c.a,c.x,c.y,c.p&0xcf)==(ref.a,ref.x,ref.y,ref.p&0xcf)
            assert m.rawtags[0]==0xfe and m.rawtags[1]==0xb5
            self.intents+=len(b['events']);self.reads+=len(b['inputs']);self.pending=None
    def result(self):
        assert self.pending is self.read_return is None
        return dict(Init=len(self.inits),Play=self.plays,requests=list(self.inits),ordered_intents=self.intents,
            actual4015_inputs=self.reads,source270_AXYP_and_ordered_APU_exact=True)


def lifecycle(image,name):
    r=Recorder(program());CPU.recorder=r;m=T.Q.P.start(image,name)
    def tick(fields=None):
        if fields:N.put(m,**fields)
        T.clear(m);T.normal_nmi(m);assert r.pending is None
        assert N.get(m,'XgAudioCharacter')==0xf9 and N.get(m,'RgAudioCharacter')==10
    assert m.rawtags[3]==0xee
    for bit in range(7):
        before=len(r.inits);tick(dict(AreaMusicQueue=1<<bit,EventMusicQueue=0))
        if bit==6:
            assert len(r.inits)==before and not N.get(m,'GuestNativeEnable')and not N.get(m,'GuestCombinedEnable')
        else:assert len(r.inits)==before+1
        for _ in range(3):tick()
    tick(dict(AreaMusicQueue=1,EventMusicQueue=0))
    effects=[]
    for request in(8,9,10,11,12,23,24):
        tick(dict(AvAudioRequest=request))
        for frames in range(256):
            tick()
            if not N.get(m,'AvAudioId')and not N.get(m,'AvAudioOldMask'):break
        else:raise AssertionError(('Effect release',request))
        effects.append([request,frames+2])
    for pause in(1,1,0):tick(dict(GamePauseStatus=pause))
    return dict(passed=True,name=name,genuine_cold_menu_Start=True,effects=effects,source=r.result())


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=0,Downloads_writes=0,rows=[])
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_failures']=old.get('prior_failures',[])
        if old.get('failure'):q['prior_failures'].append(old['failure'])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=parent();p=program();image=compose(raw);assert inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),inverse_exact=True,
            wrapper_bytes=len(p['wrapper']['images']['RY_WRAPPER']),return_bytes=len(p['status']['images']['RY_STATUS_RETURN']),
            host_entries={k:p['symbols'][k]for k in('JEntry','JPre','JUniversal','JStatus','JPaPre')},
            records=[dict(bank=r['bank'],PC=r['PC'],bytes=len(r['after']),role=r['role'])for r in records(raw)])
        save();print('RYU_CURRENT_CANDIDATE '+H(image),flush=True)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(N,'NesMPU',CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            for name in('RYU HAYABUSA','THOMAS'):
                q['running']=name;save();q['rows'].append(lifecycle(image,name));save()
        q['bindings']={Path(x).relative_to(ROOT).as_posix():H(Path(x).read_bytes())for x in(__file__,Host.__file__,Layout.__file__,Host.Native.__file__,Transport.__file__)}
        q.pop('running',None);q['passed']=True
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:CPU.recorder=None;q['writer_stopped']=True;save();print('RYU_CURRENT_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
