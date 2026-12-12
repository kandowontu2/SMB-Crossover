"""TMNT original drum-parser graph, full16songs and exact DMC source cases.

No frame replay or full-RAM recurrence: finite cursor/call/loop/counter nodes
are checked against the original parser one command/note transition at time.
"""
from collections import Counter
from pathlib import Path
import json
import traceback

import relocate_tmnt_original_music_1211 as T

ROOT,H=T.ROOT,T.H
OUT=ROOT/'build/tmnt-dmc-closure-1211/receipt.json'
SOURCE_SHA='0e041df40d71afb9524888304cce7df8596eab9b96c5e8eda57d17e6b1afba6d'
RECEIPT_SHA='c40af77fc4d9875ca09a5464f468e95ea4ae925d981b14b3c36cca5a53e057d3'


def word(data,at):return data[at-0x8000]|data[at-0x8000+1]<<8


def roots(data,raw):
    result=[]
    for song in range(1,raw[6]+1):
        request=data[0x4018+song-1];header=0x918b+3*request;count=1+((data[header-0x8000]>>3)&3)
        rows=[]
        for i in range(count):
            at=header+3*i;channel=data[at-0x8000]&7;pointer=word(data,at+1)
            assert channel<=5 and 0x8000<=pointer<0xc118
            rows.append(dict(channel=channel,pointer=pointer,first=data[pointer-0x8000]))
        assert len([r for r in rows if r['channel']==3])==1
        assert next(r for r in rows if r['channel']==3)['first']>=0x30
        result.append(dict(song=song,request=request,header=header,channels=rows))
    return result


def transition(data,state):
    pc,ret,loop,counter=state;op=data[pc-0x8000];high=op>>4;events=[]
    if high==13:return(pc+1,ret,loop,counter),events
    if high==15:
        sub=op&15
        if sub==11:return(pc+1,ret,pc+1,counter),events
        if sub==13:return(word(data,pc+1),pc+3,loop,counter),events
        if sub==14:
            count=data[pc+1-0x8000];counter=(counter+1)&255
            if counter==count:return(pc+2,ret,loop,0),events
            if((counter-count)&255)&128:
                assert loop,('Unbound repeat loop',hex(pc),state)
                return(loop,ret,loop,counter),events
            return(word(data,pc+2),ret,loop,(counter-1)&255),events
        if sub==15:return((ret,0,loop,counter)if ret else None),events
        return(pc+1,ret,loop,counter),events
    assert high<=12,('Invalid original drum-note highnibble',hex(pc),hex(op))
    if high!=12:
        request=data[0x9c1+high]
        events.append(request)
    return(pc+1,ret,loop,counter),events


