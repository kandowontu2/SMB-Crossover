"""Unfunded direct-publisher zero-page alias helper; no cartridge writer.

Only six full 1KiB physical CHR images are aliases. Logical CHR ownership is
literal. Default helper PCs are a flat CPU fixture, never a RAM/ROM grant.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import traceback
from verify_native_relocation import NesMPU
import component_ryu_real_mixer_1211 as Compiler

ROOT,H=Compiler.ROOT,Compiler.H
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PIN='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
OUT=ROOT/'build/chr-zero-alias-prototype-1212/receipt.json'
TARGETS=(511,512,519,523,667,735)
CANONICAL=21
CHR=1048592
CURRENT=0x147
MODE=0x73e0
SMC=(0x15a,0x17b)


def locate(raw):
    assert H(raw)==PIN
    bank=raw[16+62*8192:16+63*8192];rows=[]
    for slot in range(12):
        if slot==0:
            assert bank[0xe7:0xef]==bytes.fromhex('20c0a94cefa0eaea')
            assert bank[0x9c0:0x9c9]==bytes.fromhex('08c984f010c985f01a')
            rows.append(dict(slot=0,bank=62,PC=0xa0e7,write=0xa0ef,resume=0xa0f2,offset=16+62*8192+0xe7,before=bank[0xe7:0xef]))
            continue
        needle=bytes.fromhex('29038d3051ad')+(CURRENT+slot).to_bytes(2,'little')+b'\x8d'+(0x5120+slot).to_bytes(2,'little')
        found=[at for at in range(len(bank)-len(needle)+1)if bank[at:at+len(needle)]==needle]
        assert len(found)==1,(slot,found)
        pc=0xa000+found[0]
        rows.append(dict(slot=slot,bank=62,PC=pc,write=pc+8,resume=pc+11,offset=16+62*8192+found[0],before=needle[:8]))
    assert bank[rows[-1]['PC']-0xa000+11:rows[-1]['PC']-0xa000+19]==bytes.fromhex('48a9008d30516860')
    return rows


@lru_cache(None)
def program(stub_start=0x7c00,common_start=None):
    raw=ROM.read_bytes();rows=locate(raw)
    common_start=stub_start+12*18+17 if common_start is None else common_start
    imports=dict(CurrentCHRBank=CURRENT,X5ChrMode=MODE)
    imports.update({'ZaResume%d'%r['slot']:r['resume']-1 for r in rows})
    parts=['''.segment "ZA_STUBS"
ZaGate0:
php
cmp #$84
beq ZaSlot0Special
cmp #$85
beq ZaSlot0Special
plp
''']
    for row in rows:
        n=row['slot'];parts+=['ZaStub%d:'%n,'lda #>ZaResume%d'%n,'pha','lda #<ZaResume%d'%n,'pha',
            'lda CurrentCHRBank+%d'%n,'pha','php','tya','pha','ldy #%d'%n,'jmp ZaCommon']
        if n==0:parts+=['ZaSlot0Special:','plp','jsr $a9c0','jmp $a0ef']
    parts+=['''.segment "ZA_COMMON"
ZaCommon:
lda X5ChrMode,y
and #3
sta $5130
cmp #1
beq ZaUpper1
cmp #2
bne ZaOriginal
lda CurrentCHRBank,y
beq ZaAlias
cmp #7
beq ZaAlias
cmp #11
beq ZaAlias
cmp #155
beq ZaAlias
cmp #223
beq ZaAlias
bne ZaOriginal
ZaUpper1:
lda CurrentCHRBank,y
cmp #255
bne ZaOriginal
ZaAlias:
lda #0
sta $5130
lda #21
jmp ZaPublish
ZaOriginal:
lda CurrentCHRBank,y
ZaPublish:
sta $5120,y
pla
tay
plp
pla
rts
''']
    source='\n'.join(parts)+'\n';slots={'ZA_STUBS':(stub_start,233),'ZA_COMMON':(common_start,100)}
    p=Compiler.Joint.Kirby.V1.assemble(Compiler.Joint.declarations(imports)+source,slots)
    assert len(p['images']['ZA_STUBS'])==233
    assert len(p['images']['ZA_STUBS'])+len(p['images']['ZA_COMMON'])<=300
    for row in rows:
        row['after']=b'\x4c'+p['symbols']['ZaGate0'if row['slot']==0 else'ZaStub%d'%row['slot']].to_bytes(2,'little')+b'\xea'*5
    p.update(source=source,slots=slots,rows=rows,bytes=sum(len(b)for b in p['images'].values()),
        direct_hook_bytes=96,CurrentCHRBank=CURRENT,X5ChrMode=MODE)
    return p


class Arena(list):
    def __init__(self,raw,p,new=False):
        super().__init__([0]*65536);self.io=[];self.writes=[];self.high=0;self.banks=[0]*12
        list.__setitem__(self,slice(0xa000,0xc000),raw[16+62*8192:16+63*8192])
        if new:
            for k,blob in p['images'].items():
                at=p['slots'][k][0];list.__setitem__(self,slice(at,at+len(blob)),blob)
            for r in p['rows']:list.__setitem__(self,slice(r['PC'],r['PC']+8),r['after'])
    def __setitem__(self,at,value):
        if not isinstance(at,int):return list.__setitem__(self,at,value)
        value&=255;self.writes.append((at,value))
        if at==0x5130:self.high=value&3;self.io.append((at,value));return
        if 0x5120<=at<0x512c:self.banks[at-0x5120]=256*self.high+value;self.io.append((at,value));return
        return list.__setitem__(self,at,value)


def run(m,row,mode,flags,x,y,sp):
    c=NesMPU(memory=m,pc=row['PC']);c.a,c.x,c.y,c.p,c.sp=mode,x,y,flags,sp
    low=sp
    for _ in range(100):
        if c.pc==row['resume']:break
        low=min(low,c.sp);assert m[c.pc]!=0,('BRK',hex(c.pc));c.step()
    else:raise AssertionError(('Leaf bound',hex(c.pc)))
    return c,low


def verify(raw,p):
    old=Arena(raw,p);new=Arena(raw,p,True);stats=Counter();cost=Counter();minimum=255;pix=0
    stack_seeds={f:bytes((i*37+f*3+11)&255 for i in range(256))for f in range(256)}
    chrdata=raw[CHR:];canonical=chrdata[21*1024:22*1024]
    for target in TARGETS:assert chrdata[target*1024:(target+1)*1024]==canonical
    def case(slot,bank,flags,variant=0):
        nonlocal minimum,pix
        row=p['rows'][slot];upper,low=bank>>8,bank&255;mode=(0x80,0x88,0xc0,0xfc)[variant&3]|upper
        x=(bank*53+flags*7+slot)&255;y=(flags*13+bank*3+slot*71)&255
        sp=(127,128,160,224,253,255)[(bank+flags+slot)%6]
        for m in(old,new):
            list.__setitem__(m,slice(0x100,0x200),stack_seeds[flags])
            for n in range(12):
                list.__setitem__(m,CURRENT+n,(n*31+bank)&255);list.__setitem__(m,MODE+n,0x80|(n&3))
            list.__setitem__(m,CURRENT+slot,low);list.__setitem__(m,MODE+slot,mode)
            m.high=(bank^flags)&3;m.banks=[((n*79+flags)&1023)for n in range(12)];m.io=[];m.writes=[]
        before_stack=bytes(old[0x100+sp+1:0x200]);before_smc=bytes(old[SMC[0]:SMC[1]])
        before_software=(bytes(old[CURRENT:CURRENT+12]),bytes(old[MODE:MODE+12]))
        a,ma=run(old,row,mode,flags,x,y,sp);z,mz=run(new,row,mode,flags,x,y,sp)
        assert(a.pc,a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.pc,z.a,z.x,z.y,z.p&0xcf,z.sp),(slot,bank,flags)
        assert a.pc==row['resume']and a.a==low and a.sp==sp
        minimum=min(minimum,mz)
        assert bytes(old[0x100+sp+1:0x200])==bytes(new[0x100+sp+1:0x200])==before_stack
        assert bytes(old[SMC[0]:SMC[1]])==bytes(new[SMC[0]:SMC[1]])==before_smc
        assert(bytes(new[CURRENT:CURRENT+12]),bytes(new[MODE:MODE+12]))==before_software
        assert(bytes(old[CURRENT:CURRENT+12]),bytes(old[MODE:MODE+12]))==before_software
        mapped=CANONICAL if bank in TARGETS else bank
        assert old.banks[slot]==bank and new.banks[slot]==mapped
        assert old.banks[:slot]+old.banks[slot+1:]==new.banks[:slot]+new.banks[slot+1:]
        assert old.io==[(0x5130,upper),(0x5120+slot,low)]
        expected=[(0x5130,upper)]+([(0x5130,0)]if bank in TARGETS else[])+[(0x5120+slot,21 if bank in TARGETS else low)]
        assert new.io==expected
        assert all(at in(0x5130,0x5120+slot)or 0x100+sp-4<=at<=0x100+sp for at,v in new.writes)
        assert chrdata[bank*1024:(bank+1)*1024]==chrdata[mapped*1024:(mapped+1)*1024]
        stats['alias'if bank in TARGETS else'unchanged']+=1
        cost[(bank in TARGETS,z.processorCycles-a.processorCycles)]+=1;pix+=1024
    for slot in range(12):
        for bank in range(1024):case(slot,bank,(bank*37+slot*53)&255,bank>>8)
    edge=sorted({0,1,20,21,22,255,256,1023,*[n+d for n in TARGETS for d in(-1,0,1)]})
    for slot in range(12):
        for bank in edge:
            for flags in range(256):case(slot,bank,flags,flags>>6)
    return dict(passed=True,complete_physical_bank_matrix=12*1024,all256_incoming_P_edges=len(edge)*12*256,
        counts=dict(stats),pixel_class_compared_bytes=pix,minimum_SP=minimum,
        five_dead_stack_bytes_only=True,caller_live_stack_SMC33_X_Y_A_and_all_six_physical_flags_exact=True,
        software_CHR_mode_and_ownership_bytes_literal=True,non_alias_ordered_hardware_writes_literal=True,
        cycle_deltas=[dict(alias=a,cycles=n,cases=v)for(a,n),v in sorted(cost.items())],
        admitted_entry_SP=[127,128,160,224,253,255],raw_P_scope='All256 input encodings; compare physicalCZIDVN, not syntheticB/U stack bits.')


def chain(raw,p):
    old=Arena(raw,p);new=Arena(raw,p,True);cases=0
    for flags in range(256):
        for phase in range(6):
            for m in(old,new):
                list.__setitem__(m,slice(0x100,0x200),bytes((i*73+flags)&255 for i in range(256)))
                m.io=[];m.banks=[0]*12;m.high=3
                for n in range(12):
                    bank=TARGETS[(n+phase)%6]if n%2==0 else(n*83+flags)&1023
                    list.__setitem__(m,CURRENT+n,bank&255);list.__setitem__(m,MODE+n,0x80|(bank>>8))
            registers=(37,91,flags)
            for n,row in enumerate(p['rows']):
                pair=[]
                for m in(old,new):
                    mode=m[MODE+n];f=(registers[2]&0x7d)|(mode&128)|(2 if mode==0 else 0)
                    pair.append(run(m,row,mode,f,registers[0],registers[1],224)[0])
                a,z=pair;assert(a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.a,z.x,z.y,z.p&0xcf,z.sp)
                registers=(a.x,a.y,a.p)
            # Execute the actual unchanged final PHA/LDA#0/STA5130/PLA/RTS.
            for m,c in zip((old,new),pair):
                c.stPushWord(0x7aff)
                for _ in range(20):
                    if c.pc==0x7b00:break
                    c.step()
                assert(c.pc,c.sp)==(0x7b00,224)and m.high==0
            for a,b in zip(old.banks,new.banks):assert raw[CHR+a*1024:CHR+(a+1)*1024]==raw[CHR+b*1024:CHR+(b+1)*1024]
            cases+=1
    return dict(passed=True,all_direct_slot_chains=cases,real_unchanged_publisher_tail=True,
        final_high_latch_zero=True,all12_pixel_classes_equal=True,
        scope='Synthetic all-direct chain using actual per-slot preimages and actual final tail. Not mounted legacy/special/HUD/global IRQ closure.')


def slot0_compatibility(raw,p):
    old=Arena(raw,p);new=Arena(raw,p,True);row=p['rows'][0];cases=0;target_outputs=set();cost=Counter()
    for mode in(0x84,0x85):
        for low in range(256):
            for flags in range(256):
                sp=(127,224,253)[flags%3];x=(flags*37+low)&255;y=(flags*53+mode)&255
                seed=bytes((n*73+flags)&255 for n in range(256))
                for m in(old,new):
                    list.__setitem__(m,slice(0x100,0x200),seed)
                    list.__setitem__(m,CURRENT,low);list.__setitem__(m,MODE,mode)
                    m.io=[];m.writes=[];m.banks=[0]*12;m.high=3
                live=bytes(old[0x100+sp+1:0x200]);smc=bytes(old[SMC[0]:SMC[1]])
                a,ma=run(old,row,mode,flags,x,y,sp);z,mz=run(new,row,mode,flags,x,y,sp)
                assert(a.pc,a.a,a.x,a.y,a.p&0xcf,a.sp)==(z.pc,z.a,z.x,z.y,z.p&0xcf,z.sp)
                assert old.io==new.io and old.banks==new.banks and old.high==new.high
                assert bytes(new[0x100+sp+1:0x200])==bytes(old[0x100+sp+1:0x200])==live
                assert bytes(new[SMC[0]:SMC[1]])==bytes(old[SMC[0]:SMC[1]])==smc
                assert new[CURRENT]==old[CURRENT]==low and new[MODE]==old[MODE]==mode
                assert all(at in(0x5130,0x5120)or 0x100+sp-4<=at<=0x100+sp for at,v in new.writes)
                if old.banks[0]in TARGETS:target_outputs.add((mode,low,old.banks[0]))
                cost[z.processorCycles-a.processorCycles]+=1;cases+=1
    return dict(passed=True,cases=cases,all256_lowbytes_and_all256P_both_modes=True,
        old_mapper_arithmetic_AXYP_SP_live_frame_SMC_and_ordered_IO_literal=True,
        cycle_deltas=dict(cost),unaliased_special_mode_target_outputs=[dict(mode=m,logical_low=lo,physical_page=n)for m,lo,n in sorted(target_outputs)],
        scope='Delegates exact current slot0 mode84/85 shim. Any valid selector reaching these target outputs still needs global publisher closure before reclamation.')


def main():
    q=dict(passed=False,prototype_only=True,ROM_files=0,installed=False,allocation_granted=False,SMC_scratch_bytes=0,persistent_scratch_bytes=0)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=ROM.read_bytes();p=program();canonical=raw[CHR+21*1024:CHR+22*1024]
        q.update(ROM_SHA256=H(raw),canonical=21,targets=list(TARGETS),full1024_byte_alias_SHA256=H(canonical),
            helper_bytes=p['bytes'],images={k:dict(PC=p['slots'][k][0],bytes=len(v),SHA256=H(v))for k,v in p['images'].items()},
            hypothetical_rows=[{k:(v.hex()if isinstance(v,bytes)else v)for k,v in r.items()}for r in p['rows']]);save()
        q['leaf']=verify(raw,p);save();q['chains']=chain(raw,p);save();q['slot0_compatibility']=slot0_compatibility(raw,p);save()
        q.update(passed=True,bindings={str(v):H(Path(v).read_bytes())for v in(__file__,ROOT/'src/mmc5_expanded.s',Compiler.__file__,Compiler.Joint.Kirby.V1.__file__)},
            development_negatives=['Current slot0 preimage rejected the stale direct-template assumption; compatibility gate now preserves its mode84/85 shim.','First slot0 special branch exceeded6502relative range; placing its literal delegation beside stub0 resolved the assembler failure without changing the ABI.'],
            scope='Direct-wide publication helper only, exact current4fa preimages. All256physicalflag encodings and full12×1024pixel classes; validSP≥7F keeps five transient pushes outsideSMC. Legacy/common-write/special/HUD bytes not edited. No actual placement, full publisher closure, PPUDATA loader closure, mounted IRQ or native timing qualification.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('CHR_ZERO_ALIAS_PROTOTYPE '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
