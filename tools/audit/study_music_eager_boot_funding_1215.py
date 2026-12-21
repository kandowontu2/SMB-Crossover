"""Unallocated semantic compaction of the existing full eager A62 constructor."""
from pathlib import Path
from hashlib import sha256
import argparse,json
from unittest.mock import patch
import audit_jay_pre_lives_constructors_1215 as P
import compose_sunny_events_1212 as S
import study_boot_splash_layout_1214 as Splash

H=lambda b:sha256(b).hexdigest()


def replace(text,old,new):
    assert text.count(old)==1,old
    return text.replace(old,new,1)


def program():
    a=S.Cache.RomBoot.Compact.Base.Prior.Compiler.Joint.Kirby.V1.assemble
    before=S.boot_component((83,89,11,3));text=before['source']
    splash=Splash.Host.assemble(Splash.CORE+Splash.INIT,{'CORE':(0xda65,155),'INIT':(0xdb00,256)})
    text=replace(text,'jsr $d900\n',f"jsr ${splash['symbols']['Setup']:04x}\n")
    original=a(S.Cache.RomBoot.Compact.Base.Prior.Compiler.Joint.declarations(before['imports'])+text,{'SY_ROM_BOOT':(0xa154,289)})if 'imports'in before else None
    # boot_component uses these exact imports but does not expose them.
    b=S.Cache.RomBoot.Fields.W.Symbols.bundle()
    imports={name:S.Cache.RomBoot.Fields.W.address(b,name)for name in('CurrentBankC','Mirror_PPUCTRL','Mirror_PPUMASK','ReloadCHRBank','HorizontalScroll','VerticalScroll','X5PublishChr')}
    declarations=S.Cache.RomBoot.Compact.Base.Prior.Compiler.Joint.declarations(imports)
    original=a(declarations+text,{'SY_ROM_BOOT':(0xa154,289)})
    text=replace(text,'php\nsei\npha\ntxa\npha\ntya\npha','php\nsei\ntya\npha')
    text=replace(text,'SyRegisters:\npla\ntay\npla\ntax\npla\nplp','SyRegisters:\npla\ntay\nplp')
    first=text.index('lda $dff0\n');last=text.index('SyCold:\n')
    text=text[:first]+'''ldx #3
SyCookie:
lda $dff0,x
cmp Cookie,x
bne SyCold
dex
bpl SyCookie
jmp SyWarm
'''+text[last:]
    first=text.index('jsr SyReadReset\n');last=text.index('lda $d800\n')
    text=text[:first]+'''jsr SyReadReset
lda #0
sta $00
clv
SyPass:
lda #$78
sta $01
ldx #4
SyCopyPage:
ldy #0
SyCopyByte:
lda $2007
bvs SyCompare
sta ($00),y
bvc SyNextByte
SyCompare:
cmp ($00),y
bne SyRestore
SyNextByte:
iny
bne SyCopyByte
inc $01
dex
bne SyCopyPage
bvs SyVerified
jsr SyReadReset
bit PassFlag
bvs SyPass
SyVerified:
'''+text[last:]
    text=replace(text,'lda $d800\ncmp #$a2\nbne SyRestore\nlda $d801\nbne SyRestore','lda $d800\neor #$a2\nora $d801\nbne SyRestore')
    text=replace(text,'lda #4\nsta CurrentBankC\nsta $5116','lda #4\njsr $80c2')
    assert text.count('pla\nsta CurrentBankC\nsta $5116')==2
    text=text.replace('pla\nsta CurrentBankC\nsta $5116','pla\njsr $80c2')
    text+='Cookie: .byte $53,$59,$0b,$03\nPassFlag: .byte $40\n'
    compact=a(declarations+text,{'SY_ROM_BOOT':(0xa154,289)})
    return dict(before=original,after=compact,source=text,imports=imports)


