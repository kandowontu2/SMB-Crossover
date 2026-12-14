"""Stage the shared decoder at reset; defer full Sunny/Zelda scores to owners.

The minimal header is decoder readiness only, with cache tag zero. This layer
is not delivery qualified until all Music Test/SFX Test ensure paths pass.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
import argparse,json
from collections import Counter
from unittest.mock import patch
import component_sunny_rom_boot_1212 as Old

H=lambda b:sha256(b).hexdigest()
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
START,END=Old.START,Old.END
AT=16+62*8192+(START&8191)

@lru_cache(None)
def program():
    old=Old.SOURCE.replace('cmp #6\nbne SyCold','cmp #11\nbne SyCold').replace('cmp #1\nbne SyCold','cmp #3\nbne SyCold')
    source=old
    save='php\nsei\npha\ntxa\npha\ntya\npha'
    assert source.count(save)==1
    source=source.replace(save,'php\nsei\ntya\npha')
    restore='SyRegisters:\npla\ntay\npla\ntax\npla\nplp'
    assert source.count(restore)==1
    source=source.replace(restore,'SyRegisters:\npla\ntay\nplp')
    check=old[old.index('lda $dff0\n'):old.index('SyCold:\n')]
    source=source.replace(check,'''ldx #3
SyCheckCookie:
lda $dff0,x
cmp SyFullCookie,x
bne SyCold
dex
bpl SyCheckCookie
jmp SyWarm
''')
    needle='jsr $d900\nSyRestore:'
    assert source.count(needle)==1
    source=source.replace(needle,'''ldx #3
SyPublishDecoderReady:
lda SyFullCookie,x
sta $dff0,x
dex
bne SyPublishDecoderReady
stx $dff0
stx $5113
lda $6002
cmp #23
beq SyFullCold
cmp #4
bne SyRestore
SyFullCold:
jsr $d900
SyRestore:''')
    source+='SyFullCookie: .byte $53,$59,$0b,$03\n'
    bundle=Old.Fields.W.Symbols.bundle()
    names=('CurrentBankC','Mirror_PPUCTRL','Mirror_PPUMASK','ReloadCHRBank','HorizontalScroll','VerticalScroll','X5PublishChr')
    imports={name:Old.Fields.W.address(bundle,name)for name in names}
    a=Old.Compact.Base.Prior.Compiler.Joint.Kirby.V1
    declarations=Old.Compact.Base.Prior.Compiler.Joint.declarations(imports)
    before=a.assemble(declarations+old,{'SY_ROM_BOOT':(START,END-START)})
    after=a.assemble(declarations+source,{'SY_ROM_BOOT':(START,END-START)})
    return dict(before=before['images']['SY_ROM_BOOT'].ljust(END-START,b'\xea'),
        after=after['images']['SY_ROM_BOOT'].ljust(END-START,b'\xea'),
        source=source,symbols=after['symbols'],instructions=after['instructions'],imports=imports,
        before_used=len(before['images']['SY_ROM_BOOT']),used=len(after['images']['SY_ROM_BOOT']))

def transform(raw,reverse=False):
    p=program();before,after=(p['after'],p['before'])if reverse else(p['before'],p['after'])
    actual=raw[AT:AT+len(before)]
    if actual==after:return bytes(raw)
    assert actual==before,('A62 constructor binding',H(actual),H(before))
    result=bytearray(raw);result[AT:AT+len(after)]=after
    return bytes(result)
def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    image=transform(raw,True)
    if expected_parent is not None:assert H(image)==expected_parent
    return image

def constructor(raw,owner,cookie=None,status=0x71):
    import study_cf_main_hot_lag_1214 as Hot
    T=Hot.Main.T
    with patch.object(Hot,'boot_banks',lambda unused:(tuple(bytes([0x5a])*8192 for _ in range(4)),{})):
        m=Hot.Bus64(dict(T.W.Symbols.bundle(),raw=raw))
    m.raw_page(1,0xbe);m.raw_page(2,0xce)
    m[0x145]=0xbe;m[0x7da1]=0xce
    for at,value in((0x6002,owner),(0x779,0xa0),(0x77a,0),(0x146,0),(0,0x37),(1,0x49)):
        m[at]=value
    if cookie is not None:m.ram[4][0x1ff0:0x1ff4]=cookie
    c=Hot.Boot.NesMPU(memory=m,pc=START);c.a=0x85;c.x=0x39;c.y=0x67;c.p=status;c.sp=0xd7
    c.stPushWord(0x5aff);minimum=c.sp;head=Counter()
    for steps in range(8000000):
        if(c.pc,c.sp)==(0x5b00,0xd7):break
        minimum=min(minimum,c.sp)
        head[(m.rawtags[(c.pc-0x8000)//8192]if c.pc>=0x8000 else -1,c.pc)]+=1
        assert m[c.pc],('constructor BRK',hex(c.pc),c.sp,m.rawtags)
        c.step()
    else:raise AssertionError(('constructor bound',hex(c.pc),c.sp))
    assert (c.a,c.x,c.y,c.sp)==(0,255,0x67,0xd7),(c.a,c.x,c.y,c.sp)
    assert c.p&0x7d==(status|0x80)&0x7d,(c.p,status)
    assert m.rawtags[1:3]==[0xbe,0xce] and m.low_bank==0
    assert (m[0],m[1],m[0x779],m[0x77a],m.ppuctrl)==(0x37,0x49,0xa0,0,0xa0)
    assert bytes(m[0x5fb8:0x5fc0])==bytes(8)
    return m,dict(owner=owner,cycles=c.processorCycles,steps=steps,minimum_SP=minimum,
        result=[c.a,c.x,c.y,c.p,c.sp],PPUDATA_reads=m.ppu_reads,
        D900_entries=head[4,0xd900],cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
        RAM4_7_SHA256=[H(v)for v in m.ram[4:8]])

def qualify_constructor(raw,image):
    baseline,brow=constructor(raw,0)
    rows=[];minimal=None
    for owner in(0,23,4,31):
        model,row=constructor(image,owner);rows.append(row)
        if owner in(23,4):
            assert tuple(map(bytes,model.ram[4:8]))==tuple(map(bytes,baseline.ram[4:8])),[(bank,hex(i),x,y)for bank in range(4,8)for i,(x,y)in enumerate(zip(model.ram[bank],baseline.ram[bank]))if x!=y][:15]
            assert row['D900_entries']==1 and row['PPUDATA_reads']==brow['PPUDATA_reads']
        else:
            assert row['D900_entries']==0 and row['PPUDATA_reads']==2050
            assert bytes(model.ram[4][0x1800:0x1c00])==raw[1048592+743*1024:1048592+744*1024]
            assert bytes(model.ram[4][0x1ff0:0x1ff4])==bytes.fromhex('00590b03')
            assert all(bytes(v)==bytes([0x5a])*8192 for v in model.ram[5:8])
            assert bytes(model.ram[4][:0x1800])==bytes([0x5a])*0x1800
            minimal=tuple(map(bytes,model.ram[4:8]))
    full=bytes.fromhex('53590b03');flags=[]
    for status in range(256):
        a,old=constructor(raw,0,full,status);b,new=constructor(image,0,full,status)
        assert old['result']==new['result']
        assert bytes(a[:0x100])==bytes(b[:0x100]) and bytes(a[0x200:0x8000])==bytes(b[0x200:0x8000])
        assert tuple(map(bytes,a.ram))==tuple(map(bytes,b.ram)) and a.rawtags==b.rawtags
        assert old['PPUDATA_reads']==new['PPUDATA_reads']==0
        flags.append(old['cycles']-new['cycles'])
    return dict(passed=True,baseline=brow,cold_rows=rows,warm_all256P_cases=len(flags),
        warm_cycle_saving_histogram=dict(Counter(flags)),
        preserved='Public AXYP/SP, callerZP00/01, low5113/A/C maps, PPUCTRL, existing complete 1KiB copy/readback, full4byte warm predicate, original8globalclears. Fullowners retain exact all4banks and PPUDATAreads.',
        minimal_ready_header='00/59/0B/03; tag zero prevents false Sunny warm acceptance; bytes1/2 satisfy current generic cache admission.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--constructor',action='store_true');a=ap.parse_args()
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image,H(raw))==raw and compose(image)==image
    p=program();q=dict(passed=False,source_composed=True,MusicTest_ensure_closed=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        used=p['used'],owned_bytes=END-START,before_used=p['before_used'],imports=p['imports'],
        symbols=p['symbols'],source=p['source'],before_SHA256=H(p['before']),after_SHA256=H(p['after']),
        scope='Source composition only. Hold pending actual constructor/normal producer tests and all Sunny/Zelda Music/SFX Test cold ensure paths.',
        changed_scope=dict(physical_PRG=62,CPU_half_open=[START,END]),ROM_files=0,Mesen=False)
    if a.constructor:q['constructor']=qualify_constructor(raw,image)
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes());allq['lazy_music_boot_1214']=q
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
    print(json.dumps({k:q[k]for k in('candidate_SHA256','used','owned_bytes','imports','symbols')},separators=(',',':')))
if __name__=='__main__':main()
