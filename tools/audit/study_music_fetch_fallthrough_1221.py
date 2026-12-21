"""Small cold-reader speedup; preserve actual loader outputs and public ABI."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_page_wait_layout_1215 as L
import music_source_pin_1221 as Pin
from verify_native_relocation import NesMPU

H=lambda b:sha256(b).hexdigest()


def program(raw):
    text,layout,before=L.current_source(raw);replace=L.replace
    text=replace(text,'Index: .byte 0\n','')
    text=replace(text,' ldx Index\n','Index:\n ldx #0\n')
    text=text.replace(' sta Index\n',' sta Index+1\n').replace(' inc Index\n',' inc Index+1\n')
    text=replace(text,'Fetch:\n lda $da26\n bne ReadByte\n lda $da27\n bne BorrowHigh\n',
        '''Fetch:
 lda $da26
 beq CheckHigh
ReadByte:
 dec $da26
 lda $2007
 rts
CheckHigh:
 lda $da27
 beq Refill
 dec $da27
 jmp ReadByte
Refill:
''')
    text=replace(text,'Read:\n lda $da26\n bne ReadByte\nBorrowHigh:\n dec $da27\nReadByte:\n dec $da26\n lda $2007\n rts','Read:\n jmp Fetch')
    after=L.W.Routes.S.M.assemble(text,dict(layout,EXT=(0xda2c,512)))
    return dict(before=before,after=after,source=text,
        fits=len(after['images']['EXT'])<=466 and len(after['images']['AUX'])<=25)


def local(raw,q,reverse=False):
    old=(q['before']['images']['EXT']+q['before']['images']['AUX']).ljust(512,b'\0')
    new=(q['after']['images']['EXT']+q['after']['images']['AUX']).ljust(512,b'\0')
    before,after=(new,old)if reverse else(old,new)
    assert raw[L.W.EXT:L.W.EXT+512]==before
    image=bytearray(raw);image[L.W.EXT:L.W.EXT+512]=after
    return bytes(image)


def finite(q):
    class Memory(list):
        def __getitem__(self,at):
            if at==0x2007:
                value=self.input[self.reads];self.reads+=1;return value
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if hasattr(self,'io')and isinstance(at,int)and 0x2000<=at<0x6000:self.io.append((at,value))
            return super().__setitem__(at,value)
    models=[]
    for i,obj in enumerate((q['before'],q['after'])):
        m=Memory([0]*65536)
        for name,start in(('EXT',0xda2c),('AUX',0xd767)):m[start:start+len(obj['images'][name])]=obj['images'][name]
        models.append((m,obj,i))
    def run(model,low,high,status,index=0,meta=0,refill=False,length=1):
        m,obj,i=model;z=obj['symbols'];m[0xda26]=low;m[0xda27]=high
        m[z['Index']+(1 if i else 0)]=index;m[z['Meta']+index]=meta;m[z['Lower']+index]=71
        m.input=[0,length&255,length>>8,77,3,0xb9]if refill and index>=16 else[0,0xb9]if refill else[0xb9]
        m.reads=0;m.io=[];c=NesMPU(memory=m,pc=z['Fetch']);c.a,c.x,c.y,c.p,c.sp=0x85,0x39,0x67,status,0xd7;c.stPushWord(0x5aff)
        for _ in range(200):
            if(c.pc,c.sp)==(0x5b00,0xd7):break
            c.step()
        else:raise AssertionError('Fetch finite bound')
        return dict(regs=[c.a,c.x,c.y,c.p,c.sp],count=[m[0xda26],m[0xda27]],index=m[z['Index']+(1 if i else 0)],
            meta=m[z['Meta']+index],lower=m[z['Lower']+index],reads=m.reads,IO=m.io,cycles=c.processorCycles)
    cases=0;hot=set();slow=set();refills=0
    def compare(args,kind):
        nonlocal cases,refills
        pair=[run(model,*args)for model in models]
        assert {k:v for k,v in pair[0].items()if k!='cycles'}=={k:v for k,v in pair[1].items()if k!='cycles'},(kind,args,pair)
        cases+=1;saving=pair[0]['cycles']-pair[1]['cycles']
        if kind=='hot':hot.add(saving)
        elif kind=='borrow':slow.add(saving)
        else:refills+=1
    for status in range(256):
        for high in range(4):
            for low in range(1,256):compare((low,high,status),'hot')
        for high in range(1,4):compare((0,high,status),'borrow')
    print('FETCH_FAST_CASES',cases,sorted(hot),sorted(slow),flush=True)
    for index in range(24):
        for upper in range(4):
            for offset in range(0,1024,32):
                meta=(offset>>5)*4+upper;available=1024-offset-4
                for length in sorted({1,min(255,available),available}):
                    for status in(0x30,0x31,0x74,0xfd):compare((0,0,status,index,meta,True,length),'refill')
    return dict(passed=True,cases=cases,refill_cases=refills,hot_cycle_saving=sorted(hot),borrow_cycle_saving=sorted(slow),
        exact_AXYP_SP_counters_index_links_ordered_IO=True)


def runtime(raw,image,q):
    P=L.Profile;R,T=P.R,P.T;rows=[]
    def logical(m,obj,new):
        z=obj['symbols'];start=0xda2c;data=bytes(m.ram[4][0x1a2c:0x1a2c+466]);expected=obj['images']['EXT'];allowed=set()
        allowed.update(range(z['Lower']-start,z['Lower']-start+24))
        if new:allowed.add(z['Index']+1-start)
        for i in range(4):allowed.update((z[f'ReadSite{i}']+1-start,z[f'ReadSite{i}']+2-start))
        assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(data,expected))),'Unexpected code mutation'
        sites=[int.from_bytes(data[z[f'ReadSite{i}']+1-start:z[f'ReadSite{i}']+3-start],'little')for i in range(4)]
        return dict(index=m[z['Index']+(1 if new else 0)],meta=bytes(m[a]for a in range(z['Meta'],z['Meta']+24)).hex(),
            lower=bytes(m[a]for a in range(z['Lower'],z['Lower']+24)).hex(),sites=['Fetch'if v==z['Fetch']else hex(v)for v in sites])
    with T.context():
        seeds={}
        for code in(raw,image):
            m=R.Bus(dict(T.W.Symbols.bundle(),raw=code));m[0x5115]=0x8e;m[0x145]=0x8e;m[0x5116]=4;m[0x7da1]=4
            m[0x5113]=0;m[0x779]=0xa8;m[0x77a]=30;m[0x146]=0;seeds[H(code)]=m
        for target in range(16):
            for warm in(False,True):
                pair=[]
                for new,(code,obj)in enumerate(((raw,q['before']),(image,q['after']))):
                    m=R.Fork.clone(seeds[H(code)]);tag=m[obj['symbols']['Tags']+target]
                    m.ram[4][0x1ff0]=tag if warm else 0
                    m[0],m[1],m[2],m[3]=0x37,0x49,0x63,0x85
                    c=R.CPU(memory=m,pc=obj['symbols']['LoadIfNeeded']);c.a,c.x,c.y,c.p,c.sp=target,0x39,0x67,0x71,0xd7;c.stPushWord(0x5aff)
                    for _ in range(4000000):
                        if(c.pc,c.sp)==(0x5b00,0xd7):break
                        assert m[c.pc],('BRK',target,new,c.pc);c.step()
                    else:raise AssertionError(('Load bound',target,new))
                    state=logical(m,obj,bool(new))if not warm and target else None
                    ram=[]
                    for bank,data in enumerate(m.ram):
                        data=bytearray(data)
                        if bank==4 and not warm and target:
                            data[0x1a2c:0x1bfe]=bytes(466);data[0x1767:0x1780]=bytes(25)
                        ram.append(H(data))
                    low=T.peek(m,0,0x17b)+T.peek(m,0x1d8,0x8000)
                    pair.append(dict(regs=[c.a,c.x,c.y,c.p,c.sp],low=H(low),RAM=ram,logical=state,maps=list(m.rawtags),lowbank=m.low_bank,
                        PPU=[m.ppuctrl,m.ppu_addr,m.toggle,m.buffer],CHR=list(m.chr_latches),
                        IO=[list(w)for w in m.writes if 0x2000<=w[0]<0x6000],cycles=c.processorCycles))
                assert {k:v for k,v in pair[0].items()if k!='cycles'}=={k:v for k,v in pair[1].items()if k!='cycles'},('Loader mismatch',target,warm,[k for k in pair[0]if k!='cycles'and pair[0][k]!=pair[1][k]])
                saving=pair[0]['cycles']-pair[1]['cycles'];rows.append(dict(target=target,warm=warm,cycle_saving=saving))
                print('FETCH_LOAD_QUALIFIED',target,warm,saving,flush=True)
    return dict(passed=True,rows=rows,exact_AXYP_SP_live_stack_ZP_all_public_RAM_maps_PPU_CHR_IO=True,
        private_projection='Every emitted EXT byte validated except explicit Index/ReadSite/Lower SMC/data. Logical index, all24 Meta/Lower bytes and four reader targets compare exactly; only then project complete ownedEXT/AUX.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--qualify',action='store_true');a=p.parse_args()
    raw,installed=Pin.read();q=program(raw)
    result=dict(layout_only=True,source_only=True,installable=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),installed_input_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),
        source=q['source'],before_sizes={k:len(v)for k,v in q['before']['images'].items()},
        after_sizes={k:len(v)for k,v in q['after']['images'].items()},fits_existing_runtime=q['fits'],
        new_symbols=q['after']['symbols'],qualification=False,
        scope='Fallthrough nonzero-low byte fetch; private index becomes SMC. No staging, new allocations or new wait behavior.')
    if a.qualify:
        assert q['fits']and q['before']['images']['HOOK']==q['after']['images']['HOOK']
        image=local(raw,q);assert local(image,q,True)==raw
        result['finite']=finite(q);result['runtime']=runtime(raw,image,q);result['qualification']=True
        result['candidate_SHA256']=H(image);result['inverse_exact']=True
        result['source_record']=dict(offset=L.W.EXT,before=(q['before']['images']['EXT']+q['before']['images']['AUX']).ljust(512,b'\0').hex(),
            after=(q['after']['images']['EXT']+q['after']['images']['AUX']).ljust(512,b'\0').hex())
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_fetch_fallthrough_1221']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if a.qualify:(L.Profile.C.ROOT/'docs/qa/music-fetch-fallthrough-1221.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('FETCH_FALLTHROUGH_LAYOUT',result['after_sizes'],q['fits'],flush=True)


if __name__=='__main__':main()
