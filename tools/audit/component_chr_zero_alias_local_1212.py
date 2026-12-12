"""Self-funded A62 wide-CHR publisher prototype; no cartridge file writer.

Reassemble the exact current 418-byte wide body, then replace that body only.
Legacy publication, the slot0 mapper shim, every other bank and CHR byte stay
literal.  The retired remainder is conditional executable space, not a grant.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import traceback
from verify_native_relocation import NesMPU
import prototype_chr_zero_alias_1212 as Prior

ROOT,H,ROM,PIN=Prior.ROOT,Prior.H,Prior.ROM,Prior.PIN
OUT=ROOT/'build/chr-zero-alias-local-1212/receipt.json'
START,END,BANK=0xa0d3,0xa275,62
CONSTANTS=dict(CurrentCHRBank=0x147,X5ChrMode=0x73e0,ChrPhysicalMap=0xee36,
    SsChrActive=0x7e05,SsChrPhysical=0x7e06,X5SpecialChrUpper=0x73ec,
    InvHudActive=0x7d9e,InvHudPhysical=0x7d9f,X5HudChrUpper=0x73ed)
SOURCE=ROOT/'src/mmc5_expanded.s'

NEW='''
.segment "LOCAL"
ZaLocalWide:
php
txa
pha
ldx #0
ZaLoop:
cpx #4
beq ZaSpecial4
cpx #8
beq ZaSpecial8
ZaMode:
lda X5ChrMode,x
bpl ZaLegacy
cpx #0
bne ZaDirect
cmp #$84
beq ZaSpecial0
cmp #$85
beq ZaSpecial0
ZaDirect:
and #3
sta $5130
cmp #1
beq ZaUpper1
cmp #2
bne ZaOriginal
lda CurrentCHRBank,x
beq ZaAlias
cmp #7
beq ZaAlias
cmp #11
beq ZaAlias
cmp #155
beq ZaAlias
cmp #223
bne ZaStore
ZaAlias:
lda #0
sta $5130
lda #21
jmp ZaStore
ZaUpper1:
lda CurrentCHRBank,x
cmp #255
beq ZaAlias
bne ZaStore
ZaOriginal:
lda CurrentCHRBank,x
jmp ZaStore
ZaSpecial0:
jsr $a9c0
jmp ZaStore
ZaSpecial4:
ldy SsChrActive
beq ZaMode
lda X5SpecialChrUpper
and #3
sta $5130
lda SsChrPhysical
jmp ZaStore
ZaSpecial8:
ldy InvHudActive
beq ZaMode
lda X5HudChrUpper
and #3
sta $5130
lda InvHudPhysical
jmp ZaStore
ZaLegacy:
lda #0
sta $5130
lda CurrentCHRBank,x
tay
lda ChrPhysicalMap,y
ZaStore:
sta $5120,x
inx
cpx #12
beq ZaDone
jmp ZaLoop
ZaDone:
lda #0
sta $5130
pla
tax
plp
; Recompute the old final value without mapper writes or scratch.  Slot11
; legacy sets Y to its logical selector; direct leaves the real prior Y.
lda X5ChrMode+11
bmi ZaReturnDirect
ldy CurrentCHRBank+11
lda ChrPhysicalMap,y
rts
ZaReturnDirect:
lda CurrentCHRBank+11
rts
'''


@lru_cache(None)
def program():
    raw=ROM.read_bytes();assert H(raw)==PIN
    Prior.locate(raw)
    text=SOURCE.read_text(encoding='utf-8')
    old=text.split('X5WidePublication:\n',1)[1].split('; Called only while',1)[0]
    old='X5WidePublication:\n'+old
    needle='X5Direct0:\n  and #3\n  sta $5130\n  lda CurrentCHRBank+0\n'
    assert old.count(needle)==1
    old=old.replace(needle,'X5Direct0:\n  jsr $a9c0\n  jmp X5Write0\n  .byte $ea,$ea\n')
    asm=Prior.Compiler.Joint.Kirby.V1.assemble
    decl=Prior.Compiler.Joint.declarations(CONSTANTS)
    a=asm(decl+'.segment "LOCAL"\n'+old,{'LOCAL':(START,END-START)})
    before=raw[16+BANK*8192+START-0xa000:16+BANK*8192+END-0xa000]
    assert len(a['images']['LOCAL'])==len(before)==418
    assert a['images']['LOCAL']==before,'Source-backed current wide publisher mismatch'
    p=asm(decl+NEW,{'LOCAL':(START,END-START)})
    assert len(p['images']['LOCAL'])<300
    bank=raw[16+BANK*8192:16+(BANK+1)*8192]
    needle=bytes.fromhex('adee73f0034cd3a0')
    found=[i for i in range(len(bank))if bank[i:i+len(needle)]==needle]
    assert len(found)==1,found
    # These labels are local to this source file. No other source exports or
    # references a retired per-slot label; this does not establish arbitrary
    # numeric/farcall target closure in every copied execution image.
    local_names=[k for k in a['symbols']if k.startswith(('X5Direct','X5Write','X5Default'))]
    refs=[]
    for path in (ROOT/'src').rglob('*'):
        if path==SOURCE or path.suffix.lower()not in('.s','.inc'):continue
        other=path.read_text(encoding='utf-8',errors='replace')
        for name in local_names:
            if name in other:refs.append([str(path.relative_to(ROOT)),name])
    assert not refs,refs
    p.update(slots={'LOCAL':(START,END-START)},before=before,old_source=old,
        old_symbols=a['symbols'],publisher=0xa000+found[0],source=NEW,
        retired=(START+len(p['images']['LOCAL']),END),local_source_references=refs,
        original_body_SHA256=H(before),original_instructions=a['instructions'])
    return p


def plan(raw):
    raw=bytes(raw);assert H(raw)==PIN
    p=program();blob=p['images']['LOCAL']
    after=blob+b'\xea'*(END-START-len(blob));at=16+BANK*8192+START-0xa000
    assert raw[at:at+len(after)]==p['before']
    return (dict(bank=BANK,PC=START,offset=at,before=p['before'],after=after),)


def compose(raw):
    image=bytearray(raw)
    for row in plan(raw):image[row['offset']:row['offset']+len(row['after'])]=row['after']
    return bytes(image)


def inverse(image):
    p=program();raw=bytearray(image);at=16+BANK*8192+START-0xa000
    after=p['images']['LOCAL']+b'\xea'*(END-START-len(p['images']['LOCAL']))
    assert raw[at:at+len(after)]==after
    raw[at:at+len(after)]=p['before'];assert H(raw)==PIN
    return bytes(raw)


class Arena(Prior.Arena):
    def __init__(self,raw,p,new=False):
        super().__init__(raw,dict(images={},rows=[],slots={}),False)
        list.__setitem__(self,slice(0xe000,0x10000),raw[16+127*8192:16+128*8192])
        if new:
            blob=p['images']['LOCAL'];list.__setitem__(self,slice(START,END),blob+b'\xea'*(END-START-len(blob)))
        self.reads=[]
    def __getitem__(self,at):
        if isinstance(at,int)and hasattr(self,'reads'):self.reads.append(at)
        return super().__getitem__(at)


def execute(m,pc,flags,x,y,sp):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=0x69,x,y,flags,sp
    c.stPushWord(0x7aff);low=c.sp
    for _ in range(1500):
        if(c.pc,c.sp)==(0x7b00,sp):break
        low=min(low,c.sp);assert m[c.pc]!=0,('BRK',hex(c.pc));c.step()
    else:raise AssertionError(('CPU bound',hex(c.pc)))
    return c,low


def verify(raw,p):
    old,new=Arena(raw,p),Arena(raw,p,True);stats=Counter();cost=Counter();read_out=set();minimum=255
    chrdata=raw[Prior.CHR:];seed=bytes((i*73+37)&255 for i in range(256))
    def case(modes,lows,flags=0x65,special=(0,0,0,0,0,0),public=True,wide=1):
        nonlocal minimum
        sp=0x81+((flags*19+lows[0])%100);x=(flags*37+lows[5])&255;y=(flags*53+lows[7])&255
        for m in(old,new):
            list.__setitem__(m,slice(0x100,0x200),seed)
            list.__setitem__(m,slice(Prior.CURRENT,Prior.CURRENT+12),lows)
            list.__setitem__(m,slice(Prior.MODE,Prior.MODE+12),modes)
            for at,v in zip((0x7e05,0x7e06,0x73ec,0x7d9e,0x7d9f,0x73ed),special):list.__setitem__(m,at,v)
            list.__setitem__(m,0x73ee,wide)
            m.io=[];m.writes=[];m.reads=[];m.high=3;m.banks=[(n*71+flags)&1023 for n in range(12)]
        live=bytes(old[0x100+sp+1:0x200]);smc=bytes(old[Prior.SMC[0]:Prior.SMC[1]])
        pc=p['publisher']if public else START
        a,ma=execute(old,pc,flags,x,y,sp);z,mz=execute(new,pc,flags,x,y,sp)
        minimum=min(minimum,mz)
        assert(a.pc,a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.pc,z.a,z.x,z.y,z.p&0xcf,z.sp),('AXYP/SP',flags,modes,lows,special,a.a,z.a,a.y,z.y,a.p,z.p)
        assert bytes(old[0x100+sp+1:0x200])==bytes(new[0x100+sp+1:0x200])==live
        assert bytes(old[Prior.SMC[0]:Prior.SMC[1]])==bytes(new[Prior.SMC[0]:Prior.SMC[1]])==smc
        assert bytes(old[Prior.CURRENT:Prior.CURRENT+12])==bytes(new[Prior.CURRENT:Prior.CURRENT+12])==bytes(lows)
        assert bytes(old[Prior.MODE:Prior.MODE+12])==bytes(new[Prior.MODE:Prior.MODE+12])==bytes(modes)
        expected=[];aliases=0
        if wide or not public:
            assert len(old.io)==25
            for n in range(12):
                high,low=old.io[n*2:n*2+2];assert high[0]==0x5130 and low[0]==0x5120+n
                target=256*high[1]+low[1]
                override=n==4 and special[0]or n==8 and special[3]
                remap=bool(modes[n]&128 and not override and not(n==0 and modes[0]in(0x84,0x85))and target in Prior.TARGETS)
                expected.append(high)
                if remap:expected.extend(((0x5130,0),(0x5120+n,21)));aliases+=1
                else:expected.append(low)
            expected.append((0x5130,0))
        else:expected=old.io
        assert new.io==expected,('Ordered IO',old.io,new.io,expected)
        assert old.high==new.high==0
        for before,after in zip(old.banks,new.banks):
            assert chrdata[before*1024:(before+1)*1024]==chrdata[after*1024:(after+1)*1024]
        assert all(at==0x5130 or 0x5120<=at<0x512c or 0x100+sp-6<=at<=0x100+sp for at,v in new.writes)
        # No writable cartridge/RAM scratch, and no code/data fetch escapes
        # A62, the literal mapping table, software fields or dead stack.
        read_out.update(at for at in new.reads if 0xa000<=at<0xc000 and not(START<=at<START+len(p['images']['LOCAL']))and not(0xa9c0<=at<0xa9f3)and not(public and at<START))
        stats['cases']+=1;stats['aliased_window_publications']+=aliases
        cost[(bool(aliases),z.processorCycles-a.processorCycles)]+=1
        return z.processorCycles-a.processorCycles
    # Complete direct physical domain in each hardware slot, with all other
    # slots simultaneously exercising legacy, direct and both override paths.
    for n in range(12):
        for bank in range(1024):
            modes=[0x80|(i&3)if i%3 else 0 for i in range(12)];lows=[(i*31+bank*7)&255 for i in range(12)]
            modes[n]=0x80|(bank>>8);lows[n]=bank&255
            case(modes,lows,(bank*37+n*53)&255,(0,13,3,0,17,2))
        print('LOCAL MATRIX',n+1,stats['cases'],flush=True)
    matrix=stats['cases']
    # All input P encodings at alias boundaries for every window.  Last-slot
    # legacy/direct and special override combinations preserve observable Y.
    edge=sorted({0,21,255,256,1023,*[n+d for n in Prior.TARGETS for d in(-1,0,1)]})
    for n in range(12):
        for bank in edge:
            for flags in range(256):
                modes=[0x80|((i+flags)&3)if(flags>>((i+1)%8))&1 else 0 for i in range(12)]
                lows=[(i*29+flags*3)&255 for i in range(12)];modes[n]=0x80|(bank>>8);lows[n]=bank&255
                special=(3 if flags&2 else 0,255,flags&3,7 if flags&4 else 0,223,(flags>>2)&3)
                case(modes,lows,flags,special,public=False)
        print('LOCAL P',n+1,stats['cases'],flush=True)
    p_cases=stats['cases']-matrix
    for mode in(0x84,0x85):
        for low in range(256):
            for flags in range(256):
                modes=[0x80]*12;lows=[(n*71+flags)&255 for n in range(12)];modes[0]=mode;lows[0]=low
                case(modes,lows,flags,public=False)
        print('LOCAL SPECIAL',mode,stats['cases'],flush=True)
    special_cases=stats['cases']-matrix-p_cases
    for flags in range(256):
        case([flags]*12,[(n*17+flags)&255 for n in range(12)],flags,wide=0)
    assert not read_out,sorted(read_out)
    return dict(passed=True,counts=dict(stats),full12x1024_direct_matrix=matrix,
        all256P_alias_edges=p_cases,all256low_and256P_mode84_85=special_cases,
        all256P_actual_legacy_public_entry=256,minimum_SP=minimum,
        caller_AXYP_SP_live_stack_SMC33_software_CHR_literal=True,
        ordered_mapper_writes_literal_except_declared_direct_aliases=True,
        all12_final_pixel_classes_equal=True,final_high_latch_zero=True,
        persistent_or_SMC_scratch_bytes=0,additional_executable_fetches_outside_owned_body_or_literal_shim=[],
        cycle_deltas=[dict(alias=a,cycles=c,cases=n)for(a,c),n in sorted(cost.items())])


def main():
    q=dict(passed=False,installed=False,ROM_files=0,allocation_granted=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=ROM.read_bytes();p=program();image=compose(raw);assert inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_memory_only_SHA256=H(image),
            original_source_body_bytes=418,new_local_body_bytes=len(p['images']['LOCAL']),
            exact_journal=[dict(bank=r['bank'],PC=r['PC'],offset=r['offset'],bytes=len(r['before']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in plan(raw)],
            conditional_retired_executable_span=list(p['retired']),publisher_entry=p['publisher'],
            preserved_literal_slot0_shim=[0xa9c0,0xa9f3],public_legacy_prefix_literal=True,
            other_A62_bytes_and_all_other_banks_and_CHR_literal=True,
            source_local_internal_label_references=p['local_source_references'],inverse_exact=True)
        save();q['proof']=verify(raw,p)
        q.update(passed=True,bindings={str(path.relative_to(ROOT)):H(path.read_bytes())for path in(Path(__file__),SOURCE,Path(Prior.__file__),Path(Prior.Compiler.__file__),Path(Prior.Compiler.Joint.Kirby.V1.__file__))},
            development_negatives=['No300B contiguous pool was assumed. The actual418B wide executable body funds the replacement.',
                'Slot0 modes84/85 and active special4/HUD8 remain unaliased. Reclaiming their possible target pages still requires selector-domain closure.',
                'No global mounted IRQ, Main/PPU publication, loader or native timing proof is claimed.'],
            scope='Reversible memory-only A62 wide-body replacement on exact4fa. Exact current body is independently source-reassembled, including existing mode84/85 shim call. Ordinary direct alias semantics and whole-call physical flags/registers/stack/orderedIO are finite-tested. Existing legacy prefix and all other A62 bytes remain literal; no CHR/RAM allocation or installation grant.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('CHR_ZERO_ALIAS_LOCAL',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
