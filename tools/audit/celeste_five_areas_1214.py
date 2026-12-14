"""Repack the Celeste score in its existing CHR allocation."""
from unittest.mock import patch
import celeste_area_fix_1214 as F
import pack_celeste_music_1214 as P
import component_celeste_dmc_1214 as Kit
import test_celeste_frames_1214 as T
import json,sys
I,S=F.I,F.S
OUT=S.ROOT/'build/celeste-five-1214'
PIN='6361e9ef3d2dee87510b286500e8cff8aeac374c36ff759858ed8f802fb51b67'
TRACKS=bytes((23,25,2,48,58))+F.NEW[5:]
def decode(raw):
    m=I.machine(raw,S.assemble(extend=I.A.extend))
    I.run(m,6)
    return tuple(bytes(b) for b in m[0].ram[5:7])

def build(raw,*,tracks=TRACKS,out=OUT):
    assert S.H(raw)==PIN and len(set(tracks[:5]))==5
    prof=P.profiles()
    prof[2]=dict(score=[[273026,273908]])
    prof[48]=dict(score=[[390350,390883]])
    prof[44]=dict(score=[[374188,374686]])
    songs=tuple(dict.fromkeys(tracks))
    with patch.multiple(P,OUT=out,SONGS=songs,profiles=lambda:prof):
        ref,src,core,score,rel=P.assemble()
    old,host=decode(raw)
    assert host.count(F.NEW)==1
    code=bytearray(host.replace(F.NEW,tracks))
    start=core['used']-180
    for song in range(60):
        for field in (0,60,120):
            i=start+field+song
            code[i]=core['image'][i] if song in songs else 0
    sy=core['symbols']
    found=set()
    for typ in ('n','p'):
        a,l,b=[sy['dpcm'+typ+k]-0xc000 for k in ('start','len','bank')]
        for j in range(l-a):
            key=code[b+j],0xc000+64*(code[a+j]&127)
            if key in ((177,54464),(177,55488)):
                found.add(key)
                code[b+j]=253
                code[a+j]=219+(1 if key[1]==54464 else 3)
                code[l+j]=3
    assert found=={(177,54464)} and Kit.ALIASES[177,55488]==3
    packed=S.encode(score)+S.encode(bytes(code))
    capacity=sum(1024-v for v in S.STARTS.values())
    print(len(packed),capacity,flush=True)
    assert len(packed)<=capacity
    prior=S.encode(old)+S.encode(host)
    data=bytearray(raw)
    for page,offset in S.STARTS.items():
        pos=S.CHR+page*1024+offset
        n=1024-offset
        assert raw[pos:pos+n]==prior[:n].ljust(n,b'\0'),page
        data[pos:pos+n]=packed[:n].ljust(n,b'\0')
        prior,packed=prior[n:],packed[n:]
    assert decode(bytes(data))==(score,bytes(code))
    return bytes(data)
def sustained(image):
    banks=decode(image)
    rows=[]
    for role,frames in [(3,4900),(2,10800)]:
        m=T.Bus(65536)
        m.samples=T.Counter()
        m[0x7da1]=0x84
        m[:3]=b'abc'
        m[0xde:0xe1]=b'def'
        m[0xa000:0xe000]=b''.join(banks)
        a=S.M.off(125,0xe000)
        m[0xe000:]=image[a:a+8192]
        m[0x101]=1<<role
        periods=set()
        activity=[]
        for f in range(frames):
            T.tick(m,F.Z)
            m[0x101]=0
            assert m[0xde8f]==TRACKS[role]
            if f%600==0:activity.append(0)
            for reg,v in m.events:
                if reg in (0x4000,0x4004,0x5000,0x5004) and v&15:
                    activity[-1]+=1
                    periods.add(m[reg+2]+256*(m[reg+3]&7))
        print(role,len(periods),activity,flush=True)
        assert len(periods)>10 and all(activity[:-1])
        m[0x102]=64
        for _ in range(52):
            T.tick(m,F.Z)
            m[0x102]=0
        assert m[0xde8f]==TRACKS[role]
        rows.append(dict(role=role,frames=frames,periods=len(periods),activity=activity,hurry_return=True))
    return rows
def main():
    raw=S.ROM.read_bytes()
    image=build(raw)
    install=sys.argv[1:]==['--install']
    if install:
        proof=json.loads((OUT/'sustain.json').read_bytes())
        assert proof['candidate']==S.H(image)
    F.main(install,builder=lambda source:image if source==raw else None,tracks=TRACKS,out=OUT)
    if not install:
        proof=dict(candidate=S.H(image),rows=sustained(image))
        (OUT/'sustain.json').write_text(json.dumps(proof,indent=2)+'\n')
if __name__=='__main__':main()
