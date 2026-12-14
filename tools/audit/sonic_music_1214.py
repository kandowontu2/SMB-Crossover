"""Read original Sonic 3 SMPS sequences and arrange them for four NES voices.

Score bytes come only from the supplied retail MD ROM. Format documentation:
https://github.com/sonicretro/smps-rips/tree/master/Z80/Sonic%20The%20Hedgehog%203
https://github.com/sonicretro/skdisasm/blob/master/Sound/Z80%20Sound%20Driver.asm
This is a note/timing arrangement, not FM synthesis or PCM emulation.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from math import lcm,ceil
import json

ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/from laptop/Miyoo Onion Backup/Roms/MD/Sonic The Hedgehog 3 (USA).md')
SOURCE_SHA='d6404843c5ba32486f4c8c744acb7e1932069376960d886b1de37969787d3f9c'
NAMES=('Angel Island 1','Angel Island 2','Hydrocity 1','Hydrocity 2',
 'Marble Garden 1','Marble Garden 2','Carnival Night 1','Carnival Night 2',
 'Flying Battery 1','Flying Battery 2','IceCap 1','IceCap 2','Launch Base 1',
 'Launch Base 2','Mushroom Valley 1','Mushroom Valley 2','Sandopolis 1',
 'Sandopolis 2','Lava Reef 1','Lava Reef 2 / Hidden Palace','Sky Sanctuary',
 'Death Egg 1','Death Egg 2','S&K Act 1 Boss','Act 2 Boss','Doomsday',
 'Magnetic Orbs Bonus','Special Stage','Slot Machine Bonus','Gumball Bonus',
 'Knuckles','Azure Lake','Balloon Park','Desert Palace','Chrome Gadget',
 'Endless Mine','Title Screen','Staff Roll','Game Over','Continue',
 'Act Clear','1-Up','Chaos Emerald','Invincibility','Competition Menu',
 'Act 1 Boss','Data Select','Final Boss','Drowning','All Clear')
SONIC_CUES=(1,5,3,7,11,37,44,39,39,41,41,49,42,43)
SUPER_CUES=(2,6,4,8,12,37,44,39,39,41,41,49,42,43)
LENGTHS={0xe0:1,0xe1:1,0xe2:1,0xe4:1,0xe5:2,0xe6:1,0xe8:1,
 0xea:1,0xec:1,0xed:1,0xee:2,0xf0:4,0xf1:2,0xf3:1,0xf4:1,
 0xf5:1,0xfb:1,0xfc:2,0xfd:1,0xfe:4}
META_LENGTHS={0:1,1:1,2:1,3:3,4:1,5:4,6:2,7:0}


def source():
    raw=ROM.read_bytes()
    assert sha256(raw).hexdigest()==SOURCE_SHA,'Unexpected Sonic 3 revision'
    return raw


def signed(n):return n if n<128 else n-256


def header(raw,song):
    assert 1<=song<=50
    bank=0x80000+(raw[0xe6b48+song-1]&15)*0x8000
    ptr=int.from_bytes(raw[0xe761a+2*(song-1):0xe761a+2*song],'little')
    def at(p):
        assert 0x8000<=p<0x10000,hex(p)
        return bank+p-0x8000
    start=at(ptr)
    h=raw[start:start+6]
    assert 1<=h[2]<=7 and 0<=h[3]<=3 and h[4]
    channels=[];cursor=start+6
    for i in range(h[2]+h[3]):
        p=int.from_bytes(raw[cursor:cursor+2],'little')
        trans=signed(raw[cursor+2]);vol=raw[cursor+3]
        channels.append(dict(kind='dac' if i==0 else 'fm' if i<h[2] else 'psg',
            channel=i,pointer=p,transpose=trans,volume=vol))
        cursor+=4 if i<h[2] else 6
    return dict(id=song,name=NAMES[song-1],rom=start,bank=bank,
        multiplier=h[4],tempo=h[5],channels=channels),at


def decode(raw,meta,channel,limit=150000):
    bank=meta['bank'];pc=channel['pointer'];transpose=channel['transpose']
    mult=meta['multiplier'];duration=1;note=0x80;time=0;hold=False
    loops={};stack=[];seen={};events=[];commands=Counter();tempos=[]
    def read():
        nonlocal pc
        assert 0x8000<=pc<0x10000,(meta['id'],channel['channel'],hex(pc))
        n=raw[bank+pc-0x8000];pc+=1;return n
    def pointer():return read()|read()<<8
    for _ in range(limit):
        key=(pc,transpose,mult,duration,note,tuple(sorted(loops.items())),tuple(stack))
        if key in seen:
            first=seen[key]
            assert time>first,(meta['id'],'zero-time loop',hex(pc))
            return dict(events=events,loop=[first,time],ticks=time,
                        commands=dict(commands),tempos=tempos)
        seen[key]=time
        command=read()
        if command<0xe0:
            if command>=0x80:
                note=command
                n=raw[bank+pc-0x8000]
                if n<0x80:duration=read() or 256
            else:duration=command or 256
            if note==0x80:pitch=0
            elif channel['kind']=='dac':pitch=36 if note in (0x81,0x86,0x8c,0x8d) else 52
            else:
                # SMPS FM octave zero is two octaves below the normalized
                # player's C2 origin. Its PSG frequency table starts at C2.
                pitch=(note-0x81+transpose-(24 if channel['kind']=='fm' else 0))
                while pitch<1:pitch+=12
                while pitch>88:pitch-=12
            if not hold or not events or pitch!=events[-1][1]:events.append([time,pitch])
            hold=False;time+=duration*mult
            continue
        commands[command]+=1
        if command in (0xe3,0xf2):
            events.append([time,0])
            return dict(events=events,loop=None,ticks=time,commands=dict(commands),tempos=tempos)
        if command==0xe7:hold=True;continue
        if command in (0xe9,0xfa):continue
        if command==0xf6:pc=pointer();continue
        if command==0xf8:
            target=pointer();stack.append(pc);assert len(stack)<=16;pc=target;continue
        if command==0xf9:
            assert stack,(meta['id'],'return without call');pc=stack.pop();continue
        if command==0xf7:
            index=read();count=read();target=pointer()
            loops[index]=((loops.get(index,0) or count or 256)-1)&255
            if loops[index]:pc=target
            continue
        if command==0xeb:
            index=read();target=pointer()
            if loops.get(index,0)==1:loops[index]=0;pc=target
            continue
        if command==0xef:
            if read()&128:read()
            continue
        if command==0xff:
            sub=read();params=[read()for _ in range(META_LENGTHS[sub])]
            if sub==0:tempos.append([time,params[0]])
            elif sub==4:mult=params[0] or 256
            continue
        if command in LENGTHS:
            params=[read()for _ in range(LENGTHS[command])]
            if command==0xed:transpose=params[0]-0x40
            elif command==0xfb:transpose=signed((transpose+params[0])&255)
            elif command==0xfd and params[0]:
                raise ValueError((meta['id'],'raw FM frequency mode'))
            continue
        raise ValueError((meta['id'],'unknown command',hex(command),hex(pc-1)))
    raise ValueError((meta['id'],'decode limit',channel['channel'],hex(pc)))


def extend(track,end):
    events=list(track['events'])
    if track['loop']:
        start,stop=track['loop'];period=stop-start
        part=[(t,n)for t,n in events if start<=t<stop]
        for shift in range(period,end-start+period,period):
            events.extend([t+shift,n]for t,n in part if t+shift<end)
    return sorted((t,n)for t,n in events if t<end)


def arrange(raw,song,*,voices=(2,4,1,0),quantum=3,max_rows=None,source_timing=False):
    meta,_=header(raw,song)
    selected=[decode(raw,meta,meta['channels'][i])if i is not None else
              dict(events=[],loop=None,ticks=0,commands={},tempos=[])for i in voices]
    loops=[r['loop']for r in selected if r['loop']]
    loop_start=ceil(max((x[0]for x in loops),default=0)/(64*quantum))*64
    period=lcm(*(b-a for a,b in loops),quantum) if loops else 0
    # Independent long channel counters can repeat only after many minutes.
    # Such a score needs explicit review, not a silently truncated loop.
    assert period<=50000,(song,'long combined loop',period)
    end=loop_start*quantum+period if loops else max(t['ticks']for t in selected)
    rows=max(1,ceil(end/quantum))
    truncated=max_rows is not None and rows>max_rows
    if truncated:rows=max_rows;end=rows*quantum;loop_start=0
    event_rows={}
    for ch,track in enumerate(selected):
        for tick,pitch in extend(track,end):
            at=min(rows-1,round(tick/quantum))
            event_rows[at,ch]=[at%64,ch,pitch,0,0]
    tempos=sorted(set((t,v)for tr in selected for t,v in tr['tempos']))
    tempo=meta['tempo'];changes=dict(tempos);acc=0;last_frames=None
    # Error-diffused row durations preserve the initial source overflow tempo
    # to one frame; note positions use the documented three-tick quantization.
    fractional=source_timing and not tempos
    for row in range(rows)if not fractional else ():
        for t,v in tempos:
            if row*quantum<=t<(row+1)*quantum:tempo=v
        acc+=quantum*256/(256-tempo)
        frames=max(1,round(acc));acc-=frames
        if frames!=last_frames:
            ev=event_rows.setdefault((row,0),[row%64,0,90,0,0])
            ev[3:]=[15,frames];last_frames=frames
    initial=quantum if fractional else event_rows[0,0][4]if event_rows[0,0][3]==15 else 3
    if loops or truncated:
        at=rows-1
        # Preserve a final-row tempo effect by using another channel's slot.
        target=next(ch for ch in reversed(range(4))if event_rows.get((at,ch),[0,0,0,0])[3]==0)
        ev=event_rows.setdefault((at,target),[at%64,target,90,0,0]);ev[3:]=[11,loop_start//64+1]
    else:
        terminal=ceil(rows/64);rows=(terminal+1)*64
        for ch in range(4):event_rows[terminal*64,ch]=[0,ch,0,11 if ch==0 else 0,terminal+1 if ch==0 else 0]
    patterns=[[]for _ in range(ceil(rows/64))]
    for (row,ch),event in sorted(event_rows.items()):patterns[row//64].append(event)
    score=dict(tempo=initial,patterns=patterns,PulseGain=12,PulseLength=8,
        PulseDuty=128,PulseMod=0,WaveLength=0)
    receipt=dict(id=song,name=meta['name'],rom=meta['rom'],bank=meta['bank'],
        source_tempo=meta['tempo'],quantum=quantum,voices=list(voices),rows=rows,
        frame_skip=meta['tempo']if fractional else 0,
        loop_start=loop_start,period_ticks=period,truncated=truncated,
        channels=[dict(ticks=t['ticks'],loop=t['loop'],events=len(t['events']),
                       commands=t['commands'])for t in selected])
    return score,receipt


def scores(which='sonic',raw=None,*,voices=(2,4,1,0),max_rows=None,source_timing=False):
    raw=source()if raw is None else raw
    assert sha256(raw).hexdigest()==SOURCE_SHA
    cues=SONIC_CUES if which=='sonic'else SUPER_CUES if which=='super'else None
    assert cues
    tracks=[];ids=[];receipts=[]
    for song in dict.fromkeys(cues):
        track,receipt=arrange(raw,song,voices=voices,max_rows=max_rows,source_timing=source_timing)
        tracks.append(track);ids.append(song);receipts.append(receipt)
    return dict(tracks=tracks,cues=[ids.index(cue)for cue in cues]),receipts


def qualify(which,max_rows=256):
    """Compile the explicit excerpt set and compare its 6502 row output."""
    import compile_gb_music_1214 as C
    from py65.devices.mpu6502 import MPU
    from component_fast_music_1214 import encode
    score,receipts=scores(which,max_rows=max_rows)
    bank,entry,_=C.compile_bank(score,7)
    mem=[0]*65536;mem[0xc000:0xe000]=bank
    installed=C.S.ROM.read_bytes()
    for base,physical in ((0xa000,14),(0xe000,110)):
        at=C.M.off(physical,base);mem[base:base+8192]=installed[at:at+8192]
    cpu=MPU(memory=mem)
    def frame():
        mem[:3]=[251,137,83];cpu.pc=entry;cpu.sp=0xd5;start=cpu.processorCycles
        while cpu.pc!=0x9a0c:
            assert mem[cpu.pc]and cpu.processorCycles-start<10000,hex(cpu.pc)
            cpu.step()
        assert cpu.sp==0xd5 and mem[:3]==[251,137,83]
        return cpu.processorCycles-start
    rows=[];peak=0
    for cue,track in enumerate(score['cues']):
        song=score['tracks'][track]
        patterns=[[[90,0,0]for _ in range(4)]for _ in range(len(song['patterns'])*64)]
        for pi,pattern in enumerate(song['patterns']):
            for at,ch,note,fx,arg in pattern:patterns[pi*64+at][ch]=[note,fx,arg]
        mem[0x101+cue//7]=1<<(cue%7)
        pos=order=0;seen=0;trace=sha256()
        for tick in range(1600):
            peak=max(peak,frame())
            assert mem[0xdf12]==track and mem[0x727d]==7
            if mem[0xdf27]:continue
            expected=patterns[order*64+pos]
            assert mem[0xdf00:0xdf04]==[e[0]for e in expected],(which,cue,tick,'note reader')
            trace.update(bytes(mem[0xdf00:0xdf0c]))
            pos+=1
            for note,fx,arg in expected:
                if fx==11:order=arg-1;pos=0
                elif fx==13:pos=64
            if pos==64:order=(order+1)%len(song['patterns']);pos=0
            seen+=1
            if seen>=256:break
        assert seen>=64
        rows.append(dict(cue=cue,track=track,rows=seen,frames=tick+1,reader_hash=trace.hexdigest()))
    return dict(entry=entry,bank_hash=sha256(bank).hexdigest(),packed=len(encode(bank)),
        maximum_rows=max_rows,peak_cycles=peak,cues=rows,tracks=receipts)


def main():
    raw=source();reports={}
    for which in ('sonic','super'):
        score,receipts=scores(which,raw)
        digest=sha256(json.dumps(score,sort_keys=True).encode()).hexdigest()
        reports[which]=dict(score_hash=digest,cues=score['cues'],tracks=receipts,
            patterns=sum(len(t['patterns'])for t in score['tracks']),
            events=sum(sum(map(len,t['patterns']))for t in score['tracks']))
        print(which,reports[which]['patterns'],reports[which]['events'],flush=True)
        reports[which]['compact']=qualify(which)
        print(which,'compact',reports[which]['compact']['packed'],flush=True)
    out=ROOT/'build/sonic-music-1214/proof.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(source=SOURCE_SHA,sets=reports,
        scope='ROM-derived SMPS notes and durations, four-voice NES arrangement; fixed three-tick note quantization, FM timbre/PCM/modulation adapted. No Z80/6502 playback or emulator qualification.'),indent=2)+'\n')


if __name__=='__main__':main()
