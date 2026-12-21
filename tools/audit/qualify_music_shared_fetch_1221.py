"""Finite and real-constructor gates for the separate shared-fetch child."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json,time
import compose_music_shared_fetch_1221 as C
from verify_native_relocation import NesMPU

S=C.Frozen;Pin=S.Pin;P=S.Token.Reader.L.Profile;R,T=P.R,P.T
H=lambda b:sha256(b).hexdigest()
KEY='Music_shared_fetch_qualification_1221'


def finite(raw,image,save):
    p=C.program();models=[];seed=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));cases=0;groups=Counter();minimum=255
    class Memory(list):
        def __getitem__(self,at):
            if at==0x2007:
                value=self.input[self.reads];self.reads+=1;return value
            if at==0x2002:return 0x40
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if hasattr(self,'io')and isinstance(at,int)and 0x2000<=at<0x6000:self.io.append((at,value&255))
            return super().__setitem__(at,value)
    for obj in(p['before'],p['after']):
        m=Memory([0]*65536);m[0xd800:0xda2c]=seed.ram[4][0x1800:0x1a2c]
        m[0xda2c:0xdbfe]=obj['images']['EXT'];m[0xd767:0xd780]=obj['images']['AUX'].ljust(25,b'\0');models.append((m,obj))
    def run(model,new,mode,low,high,status,x=0x39,y=0x67,a=0x85,index=0,meta=0,length=1):
        m,obj=model;z=obj['symbols'];m[0xda26]=low;m[0xda27]=high;m[0xda2a]=255;m[0xda2b]=3
        m[z['Index']+1]=index;m[z['Meta']+index]=meta;m[z['Lower']+index]=71
        if new:
            target=z['Refill']if mode=='extended'else 0xd9e1
            m[z['RefillCall']+1]=target&255;m[z['RefillCall']+2]=target>>8
        cold=not(low or high)
        m.input=([0,length&255,length>>8,77,3,0xb9]if index>=16 else[0,0xb9])if cold and mode=='extended'else[0,0xb9]if cold else[0xb9]
        m.reads=0;m.io=[];pc=z['Fetch']if new or mode=='extended'else 0xd9e1
        c=NesMPU(memory=m,pc=pc);c.cycletime=list(c.cycletime);c.cycletime[0xce]=6
        c.a,c.x,c.y,c.p,c.sp=a,x,y,status,0xd7;c.stPushWord(0x5aff);least=c.sp
        for _ in range(400):
            if(c.pc,c.sp)==(0x5b00,0xd7):break
            least=min(least,c.sp);c.step()
        else:raise AssertionError(('Finite reader bound',new,mode,low,high,index,meta,c.pc))
        state=dict(regs=[c.a,c.x,c.y,c.p,c.sp],counter=m[0xda26:0xda2c],index=m[z['Index']+1],
            meta=m[z['Meta']+index],lower=m[z['Lower']+index],reads=m.reads,io=m.io,
            live=bytes(m[0x101+c.sp:0x200]).hex())
        return state,least
    def compare(mode,low,high,status,x=0x39,y=0x67,a=0x85,index=0,meta=0,length=1,group='hot'):
        nonlocal cases,minimum
        left,sp0=run(models[0],False,mode,low,high,status,x,y,a,index,meta,length)
        right,sp1=run(models[1],True,mode,low,high,status,x,y,a,index,meta,length)
        assert left==right,('Finite raw reader ABI',mode,low,high,status,x,y,a,index,meta,length,left,right)
        cases+=1;groups[group]+=1;minimum=min(minimum,sp0,sp1)
    for mode in('native','extended'):
        for status in range(256):
            for high in range(4):
                for low in range(1,256):compare(mode,low,high,status)
            for high in range(1,4):compare(mode,0,high,status,group='borrow')
        print('MUSIC_SHARED_FINITE_HOT',mode,cases,flush=True)
    for mode in('native','extended'):
        for x in range(256):
            for y in(0,1,127,128,255):
                for status in(0x30,0x31,0x74,0xfd):
                    for low,high in((1,0),(0,1),(0,0)):
                        compare(mode,low,high,status,x,y,group='XY_P_boundary')
        for a in range(256):
            for low,high in((1,0),(0,1),(0,0)):compare(mode,low,high,0x71,a=a,group='A_boundary')
    for index in range(24):
        for upper in range(4):
            for offset in range(0,1024,32):
                meta=(offset>>5)*4+upper;available=1024-offset-4
                for length in sorted({1,min(255,available),available}):
                    for status in(0x30,0x31,0x74,0xfd):
                        compare('extended',0,0,status,0xf7,0xff,index=index,meta=meta,length=length,group='extended_page_header')
    return dict(passed=True,cases=cases,groups=dict(groups),minimum_SP=minimum,
        exact='Full rawAXYP/SP/live return frame/counters/index/link fields/orderedPPU+MMC5IO/readcount match nativeD9E1 vs sharedFetch and oldFetch vs sharedFetch. AllP, low1..255/high0..3; low0borrow; allX incl128..255, representativeY0/1/127/128/255, allA; all24slots/4uppers/32offsets/short+255+availablefragment lengths. Cold callbacks retain original mapping and dummy reads.')


def recipe(raw,image,save):
    p=C.program();at,old,new=p['source_record']
    assert C.inverse(image)==raw and C.compose(image)==image and C.inverse(raw)==raw
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    foreign=0
    for original,fn in((raw,C.compose),(image,C.inverse)):
        for i in range(512):
            bad=bytearray(original);bad[at+i]^=1
            try:fn(bad)
            except AssertionError:foreign+=1
            else:raise AssertionError(('Foreign packet accepted',i))
    return dict(passed=True,foreign_packet_rejections=foreign,source_packet512_exact_inverse=True,
        HOOK660_literal=True,AUX25_literal=True,EXT_used452_padded466=True,
        all_outside_packet_literal=True,full_bootstrap743_A62_D800_and_all_readbacks_literal=True,
        source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()))


def runtime(raw,image,save):
    p=C.program();rows=[]
    with T.context():
        for target in range(16):
            for warm in(False,True):
                a,left=S.run(raw,p['before'],target,warm,False);b,right=S.run(image,p['after'],target,warm,True)
                assert a==b,('Actual32 constructor',target,warm,[k for k in a if a[k]!=b[k]])
                rows.append(dict(target=target,warm=warm,parent=left,child=right,saved_cycles=left['cycles']-right['cycles']))
                save(dict(passed=False,rows=rows));print('MUSIC_SHARED_RUNTIME',target,warm,rows[-1]['saved_cycles'],flush=True)
    return dict(passed=True,rows=rows,full_AXYP_SP_native_all8RAM_logicalSMC_PPU_CHR_IO_exact=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',required=True,choices=('finite','recipe','runtime'));a=ap.parse_args()
    raw,_,installed=S.Profile.current();image=C.compose(raw);start=time.monotonic();path=a.output/'receipt.json'
    bindings=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),composer_SHA256=H(Path(C.__file__).read_bytes()),qualifier_SHA256=H(Path(__file__).read_bytes()))
    def save(row):
        outer=json.loads(path.read_bytes());q=outer.get(KEY,{})
        if any(q.get(k)!=v for k,v in bindings.items()):q=dict(stages={})
        q.update(bindings,source_only=True,Mesen=False,ROM_files=0,qualified=False);q['stages'][a.stage]=row;outer[KEY]=q
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        (Pin.ROOT/'docs/qa/music-shared-fetch-qualification-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False));row=globals()[a.stage](raw,image,save);row['seconds']=round(time.monotonic()-start,3);save(row)
    print('MUSIC_SHARED_GATE',a.stage,row['passed'],row['seconds'],flush=True)


if __name__=='__main__':main()
