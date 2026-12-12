"""Self-funded native inventory-font upper-latch reset on current4fa.

Only the existing 50-byte InventoryHurt span and its private meter JSR move.
No source tree or cartridge file is written; plan/compose/inverse use memory.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import traceback
from verify_native_relocation import NesMPU
import prototype_chr_zero_alias_1212 as Base

ROOT,H,ROM,PIN=Base.ROOT,Base.H,Base.ROM,Base.PIN
OUT=ROOT/'build/hud-chr-upper-reset-1212/receipt.json'
BANK,START,SIZE=59,0xa576,50
SOURCE=ROOT/'src/inventory.s'
CALLER,LEASE_CALLER=0xa97e,0xa8fa
CONSTANTS=dict(InvIndex=0x7d90,ReloadCHRBank=0x146,InvHudActive=0x7d9e,
    X5HudChrUpper=0x73ed,VRAM_Buffer1=0x4af)


def off(pc):return 16+BANK*8192+(pc&8191)


@lru_cache(None)
def program():
    raw=ROM.read_bytes();assert H(raw)==PIN
    text=SOURCE.read_text(encoding='utf-8')
    old=text.split('HudLease:\n',1)[1].split('  .assert *-InventoryHurt',1)[0]
    old='HudLease:\n'+old
    assert old.count('  and #$7f\n  cmp #$10')==1
    assert old.count('HudKeep:\n  lda #0\n  rts')==1
    assert old.count('  txa\n  sec\n  sbc #6')==1
    assert old.count('  .res 1,$ea')==1
    new=old.replace('  and #$7f\n  cmp #$10','  asl a\n  cmp #$20')
    new=new.replace('HudKeep:\n  lda #0\n  rts','HudKeep:\n  lda #0\n  sta X5HudChrUpper\n  rts')
    new=new.replace('  txa\n  sec\n  sbc #6','  txa\n  sbc #6').replace('  .res 1,$ea','')
    asm=Base.Compiler.Joint.Kirby.V1.assemble
    decl=Base.Compiler.Joint.declarations(CONSTANTS)
    prefix=raw[off(START):off(START)+18]
    assert prefix==bytes.fromhex('8d6a01a9d48d6c01a9b28d6d01a9c54c5a01')
    header='.segment "HUD"\n.byte '+','.join('$%02x'%b for b in prefix)+'\n'
    a=asm(decl+header+old.replace('  .res 1,$ea','  .byte $ea'),{'HUD':(START,SIZE)})
    p=asm(decl+header+new,{'HUD':(START,SIZE)})
    before=raw[off(START):off(START)+SIZE]
    assert a['images']['HUD']==before
    assert len(p['images']['HUD'])==SIZE
    assert a['symbols']['HudLease']==p['symbols']['HudLease']==0xa588
    assert a['symbols']['UniformMeter']==0xa59c and p['symbols']['UniformMeter']==0xa59e
    # A complete current PRG search is deliberately recorded as a raw census,
    # then tied to the unique source JSR and actual preceding CMP instruction.
    calls={}
    for name in ('HudLease','UniformMeter'):
        needle=b'\x20'+a['symbols'][name].to_bytes(2,'little')
        hits=[at for at in range(16,1048590)if raw[at:at+3]==needle]
        expected=off(LEASE_CALLER if name=='HudLease' else CALLER)
        assert hits==[expected],(name,hits)
        assert text.count('jsr InventoryHurt::'+name)==1
        calls[name]=dict(offset=expected,PC=LEASE_CALLER if name=='HudLease' else CALLER,
            current_JSR_hex=needle.hex(),complete_raw_PRG_JSR_hits=hits)
    assert raw[off(CALLER)-8:off(CALLER)+3]==bytes.fromhex('bdb504ddbb04d003209ca5')
    assert '  cmp VRAM_Buffer1+12,x\n  bne NotUniform\n  jsr InventoryHurt::UniformMeter' in text
    assert raw[off(LEASE_CALLER)-10:off(LEASE_CALLER)+5]==bytes.fromhex('b604a9249db7049db8042088a5eaea')
    # No named external entry is allowed into either private helper.
    references=[]
    for path in (ROOT/'src').rglob('*'):
        if path==SOURCE or path.suffix.lower()not in('.s','.inc'):continue
        t=path.read_text(encoding='utf-8',errors='replace')
        for name in ('HudLease','UniformMeter'):
            if name in t:references.append((str(path.relative_to(ROOT)),name))
    assert not references,references
    p.update(before=before,source=new,old_source=old,old=a,calls=calls,
        same_public_entry=START,same_size=SIZE,extra_RAM_write=CONSTANTS['X5HudChrUpper'],
        source_references_outside_inventory=references)
    return p


def parent():
    raw=ROM.read_bytes();assert H(raw)==PIN
    return raw


def plan(raw):
    raw=bytes(raw);assert H(raw)==PIN
    p=program();before=b'\x20'+p['old']['symbols']['UniformMeter'].to_bytes(2,'little')
    after=b'\x20'+p['symbols']['UniformMeter'].to_bytes(2,'little')
    rows=(dict(bank=BANK,PC=START,offset=off(START),before=p['before'],after=p['images']['HUD']),
        dict(bank=BANK,PC=CALLER,offset=off(CALLER),before=before,after=after))
    for r in rows:assert raw[r['offset']:r['offset']+len(r['before'])]==r['before']
    return rows


def compose(raw):
    image=bytearray(raw)
    for r in plan(raw):image[r['offset']:r['offset']+len(r['after'])]=r['after']
    return bytes(image)


def inverse(image):
    p=program();raw=bytearray(image)
    for pc,before,after in ((START,p['before'],p['images']['HUD']),
        (CALLER,b'\x20'+p['old']['symbols']['UniformMeter'].to_bytes(2,'little'),
            b'\x20'+p['symbols']['UniformMeter'].to_bytes(2,'little'))):
        at=off(pc);assert raw[at:at+len(after)]==after;raw[at:at+len(before)]=before
    assert H(raw)==PIN
    return bytes(raw)


class Arena(list):
    def __init__(self,raw):
        super().__init__((i*73+37)&255 for i in range(65536))
        self[0xa000:0xc000]=raw[16+BANK*8192:16+(BANK+1)*8192]
        self.writes=[]
    def __setitem__(self,key,value):
        if isinstance(key,int)and hasattr(self,'writes'):self.writes.append((key,value))
        super().__setitem__(key,value)


def execute(m,pc,flags,x,y,sp):
    c=NesMPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=0x69,x,y,flags,sp
    c.stPushWord(0x7aff)
    for _ in range(100):
        if(c.pc,c.sp)==(0x7b00,sp):return c
        c.step()
    raise AssertionError(('CPU bound',hex(c.pc)))


def compare(a,z,old,new,ignore=()):
    assert(a.pc,a.a,a.x,a.y,a.p,a.sp)==(z.pc,z.a,z.x,z.y,z.p,z.sp)
    touched={at for at,_ in old.writes+new.writes}
    assert all(old[at]==new[at]for at in touched if at not in ignore)


def finite(raw,image,p):
    old,new=Arena(raw),Arena(image);cost=Counter();count=0
    for flags in range(256):
        for idx in range(256):
            sp=0x81+(idx+flags)%100;x=(idx*37+flags)&255;y=(idx*53+flags)&255
            for m in (old,new):
                for at,v in ((0x7d90,idx),(0x146,(idx+flags)&255),(0x7d9e,(idx*3+flags)&255),
                    (0x73ed,(idx*19+flags)&255)):list.__setitem__(m,at,v)
                m.writes=[]
            a=execute(old,p['old']['symbols']['HudLease'],flags,x,y,sp)
            z=execute(new,p['symbols']['HudLease'],flags,x,y,sp)
            compare(a,z,old,new,(0x73ed,))
            assert new[0x73ed]==0
            assert old.writes==[r for r in new.writes if r[0]!=0x73ed]
            assert new.writes[-1]==(0x73ed,0)
            assert {at for at,_ in new.writes}.issubset({0x100+sp,0xff+sp,0x146,0x7d9e,0x73ed})
            cost[z.processorCycles-a.processorCycles]+=1;count+=1
    meter_cost=Counter();meter=0
    # Run the actual current LDA/CMP/BNE/JSR prefix. CMP equality establishes
    # C=1 before the compact helper, for every incoming P and every X byte.
    for flags in range(256):
        for x in range(256):
            sp=0x81+(x+flags)%100;v=(x*43+flags)&255;y=(x*53+flags)&255
            for m in (old,new):
                list.__setitem__(m,0x4b5+x,v);list.__setitem__(m,0x4bb+x,v);m.writes=[]
                # The post-JSR source JMP normally enters the unchanged cold
                # tail. Stop exactly at that registered continuation instead.
            states=[]
            for m in (old,new):
                c=NesMPU(memory=m,pc=CALLER-8);c.a,c.x,c.y,c.p,c.sp=0x69,x,y,flags,sp
                for _ in range(30):
                    if c.pc==CALLER+3:break
                    c.step()
                else:raise AssertionError(('meter bound',hex(c.pc)))
                states.append(c)
            a,z=states;compare(a,z,old,new)
            assert new[0x4b4+x]==0x47
            assert old.writes==new.writes
            meter_cost[z.processorCycles-a.processorCycles]+=1;meter+=1
    return dict(passed=True,HudLease_cases=count,all256_InvIndex_all256_inputP=True,
        exact_return_AXYP_SP=True,complete_write_set_and_order_except_extra_upper_reset=True,
        HudLease_cycle_delta=dict(cost),actual_equal_CMP_meter_cases=meter,
        all256X_all256_inputP=True,meter_cycle_delta=dict(meter_cost),
        retired_SEC_requires_actual_equal_CMP_caller=True)


def publisher_negative(raw):
    import component_chr_zero_alias_local_1212 as Local
    p=Local.program();m=Local.Arena(raw,p,False);cases=[]
    for low in range(236,244):
        pages=[]
        for upper in (2,0):
            for at,v in ((0x73ee,1),(0x7e05,0),(0x7d9e,1),(0x7d9f,low),(0x73ed,upper)):
                list.__setitem__(m,at,v)
            list.__setitem__(m,slice(0x147,0x153),bytes(range(12)))
            list.__setitem__(m,slice(0x73e0,0x73ec),bytes(12))
            m.io=[];m.writes=[];m.reads=[];m.high=0;m.banks=[0]*12
            Local.execute(m,p['publisher'],0xc9,0x27,0x68,0xd4)
            pairs=list(zip(m.io[::2],m.io[1::2]));hi,lo=pairs[8]
            assert hi[0]==0x5130 and lo[0]==0x5128
            pages.append(256*hi[1]+lo[1])
        assert pages==[low+512,low]
        cases.append(dict(native_low=low,old_leaked_upper2_physical=pages[0],reset_upper0_physical=pages[1]))
    table=ROOT/'src/chr_map_mmc5.inc';text=table.read_text()
    assert 'InvHudPhysicalBanks:\n .byte 236,237,238,239,240,241,242,243' in text
    return dict(passed=True,current_unmodified_publisher_executed=True,
        actual_native_font_table=list(range(236,244)),negative_old_leaked_tuple_and_fixed=cases,
        table_source_SHA256=H(table.read_bytes()),publisher_proof_source_SHA256=H(Path(Local.__file__).read_bytes()),
        scope='Closes native InventoryHud font constructor upper lease; unrelated HUD producer/root closure is separate.')


def main():
    q=dict(passed=False,source_CPU_only=True,installed=False,ROM_files=0,allocation_granted=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=parent();p=program();rows=plan(raw);image=compose(raw);assert inverse(image)==raw
        q.update(parent_SHA256=H(raw),memory_only_candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
            inventory_source_SHA256=H(SOURCE.read_bytes()),before50_hex=p['before'].hex(),after50_hex=p['images']['HUD'].hex(),
            public_entry_unchanged=START,span_bytes=SIZE,HudLease_PC=p['symbols']['HudLease'],
            old_UniformMeter_PC=p['old']['symbols']['UniformMeter'],new_UniformMeter_PC=p['symbols']['UniformMeter'],
            actual_current_private_calls=p['calls'],source_external_private_references=p['source_references_outside_inventory'],
            current_meter_prefix_hex=raw[off(CALLER)-8:off(CALLER)+3].hex(),
            journal=[dict(bank=r['bank'],PC=r['PC'],offset=r['offset'],before=r['before'].hex(),after=r['after'].hex())for r in rows],
            inverse_exact=True,scope='Source-valid private helpers; existing public farcall prefix, all other ROM/CHR bytes literal.');save()
        q['finite']=finite(raw,image,p);save()
        q['native_font_lease']=publisher_negative(raw);save()
        q.update(passed=True,limitations=['No mounted native/IRQ test; root owns combined validation.',
            'No Celeste tail allocation is granted here. The native-font tuple was the local leak; global typed setter/restore/descriptor premises remain separate.',
            'UniformMeter has a private source ABI C=1 from the actual equal CMP; arbitrary direct calls with C=0 are deliberately outside this ABI.'])
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('HUD_CHR_UPPER_RESET',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