def source_transition(data,state,request):
    pc,ret,loop,counter=state;m=T.Memory(data);channel=3
    def putpair(lo,hi,value):m[lo+channel]=value&255;m[hi+channel]=value>>8
    m[0x192]=3;m[0x193]=12;m[0x10a+channel]=request;m[0x116+channel]=8 if ret else 0
    m[0x110+channel]=1;m[0x11c+channel]=counter
    putpair(0x122,0x128,pc);putpair(0x12e,0x134,loop);putpair(0x13a,0x140,ret)
    m[0xe0],m[0xe1]=pc&255,pc>>8
    c=T.NesMPU(memory=m,pc=0x891f);c.a,c.x,c.y,c.p,c.sp=m[0x116+channel],3,0,0x24,253
    list.__setitem__(m,0x1fe,255);list.__setitem__(m,0x1ff,0x7e);entered=False;reentered=False
    for _ in range(10000):
        if(c.pc,c.sp)==(0x7f00,255):break
        if c.pc==0x8951:
            if entered:reentered=True;break
            entered=True
        m.current_pc=c.pc;c.step()
    else:raise AssertionError(('Original parser transition bound',state,hex(c.pc)))
    assert entered and not m.mapper
    def pair(lo,hi):return m[lo+channel]|m[hi+channel]<<8
    if not m[0x10a+channel]:next_state=None
    else:
        pointer=((m[0xe0]|m[0xe1]<<8)+c.y)&65535 if reentered else pair(0x122,0x128)
        next_state=(pointer,pair(0x13a,0x140)if m[0x116+channel]&8 else 0,pair(0x12e,0x134),m[0x11c+channel])
    return next_state,m.events


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,lease_granted=False)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        assert H(Path(T.__file__).read_bytes())==SOURCE_SHA
        receipt=ROOT/'docs/qa/tmnt-original-music-component-1211.json';assert H(receipt.read_bytes())==RECEIPT_SHA
        original=json.loads(receipt.read_bytes());assert original['passed']
        for name,digest in original['bindings'].items():assert H(Path(name).read_bytes())==digest
        path,raw,data,spec=T.original();code,_,_=T.cfg(data);headers=roots(data,raw)
        calls9057=[(pc,r['name'])for pc,r in code.items()if r['name']in('JMP','JSR')and r['mode']=='abs'and r['value']==0x9057]
        assert sorted(calls9057)==[(0x898b,'JMP'),(0xc015,'JMP')]
        notes=bytes(data[0x9c1:0x9cd]);assert notes==bytes.fromhex('02030405060202020202028f')
        fx=[]
        for request in sorted(set(notes)-{0x8f}):
            header=0x918b+3*request;count=1+((data[header-0x8000]>>3)&3)
            channels=[data[header-0x8000+3*i]&7 for i in range(count)];assert channels==[5]
            fx.append(dict(request=request,header=header,channels=channels))
        allstates={};rows=[];requests=set();maximum=0
        for header in headers:
            cursor=next(r['pointer']for r in header['channels']if r['channel']==3);state=(cursor,0,0,0);seen={};events=Counter()
            for step in range(12000):
                if state is None:ending='terminal';break
                if state in seen:ending='cycle';break
                seen[state]=step;assert 0x8000<=state[0]<0xc118
                nxt,intents=transition(data,state);events.update(intents);requests.update(intents)
                allstates.setdefault(state,(nxt,header['request']))
                assert allstates[state][0]==nxt
                state=nxt
            else:raise AssertionError(('Finite drum graph budget',header['song']))
            rows.append(dict(song=header['song'],request=header['request'],drum_root=cursor,states=len(seen),ending=ending,
                loop_entry_state=list(state)if state else None,drum_note_requests=dict(events)))
            maximum=max(maximum,len(seen))
        assert requests<={2,3,4,5,6,0x8f}and 0x8f in requests
        q.update(song_headers=headers,drum_graph=rows,unique_typed_states=len(allstates),maximum_per_song_states=maximum,
            caller9057_sites=calls9057,complete_valid_drum_lookup=notes.hex(),drum_requests=sorted(requests),secondary_FX_headers=fx)
        save();print('TMNT_DRUM_GRAPH_PASS '+str(len(allstates)),flush=True)
        descriptors=set();cases=0
        for state,(expected,request)in allstates.items():
            actual,events=source_transition(data,state,request)
            assert actual==expected,('Actual parser graph transition',state,expected,actual)
            apu=[0]*24
            for at,value in events:
                apu[at-0x4000]=value
                if at==0x4015 and value&16:descriptors.add(tuple(apu[16:20]))
            cases+=1
        assert descriptors=={(15,0,1,8)}
        sample=data[0x4040:0x40c1];assert len(sample)==129
        q['source_transition_proof']=dict(passed=True,cases=cases,every_unique_graph_node=True,exact_cursor_call_loop_counter_next_state=True,
            all_future_DMC_descriptors=sorted(descriptors),source_has_no_hardware_status_reads=True,
            original4011_write_zero_per_trigger=True,scope='All16 valid original song headers and their drum-note command graphs, including backwardloops and calls. Not arbitrary external requests>=8F or malformed score bytes.')
        q['sample']=dict(source_CPU_half_open=[0xc040,0xc0c1],bytes=129,SHA256=H(sample),loop=False,IRQ=False,
            proposed_E110_CPU_half_open=[0xfcc0,0xfd41],source4012=1,new4012=0xf3,address4012_add_mod256=0xf2,
            no_actual_E110_overlay_or_lease=True)
        q['bindings']={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(T.__file__),receipt,path,T.PLAN)}
        q['outstanding']=['Actual E110 byte geometry after acceptedRyu, all E publishers/sample lifetimes and typedowner/mixer/RAM/funding.',
            'Versioned fast mapped core and original music-role/loop/jingle review; native/IRQ/NMI/audio qualification.']
        q.update(passed=True,writer_stopped=True)
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('TMNT_DMC_CLOSURE_PASS '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
