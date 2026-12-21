"""Shared-fetch token/frame/admission and genuine Start mask boundaries."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,inspect,json,time
import qualify_music_shared_fetch_1221 as Base
import qualify_cf_elias_accumulator_1221 as Frames

C,S,Pin,R,T=Base.C,Base.S,Base.Pin,Base.R,Base.T
H=lambda b:sha256(b).hexdigest()


def token(raw,image,save):
    p=C.program();template=bytes((i*37+(i>>8)*11)&255 for i in range(8192));cases=0
    class Memory(list):
        def __getitem__(self,at):
            if at==0x2007:
                value=self.input[self.reads];self.reads+=1;return value
            return super().__getitem__(at)
    seed=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));models=[]
    for obj in(p['before'],p['after']):
        m=Memory([0]*65536);m[0xd800:0xda2c]=seed.ram[4][0x1800:0x1a2c];m[0xda2c:0xdbfe]=obj['images']['EXT'];models.append((m,obj))
    def run(model,new,value,offset,length,status,low,mode):
        m,obj=model;z=obj['symbols'];m[0x6000:0x8000]=template;dest=0x7000+low
        m[0],m[1]=dest&255,dest>>8;m[0xda26],m[0xda27]=2,0
        for i in(2,3):
            reader=z['Fetch']if new or mode=='extended'else 0xd9e1
            m[z[f'ReadSite{i}']+1]=reader&255;m[z[f'ReadSite{i}']+2]=reader>>8
        if new:
            cb=z['Refill']if mode=='extended'else 0xd9e1;m[z['RefillCall']+1]=cb&255;m[z['RefillCall']+2]=cb>>8
        m.input=[offset,length];m.reads=0;c=Base.NesMPU(memory=m,pc=z['Match']);c.a,c.x,c.y,c.p,c.sp=value,0,0,status,0xd7
        live=bytes(m[0x1d8:0x200])
        for _ in range(4096):
            if c.pc==z['Advance']:break
            c.step()
        else:raise AssertionError('Match join bound')
        assert c.sp==0xd7 and bytes(m[0x1d8:0x200])==live
        return ([c.a,c.x,c.y,c.p,c.sp],m[:4],H(bytes(m[0x6000:0x8000])),m[0xda26:0xda28],m.reads)
    for mode in('native','extended'):
        for value in range(128,256):
            for length in((0,1,127,128,255)if value>=240 else(5,)):
                for offset in(0,1,127,128,254,255):
                    for status in(0x30,0x31,0x74,0xfd):
                        for low in(0,248):
                            assert run(models[0],False,value,offset,length,status,low,mode)==run(models[1],True,value,offset,length,status,low,mode)
                            cases+=1
    return dict(passed=True,cases=cases,rawAXYP_SP_pointer_output_liveframe_reads_exact=True,
        scope='All128high tokens; sixoffsetlow/fourP/twodestlow/bothreader modes; explicit-length0/1/127/128/255 join cases. TAX holds token across reader and TXA reproduces PLA N/Z. ShortTAX defines count. Deadstack slot removed, full liveframe/SP join exact. Finite reader gate independently checks allX and cold callbacks.')


def admission(raw,image,save):
    text=inspect.getsource(S.run).replace('def run(raw,obj,target,warm,new):','def run(raw,obj,target,warm,new,model=None):')
    old='m=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));';assert text.count(old)==1
    text=text.replace(old,'m=model if model is not None else R.Bus(dict(T.W.Symbols.bundle(),raw=raw));')
    scope=dict(vars(S));exec(compile(text,'<shared-fetch-admission>','exec'),scope);run=scope['run'];p=C.program();rows=[]
    with T.context():
        for target in(1,2,6,10,11,15):
            for address in(0xdff1,0xdff2):
                denied=[];retry=[]
                for new,(code,obj)in enumerate(((raw,p['before']),(image,p['after']))):
                    m=R.Bus(dict(T.W.Symbols.bundle(),raw=code));m[address]=0
                    a,_=run(code,obj,target,True,bool(new),m);assert a['PPU_reads']==0
                    m[0xdff1]=0x59;m[0xdff2]=11;m[0xdff0]=0
                    b,_=run(code,obj,target,False,bool(new),m);denied.append(a);retry.append(b)
                assert denied[0]==denied[1]and retry[0]==retry[1]
                rows.append(dict(target=target,bad_header_address=address,refusal_noPPUreads=True,complete_retry_exact=True));save(dict(passed=False,rows=rows))
    return dict(passed=True,rows=rows,scope='Actual existing LoadIfNeeded header/version refusal and full clean cold retry. Generic OldDecode has no payload-readback failure API; no checksum, arbitrary physicalROMfault or malformedzero-fragment guarantee added. All existing fullboot/readback code is literal outside512B packet.')


def actual(image,name,save):
    prior=Frames.Q.ISR.Prior;CT=prior.T;N,W=prior.N,prior.W;z=C.program()['after']['symbols'];heads=set();counts=Counter();minimum=255;enabled=0
    class Bus(prior.Bus):
        shared_probe=False
        def owned(self,at):
            if not isinstance(at,int)or not(0x8000<=at<0x10000):return False
            tag=self.rawtags[(at-0x8000)//8192];off=at&8191
            return tag==4 and(0x1a26<=off<0x1bfe or 0x1767<=off<0x1780)
        def __getitem__(self,at):
            value=super().__getitem__(at)
            if self.shared_probe and self.owned(at):self.shared_access.append(('read',at))
            return value
        def __setitem__(self,at,value):
            if getattr(self,'shared_probe',False)and self.owned(at):self.shared_access.append(('write',at))
            return super().__setitem__(at,value)
    NativeCPU=prior.CPU
    def nmi(original):
        nonlocal minimum
        m=Frames.Clone.clone(original.memory);m.shared_probe=True;m.shared_access=[]
        c=NativeCPU(memory=m,pc=original.pc);c.a,c.x,c.y,c.p,c.sp=original.a,original.x,original.y,original.p,original.sp
        before=CT.regs(c);frame=CT.peek(m,0x101+c.sp,0x200);smc=CT.peek(m,0x15a,0x17b)
        code=bytes(m.ram[4][0x1767:0x1780])+bytes(m.ram[4][0x1a26:0x1bfe]);maps=tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches)
        pp=m.ppu_addr,m.toggle,m.buffer,m.ppuctrl;c.nmi();least=c.sp
        for _ in range(200000):
            if(c.pc,c.sp)==(before[5],before[4]):break
            least=min(least,c.sp);c.step()
        else:raise AssertionError('Actual normal NMI bound')
        assert CT.regs(c)==before and CT.peek(m,0x101+c.sp,0x200)==frame and CT.peek(m,0x15a,0x17b)==smc
        assert code==bytes(m.ram[4][0x1767:0x1780])+bytes(m.ram[4][0x1a26:0x1bfe])and not m.shared_access
        assert(tuple(m.rawtags),m.low_bank,m.upper,tuple(m.chr_latches))==maps
        assert(m.ppu_addr,m.toggle,m.buffer,m.ppuctrl)==pp
        minimum=min(minimum,least)
    class CPU(NativeCPU):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
        def step(self):
            nonlocal minimum,enabled
            m=self.memory;pc=self.pc
            if isinstance(m,Bus)and not m.shared_probe:
                tag=m.rawtags[(pc-0x8000)//8192]if pc>=0x8000 else -1
                if tag==4 and 0xda2c<=pc<0xdbfe:
                    assert not(m.ppuctrl&128)and self.p&4
                    key=pc,self.sp,m.low_bank
                    if key not in heads:
                        heads.add(key);before=CT.regs(self);clock=self.processorCycles;self.irq()
                        assert CT.regs(self)==before and self.processorCycles==clock
                        counts['masked_IRQ']+=1;counts['hardware_NMI_masked']+=1;minimum=min(minimum,self.sp)
                if tag==0x8e and pc==z['Restore']and m.ppuctrl&128:
                    nmi(self);enabled+=1
            return super().step()
    with CT.context(),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(CT.Q.P.O.UI.F,'NesMPU',CPU),patch.object(CT.B.Profile,'normal_nmi',prior.Base.Profile.normal_nmi),patch.object(CT.Q.P.E,'Cold',prior.Long.LongCold):
        CT.Q.P.start(image,name)
    assert heads and enabled and minimum>0x7a,(name,len(heads),enabled,minimum)
    return dict(passed=True,name=name,reached_private_heads=len(heads),counts=dict(counts),enabled_normal_NMIs=enabled,minimum_SP=minimum,
        scope='Genuine menu/Select/Start: every reached reader/decoder/private callback head asserts hardwareNMIoff+SEI and realIRQattempt masked. No forcedNMI into partialscore. At actual Restore after hardwareNMIreenable, normalNMI preserves rawregs/liveSMC+stack/maps/PPU and retiredEXT/AUX/reader fields; zeroarena reads/writes. New deeper frames gone before reenable.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--stage',required=True,choices=('token','admission','start-BURNS','start-MINI','start-JAY','start-STEVE'));a=ap.parse_args()
    raw,_,_=S.Profile.current();image=C.compose(raw);start=time.monotonic();path=a.output/'receipt.json'
    def save(row):
        outer=json.loads(path.read_bytes());q=outer[Base.KEY];assert q['parent_SHA256']==H(raw)and q['candidate_SHA256']==H(image)
        q['stages'][a.stage]=dict(row,observed_qualifier_SHA256=H(Path(__file__).read_bytes()));outer[Base.KEY]=q
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n');(Pin.ROOT/'docs/qa/music-shared-fetch-qualification-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False))
    names={'BURNS':'BURNS','MINI':'MINI MARIO','JAY':'JAY MCCRAY','STEVE':'STEVE HERMANN'}
    row=actual(image,names[a.stage[6:]],save)if a.stage.startswith('start-')else globals()[a.stage](raw,image,save)
    row['seconds']=round(time.monotonic()-start,3);save(row);print('MUSIC_SHARED_CONTEXT',a.stage,row['passed'],row['seconds'],flush=True)


if __name__=='__main__':main()