def qualify(raw,program):
    old=program['before']['images']['SY_ROM_BOOT'];new=program['after']['images']['SY_ROM_BOOT']
    image=bytearray(raw);at=16+62*8192+0x154
    assert raw[at+len(old):at+289]==bytes([234])*(289-len(old))
    image[at:at+289]=new.ljust(289,b'\xea');image=bytes(image)
    R,T,N=P.R,P.T,P.N
    assert raw[16+126*8192+0xc2:16+126*8192+0xc2+7]==bytes.fromhex('8da17d8d165160')
    class Bus(R.Bus):
        def __getitem__(self,addr):
            value=super().__getitem__(addr)
            if addr==0x2007 and self.test_fault is not None and self.ppu_reads==self.test_fault:value^=1
            return value
    seeds={}
    for code in(raw,image):
        m=Bus(dict(T.W.Symbols.bundle(),raw=code));m.test_fault=None
        seeds[H(code)]=m
    def run(code,cookie,status,visible,fault=None):
        m=R.Fork.clone(seeds[H(code)]);m.test_fault=fault;m.raw_page(1,0xbe);m[0x145]=0xbe
        m.raw_page(2,0xe1);m[0x7da1]=0xe1;m.ram[4][0x1ff0:0x1ff4]=cookie
        m[0x7c4]=0xa5;m[0x779]=0xa8;m[0x77a]=30 if visible else 6;m[0x146]=0
        m[0],m[1]=0x37,0x49;m.ppu_reads=0
        c=R.CPU(memory=m,pc=0xa154);c.a,c.x,c.y,c.p,c.sp=0x85,0x39,0x67,status,0xd7;c.stPushWord(0x5aff)
        for _ in range(8000000):
            if(c.pc,c.sp)==(0x5b00,0xd7):break
            assert m[c.pc],('Eager constructor BRK',c.pc)
            c.step()
        else:raise AssertionError('Eager constructor bound')
        # 0100..<017B contains live SHORTRAM and FarCall SMC. Only the
        # actual stack arena017B..SP is dead below the returned live frame.
        low=P.T.peek(m,0,0x17b)+P.T.peek(m,0x1d8,0x8000)
        return dict(regs=[c.a,c.x,c.y,c.p,c.sp],cycles=c.processorCycles,low_SHA256=H(low),
            all_RAM_SHA256=[H(b)for b in m.ram],maps=m.rawtags,low=m.low_bank,
            PPU=[m.ppuctrl,m.ppu_addr,m.toggle,m.buffer],reads=m.ppu_reads,
            IO=[v for v in m.writes if 0x2000<=v[0]<0x6000])
    cases=[]
    with T.context():
        for typ,cookie,visible,statuses in(('warm',bytes.fromhex('53590b03'),True,range(256)),('visible_refusal',bytes.fromhex('63590b03'),True,range(256)),('cold',bytes.fromhex('00590b03'),False,(0x31,0x74))):
            saves=[]
            for status in statuses:
                pair=[run(code,cookie,status,visible)for code in(raw,image)]
                assert {k:v for k,v in pair[0].items()if k!='cycles'}=={k:v for k,v in pair[1].items()if k!='cycles'},(typ,status,pair)
                saves.append(pair[0]['cycles']-pair[1]['cycles'])
            cases.append(dict(kind=typ,cases=len(saves),cycle_savings=sorted(set(saves))))
            print('EAGER_BOOT_QUALIFIED',typ,len(saves),sorted(set(saves)),flush=True)
        faults=[]
        for n in(2,1025,1027,1538,2050):
            pair=[run(code,bytes.fromhex('00590b03'),0x71,False,n)for code in(raw,image)]
            assert {k:v for k,v in pair[0].items()if k!='cycles'}=={k:v for k,v in pair[1].items()if k!='cycles'},('fault',n,pair)
            faults.append(dict(read=n,reads=pair[0]['reads'],exact_public_state=True))
    return dict(passed=True,cases=cases,fault_readbacks=faults,exact_AXYP_SP_live_stack_ZP_all_RAM_maps_PPU_IO=True,
        constructor_only=True,candidate_SHA256=H(image),ROM_files=0,new_allocation=False)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--qualify',action='store_true');a=p.parse_args()
    raw=S.ROM.read_bytes();q=program();old=q['before']['images']['SY_ROM_BOOT'];new=q['after']['images']['SY_ROM_BOOT']
    at=16+62*8192+0x154;assert raw[at:at+len(old)]==old
    receipt=dict(layout_only=True,allocation_granted=False,source_only=True,installable=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),owned_span=[62,0xa154,0xa275],
        before_bytes=len(old),after_bytes=len(new),released_within_existing289=289-len(new),
        before_SHA256=H(old),after_SHA256=H(new),after_symbols=q['after']['symbols'],source=q['source'],imports=q['imports'],
        exact_preimage=True,qualification='Layout only; full warm/cold/failure public comparison required before funding any child. Full eager bootstrap is retained.')
    if a.qualify:receipt['public_comparison']=qualify(raw,q)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_eager_boot_funding_1215']=receipt
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    if a.qualify:(S.ROOT/'docs/qa/music-eager-boot-funding-1215.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')
    print('EAGER_BOOT_FUNDING',len(old),len(new),289-len(new),flush=True)


if __name__=='__main__':main()
