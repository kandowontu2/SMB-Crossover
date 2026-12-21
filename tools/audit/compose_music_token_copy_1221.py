"""Within-owner token/copy descendant of the frozen fallthrough reader."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_fetch_fallthrough_1221 as Reader
import music_source_pin_1221 as Pin

H=lambda b:sha256(b).hexdigest()
READER_SHA='9a09198d670eb21845c15ff5780e479a2d34e5b2465044e2f7688b235d3e5545'


def program(raw):
    assert H(Path(Reader.__file__).read_bytes())==READER_SHA
    parent=Reader.program(raw);text=parent['source'];replace=Reader.L.replace
    text=replace(text,'PageMeta:\n lda $2007\n sta $d767,x\n inx\n cpx #25\n bne PageMeta',
        ' ldx #25\nPageMeta:\n lda $2007\n sta $d766,x\n dex\n bne PageMeta')
    text=replace(text,'Extended:\n pha\n tax\n','Extended:\n pha\n stx $da26\n stx $da27\n tax\n')
    text=replace(text,' lda #0\n sta $da26\n sta $da27\n lda #5\n jsr Decode',' lda #5\n jsr Decode')
    text=replace(text,'LegacyRoute:\n tax\n lda #0\n sta $da26\n sta $da27\n sta $da2b\n txa\n pha\n',
        'LegacyRoute:\n stx $da26\n stx $da27\n stx $da2b\n tax\n pha\n')
    text=replace(text,'ReadSite0:\n jsr $d9e1\n cmp #$80\n bcs Match\n tax\n inx\n',
        'ReadSite0:\n jsr $d9e1\n bmi Match\n tax\n')
    text=replace(text,' iny\n dex\n bne Lit\n beq Advance',' iny\n dex\n bpl Lit\n bmi Advance')
    text=replace(text,'Copy:\n lda ($02),y\n sta ($00),y\n iny\n dex\n bne Copy',
        'Copy:\n lda ($02),y\n sta ($00),y\n iny\n dex\n beq Advance\n lda ($02),y\n sta ($00),y\n iny\n dex\n bne Copy')
    after=Reader.L.W.Routes.S.M.assemble(text,{'HOOK':(0xa2ec,660),'EXT':(0xda2c,466),'AUX':(0xd767,25)})
    before=parent['after'];assert{k:len(v)for k,v in after['images'].items()}=={'HOOK':660,'EXT':466,'AUX':24}
    for name in('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld'):
        assert before['symbols'][name]==after['symbols'][name],name
    at=Reader.L.W.Routes.S.M.off(14,0xa2ec);aux=after['images']['AUX'].ljust(25,b'\0')
    records=[(at,before['images']['HOOK'],after['images']['HOOK']),
        (Reader.L.W.EXT,(before['images']['EXT']+before['images']['AUX']).ljust(512,b'\0'),
            (after['images']['EXT']+aux[::-1]).ljust(512,b'\0'))]
    return dict(before=before,after=after,source=text,baseline=Reader.local(raw,parent),records=records)


def local(raw,p,reverse=False):
    out=bytearray(raw)
    for at,old,new in p['records']:
        a,b=(new,old)if reverse else(old,new)
        assert out[at:at+len(a)]==a,('Token/copy exact preimage',at)
        out[at:at+len(b)]=b
    return bytes(out)


def runtime(p,image):
    P=Reader.L.Profile;R,T=P.R,P.T;result=[]
    class CPU(R.CPU):
        def __init__(self,*args,obj,new,**kwargs):
            super().__init__(*args,**kwargs);self.cycletime=list(self.cycletime);self.cycletime[0xce]=6
            self.obj=obj;self.new=new;self.meta_stores=[];self.dispatches=0;self.tokens=0;self.decoder_steps=0
        def step(self):
            m=self.memory;z=self.obj['symbols']
            if m.rawtags[1]==0x8e and self.pc==z['PageMeta']+3:
                self.meta_stores.append((0xd766 if self.new else 0xd767)+self.x)
            if m.rawtags[2]==4 and self.pc==z['Dispatch']:
                assert self.x==(0 if self.new else 25)
                assert sorted(self.meta_stores)==list(range(0xd767,0xd780))and len(self.meta_stores)==25
                assert bytes(m.ram[4][0x1767:0x1780])==self.obj['images']['AUX'].ljust(25,b'\0')
                assert m.ram[4][0x1ff0]==0 and not(m.ppuctrl&128)and self.p&4
                self.dispatches+=1
            if m.rawtags[2]==4 and z['OldDecode']<=self.pc<z['StreamStart']:
                assert not(m.ppuctrl&128)and self.p&4
                self.decoder_steps+=1
            if m.rawtags[2]==4 and self.pc==z['ReadSite0']+3:
                assert bool(self.p&128)==bool(self.a&128);self.tokens+=1
            return super().step()
    def logical(m,obj):
        z=obj['symbols'];data=bytes(m.ram[4][0x1a2c:0x1bfe]);expected=obj['images']['EXT'];mutable=set(range(z['Lower']-0xda2c,z['Lower']-0xda2c+24))
        mutable.add(z['Index']+1-0xda2c)
        for i in range(4):mutable.update((z[f'ReadSite{i}']+1-0xda2c,z[f'ReadSite{i}']+2-0xda2c))
        assert all(a==b or i in mutable for i,(a,b)in enumerate(zip(data,expected)))
        sites=[int.from_bytes(data[z[f'ReadSite{i}']+1-0xda2c:z[f'ReadSite{i}']+3-0xda2c],'little')for i in range(4)]
        return dict(index=m[z['Index']+1],meta=bytes(m[a]for a in range(z['Meta'],z['Meta']+24)).hex(),
            lower=bytes(m[a]for a in range(z['Lower'],z['Lower']+24)).hex(),sites=['Fetch'if a==z['Fetch']else hex(a)for a in sites])
    with T.context():
        seeds={}
        for raw in(p['baseline'],image):
            m=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));m[0x5115]=0x8e;m[0x145]=0x8e;m[0x5116]=4;m[0x7da1]=4;m[0x5113]=0
            m[0x779]=0xa8;m[0x77a]=30;m[0x146]=0;seeds[H(raw)]=m
        for target in range(16):
            for warm in(False,True):
                pair=[];checks=[]
                for new,(code,obj)in enumerate(((p['baseline'],p['before']),(image,p['after']))):
                    m=R.Fork.clone(seeds[H(code)]);m.ram[4][0x1ff0]=m[obj['symbols']['Tags']+target]if warm else 0
                    m[0],m[1],m[2],m[3]=0x37,0x49,0x63,0x85
                    c=CPU(memory=m,pc=obj['symbols']['LoadIfNeeded'],obj=obj,new=bool(new));c.a,c.x,c.y,c.p,c.sp=target,0x39,0x67,0x71,0xd7;c.stPushWord(0x5aff)
                    for _ in range(4000000):
                        if(c.pc,c.sp)==(0x5b00,0xd7):break
                        assert m[c.pc],('BRK',target,c.pc);c.step()
                    else:raise AssertionError(('Load bound',target,c.pc))
                    state=logical(m,obj)if not warm and target else None;ram=[]
                    for bank,data in enumerate(m.ram):
                        data=bytearray(data)
                        if bank==4 and not warm and target:data[0x1a2c:0x1bfe]=bytes(466);data[0x1767:0x1780]=bytes(25)
                        ram.append(H(data))
                    pair.append(dict(regs=[c.a,c.x,c.y,c.p,c.sp],RAM=ram,logical=state,
                        low=H(T.peek(m,0,0x17b)+T.peek(m,0x1d8,0x8000)),maps=list(m.rawtags),lowbank=m.low_bank,
                        PPU=[m.ppuctrl,m.ppu_addr,m.toggle,m.buffer],CHR=list(m.chr_latches),
                        IO=[list(w)for w in m.writes if 0x2000<=w[0]<0x6000],cycles=c.processorCycles))
                    checks.append(dict(dispatches=c.dispatches,token_N_checks=c.tokens,decoder_NMI_off_steps=c.decoder_steps))
                differences=[k for k in pair[0]if k!='cycles'and pair[0][k]!=pair[1][k]]
                assert not differences,('Caller mismatch',target,warm,differences)
                result.append(dict(target=target,warm=warm,cycle_saving=pair[0]['cycles']-pair[1]['cycles'],checks=checks))
                print('TOKEN_COPY_QUALIFIED',target,warm,result[-1]['cycle_saving'],flush=True)
    return dict(passed=True,rows=result,CE_cycles=6,exact_public_AXYP_SP_live_stack_ZP_all_RAM_maps_PPU_CHR_IO=True,
        private_validation='Own EXT code verified except explicit Index/Lower/ReadSite mutable bytes. Logical Index/Meta/Lower/reader targets compare before projecting ownedEXT/AUX.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--qualify',action='store_true');a=ap.parse_args()
    raw,installed=Pin.read();p=program(raw);image=local(p['baseline'],p);assert local(image,p,True)==p['baseline']
    q=dict(source_only=True,installable=False,Mesen=False,ROM_files=0,qualified=False,parent_SHA256=H(p['baseline']),
        canonical_base_SHA256=H(raw),installed_input_SHA256=installed,candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        frozen_reader_source_SHA256=READER_SHA,source=p['source'],sizes={k:len(v)for k,v in p['after']['images'].items()},inverse_exact=True,
        proofs=dict(metadata_X0='Descending25..1 atD766+X writes exactlyD767..<D780. Dispatch has no X writer. Cache0,NMIoff/SEI and complete25 writes checked beforeDispatch.',
            token_N='Fetch finalLDA2007 and D9E1 finalPLA establish N==A7; actual token returns assert that property.',
            incoming_C_dead='Literal reader never consumes incomingC, Advance explicitlyCLC. Match explicitlyCLC before pointerADC. Fetch refill independently definesC before its ADC.',
            literal_X_dead='Advance/Next do not useX; reader only transportsX. Next literalTAX or match ShortTAX definesX. Actual bank-end callers reloadtag viaTAX or enter secondOldDecode with same dead-until-token contract. Loaded PLA/TAX and public savedX restore terminate lifetime.',
            NMI_lifetime='Decoder executes only with hardwareNMIoff and SEI (every reached instruction checked). At restore, PopZ setsX4 before the same publisher; therefore enablingNMI cannot expose literal privateFF. PublicX restores beforePLP/IRQ admission.',
            copy='Forward overlap retained; Y advances once per output; odd/even cases endX0. All readers and mutable code stayRAM4; no additionalallocation.'),
        records=[dict(offset=at,before=old.hex(),after=new.hex())for at,old,new in p['records']])
    if a.qualify:q['runtime']=runtime(p,image);q['qualified']=True
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_token_copy_1221']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if a.qualify:(Reader.L.Profile.C.ROOT/'docs/qa/music-token-copy-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('TOKEN_COPY_LAYOUT',q['sizes'],q['qualified'],flush=True)


if __name__=='__main__':main()
