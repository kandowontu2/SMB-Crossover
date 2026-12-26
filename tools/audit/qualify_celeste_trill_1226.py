"""Functional pulse transport and pause checks. No hardware audio claim."""
from pathlib import Path
from collections import Counter
import json
import component_celeste_trill_1226 as C
import qualify_celeste_dmc_entry_1225 as Q

ROOT=Path(__file__).resolve().parents[2]

class ZeroStatus(Q.Bus):
    def __getitem__(self,a):
        if a==0x5015:return 0
        return super().__getitem__(a)

def transcript(m,last):
    result=[]
    for point,a,v,kind,remaining,time in m.events:
        if kind!='write' or not(0x4000<=a<=0x4017 or 0x5000<=a<=0x5015):continue
        if a in (0x5010,0x5015):continue
        if a in (0x4003,0x4007,0x5003,0x5007) or (a in (0x4001,0x4005) and v==8):
            if last.get(a)==v:continue
            last[a]=v
        result.append((a,v))
    return result

def run():
    raw=Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image,z=C.build(raw,chase=False)
    rows=[]
    for role in range(14):
        a,b=Q.Bus(raw,z['banks']),Q.Bus(image,z['revised_banks'])
        a[0x101+role//7]=b[0x101+role//7]=1<<(role%7)
        lasta,lastb={},{}
        new_high=0
        for frame in range(768):
            ra,rb=Q.invoke(a),Q.invoke(b)
            assert ra['registers']==rb['registers'],('public return',role,frame)
            assert a.ram[6][0x1d00:0x1ea7]==b.ram[6][0x1d00:0x1ea7],('driver state',role,frame)
            ta,tb=transcript(a,lasta),transcript(b,lastb)
            assert ta==tb,('register progression',role,frame,ta,tb)
            assert not any(e[1]==0x5015 and e[3]=='read' for e in b.events)
            new_high+=sum(e[1]in(0x4003,0x4007)and e[3]=='write' for e in b.events)
            a.until((frame+1)*29781);b.until((frame+1)*29781)
        rows.append(dict(role=role,frames=768,base_high_writes=new_high))
        print('ROLE',role,'OK',flush=True)
    status=[]
    for constructor in (Q.Bus,ZeroStatus):
        counts=[]
        for data,banks in ((raw,z['banks']),(image,z['revised_banks'])):
            m=constructor(data,banks);m[0x101]=1;count=0
            for frame in range(64):
                Q.invoke(m)
                count+=sum(e[1]in(0x5003,0x5007)and e[3]=='write'for e in m.events)
                m.until((frame+1)*29781)
            counts.append(count)
        status.append(dict(status=constructor.__name__,old=counts[0],new=counts[1]))
    assert status[1]['old']>100 and status[1]['new']==status[0]['new']
    m=Q.Bus(image,z['revised_banks']);m[0x101]=1
    for frame in range(64):Q.invoke(m);m.advance(29781)
    pause=[]
    for command in (1,2):
        m[0x100]=command
        for frame in range(50):Q.invoke(m);m.advance(29781)
        pause.append(dict(command=command,flag=m.get(0x7c7),enabled=m.mmc_enabled,lengths=m.mmc_length))
    assert pause[0]['flag'] and not pause[1]['flag'] and m.mmc_enabled==3 and any(m.mmc_length)
    sfx=[]
    for queue in (0x103,0x104,0x105):
        for value in (1,4,32,128):
            a,b=Q.Bus(raw,z['banks']),Q.Bus(image,z['revised_banks'])
            a[0x101]=b[0x101]=1
            lasta,lastb={},{}
            for frame in range(96):
                if frame==12:a[queue]=b[queue]=value
                ra,rb=Q.invoke(a),Q.invoke(b)
                assert ra['registers']==rb['registers'],('SFX return',queue,value,frame)
                assert a.ram[6][0x1d00:0x1ea7]==b.ram[6][0x1d00:0x1ea7]
                assert transcript(a,lasta)==transcript(b,lastb),('SFX progression',queue,value,frame)
                a.until((frame+1)*29781);b.until((frame+1)*29781)
            sfx.append(dict(queue=queue,value=value,frames=96))
    q=dict(passed=True,parent=C.PIN,candidate=C.H(image),rows=rows,status=status,pause=pause,
           native_SFX=sfx,
           compressed_bytes=z['compressed_bytes'],capacity=z['capacity'],exact_inverse=True,
           scope='Current mapped CPU fixture, same driver state and register progression with restored repeated phase commands. Zero-status fault reproduces repeated resets. No N8 measurement or audio-quality guarantee.')
    (ROOT/'docs/qa/celeste-trill-cpu-1226.json').write_text(json.dumps(q,indent=2)+'\n')
    print('QUALIFIED',q['candidate'],status,flush=True)

if __name__=='__main__':run()
