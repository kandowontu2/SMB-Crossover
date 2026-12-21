"""Finite literal/callback and full constructor gates for the14B child."""
from pathlib import Path
from hashlib import sha256
import argparse,json,time
import compose_music_literal_inline_1221 as C
from verify_native_relocation import NesMPU

F,S,Pin=C.Frozen,C.Frozen.S,C.Frozen.Pin
R,T=S.Token.Reader.L.Profile.R,S.Token.Reader.L.Profile.T
H=lambda b:sha256(b).hexdigest()
KEY='Music_literal_inline_qualification_1221'
EXPECTED_CASES=102848


def finite_literal(raw,image,save):
    p=C.program();seed=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));models=[];cases=0;groups={};minimum=255
    native=bytes(seed.ram[4][0x19e1:0x1a26]);native_data=0xd9e1+native.rfind(bytes.fromhex('ad0720'))
    class Memory(list):
        def __getitem__(self,at):
            if at==0x2002:return 0x40
            if at==0x2007:
                self.reads+=1;pc=self.pc
                if pc in self.data_pcs:self.data_reads+=1;return 0xa5
                if pc==self.header[0]:return self.length&255
                if pc==self.header[1]:return self.length>>8
                if pc==self.header[2]:return 71
                if pc==self.header[3]:return self.meta
                return 0
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if getattr(self,'tracking',False)and isinstance(at,int)and 0x2000<=at<0x6000:self.io.append((at,value&255))
            return super().__setitem__(at,value)
    class CPU(NesMPU):
        def step(self):self.memory.pc=self.pc;return super().step()
    for new,obj in enumerate((p['before'],p['after'])):
        m=Memory([0]*65536);m[0xd800:0xda2c]=seed.ram[4][0x1800:0x1a2c];m[0xda2c:0xdbfe]=obj['images']['EXT'];m[0xd767:0xd780]=obj['images']['AUX'].ljust(25,b'\0')
        z=obj['symbols'];reads=[r['pc']for r in obj['instructions']if r['op']=='LDA'and r.get('operand')==0x2007 and z['Refill']<=r['pc']<z['Lower']]
        assert len(reads)==5,reads;m.header=reads[1:];m.data_pcs={z['ReadByte']+3,native_data}
        if new:m.data_pcs.add(z['ReadSite1']+8)
        models.append((m,obj,bool(new)))
    template=bytes((i*37+(i>>8)*11)&255 for i in range(8192))
    def run(model,count,status,lo,hi,y,destlow,mode,meta,length):
        m,obj,new=model;z=obj['symbols'];m.tracking=False;m[0x6000:0x8000]=template
        m[0],m[1],m[2],m[3]=destlow,0x70,0x63,0x85;m[0xda26],m[0xda27],m[0xda2a],m[0xda2b]=lo,hi,255,3
        index=16 if mode=='linked'else 0;m[z['Index']+1]=index
        m[z['Lower']:z['Lower']+24]=bytes([71])*24;m[z['Meta']:z['Meta']+24]=bytes([meta])*24
        cb=0xd9e1 if mode=='native'else z['Refill'];m[z['RefillCall']+1]=cb&255;m[z['RefillCall']+2]=cb>>8
        m.length=length;m.meta=meta;m.reads=0;m.data_reads=0;m.io=[];m.tracking=True
        c=CPU(memory=m,pc=z['Lit']);c.cycletime=list(c.cycletime);c.cycletime[0xce]=6
        c.a,c.x,c.y,c.p,c.sp=0x85,count-1,y,status,0xd7;live=bytes(m[0x1d8:0x200]);ready=z['LiteralReady']if new else z['ReadSite1']+3;states=[];least=c.sp
        for _ in range(25000):
            if c.pc==z['Advance']:break
            if c.pc==ready:
                assert c.x==count-m.data_reads and c.y==(y+m.data_reads-1)&255
                states.append((c.a,c.x,c.y,c.p,c.sp))
            least=min(least,c.sp);c.step()
        else:raise AssertionError(('Literal finite bound',count,status,lo,hi,y,destlow,mode,meta,length,c.pc))
        assert c.x==255 and c.sp==0xd7 and m.data_reads==count and bytes(m[0x1d8:0x200])==live
        result=(states,(c.a,c.x,c.y,c.p,c.sp),m[:4],H(bytes(m[0x6000:0x8000])),m[0xda26:0xda2c],m[z['Index']+1],m[z['Lower']:z['Lower']+24],m[z['Meta']:z['Meta']+24],m.reads,m.io,live)
        m.tracking=False;return result,least
    def compare(group,*args):
        nonlocal cases,minimum
        left,sp0=run(models[0],*args);right,sp1=run(models[1],*args)
        assert left==right,('Literal rawABI/callback/frame',group,args)
        cases+=1;groups[group]=groups.get(group,0)+1;minimum=min(minimum,sp0,sp1)
    for count in range(1,129):
        for status in range(256):compare('all_counts_rawP',count,status,255,1,0,248,'native',0,128)
    print('LITERAL_FINITE_P',cases,flush=True)
    for count in range(1,129):
        for status in(0x31,0xfd):
            for lo,hi in((0,0),(0,1),(1,0),(127,0),(128,0),(255,0)):
                for y in(0,1,127,128,255):
                    for dest in(0,127,255):
                        for mode in('native','implicit','linked'):compare('count_counter_Y_dest',count,status,lo,hi,y,dest,mode,0,128)
    print('LITERAL_FINITE_BOUNDARIES',cases,flush=True)
    for count in(1,2,127,128):
        for status in(0x30,0x31,0x74,0xfd):
            for lo,hi in((0,0),(1,0)):
                for y in(0,1,127,128,255):
                    for dest in(0,127,255):
                        for meta in(0,127):compare('repeated_linked_cold_page',count,status,lo,hi,y,dest,'linked',meta,1)
    assert cases==EXPECTED_CASES,(cases,groups)
    return dict(passed=True,cases=cases,groups=groups,minimum_SP=minimum,all128literal_counts=True,all256rawP=True,
        raw_AXYP_SP=True,per_byte_X_Y_live=True,live_frame_exact=True,counter_hot_zero_highborrow=True,
        Y_destination_boundaries=True,cold_callback_page_scope=True,source_IO_readcount_exact=True,
        exact='RawAXYP/SP at every ready-to-store byte and Advance join; allX count lifetimes/Y wrap/destination edges; live outer frame, finalcounter/index/links/output and orderedPPU/MMC5IO/readcount identical. DirectsourceA5 bytes and valid positive-length repeated linked callbacks; no forcedinterrupt or corruptedzero-fragment claim.')


def recipe(raw,image,save):
    r=C.record(raw);at=r['offset'];assert C.inverse(image)==raw and C.compose(image)==image and C.inverse(raw)==raw
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    for original,fn in((raw,C.compose),(image,C.inverse)):
        for i in range(512):
            bad=bytearray(original);bad[at+i]^=1
            try:fn(bad)
            except AssertionError:pass
            else:raise AssertionError(('Foreignpacket',i))
    return dict(passed=True,source_record=r,foreign_packet_rejections=1024,exact_inverse=True,outside512_literal=True,
        HOOK660_literal=True,AUX25_literal=True,EXT466_exact=True,full_bootstrap_readbacks_literal=True)


def runtime(raw,image,save):
    p=C.program();run=F.runner();rows=[]
    with T.context():
        for target in range(16):
            for warm in(False,True):
                a,left=run(raw,p['before'],target,warm,True);b,right=run(image,p['after'],target,warm,True)
                assert a==b,('Runtime32',target,warm,[k for k in a if a[k]!=b[k]])
                rows.append(dict(target=target,warm=warm,parent=left,child=right,saved_cycles=left['cycles']-right['cycles']))
                save(dict(passed=False,rows=rows));print('LITERAL_RUNTIME',target,warm,rows[-1]['saved_cycles'],flush=True)
    return dict(passed=True,cases=32,rows=rows,public_AXYP_SP_exact=True,all8RAM_maps_PPU_CHR_IO_readcount_exact=True,
        every_emitted_EXT_byte_verified=True,logical_Index_Meta_Lower_callback_exact=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stage',choices=('finite_literal','recipe','runtime'),required=True);a=ap.parse_args()
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    image=C.compose(raw);path=a.output/'receipt.json';start=time.monotonic();bindings=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),composer_SHA256=H(Path(C.__file__).read_bytes()),qualifier_SHA256=H(Path(__file__).read_bytes()))
    def save(row):
        outer=json.loads(path.read_bytes());q=outer.get(KEY,{})
        if any(q.get(k)!=v for k,v in bindings.items()):q=dict(stages={})
        q.update(bindings,qualified=False,source_only=True,Mesen=False,ROM_files=0);q['stages'][a.stage]=row;outer[KEY]=q
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n');(Pin.ROOT/'docs/qa/music-literal-inline-qualification-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False));row=globals()[a.stage](raw,image,save);row['seconds']=round(time.monotonic()-start,3);save(row)
    print('LITERAL_GATE',a.stage,row['passed'],row['seconds'],flush=True)


if __name__=='__main__':main()
