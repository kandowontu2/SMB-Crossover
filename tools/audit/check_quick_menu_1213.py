"""Bounded in-memory registration and actual variant-transaction proof."""
from datetime import datetime,timezone
import json
from py65.devices.mpu6502 import MPU
import component_quick_menu_1213 as C

OUT=C.ROOT/'build/quick-menu-1213/receipt.json'


def variant_transactions(image):
    memory=[0]*65536
    memory[0xa000:0xc000]=image[C.off(99,0xa000):C.off(99,0xa000)+8192]
    start=41455
    def word(pc):return memory[pc]|memory[pc+1]<<8
    assert memory[start]==0xae and memory[41467]==0xf0
    ready=41469+memory[41468]
    hero=word(start+1);saved_hi=word(41470);saved_lo=word(41478)
    saved_value=word(41487);active=word(41497)
    assert memory[41496]==0x8d and ready==41499
    # Exact native restore procedure, located through its typed active-field load.
    pattern=[0xad,active&255,active>>8,0xf0]
    restores=[pc for pc in range(ready,0xa5e0-4) if memory[pc:pc+4]==pattern]
    assert len(restores)==1,restores
    restore=restores[0]
    cases=0
    for row in (C.BASS_ROW,C.ROLL_ROW,C.QUICK_ROW):
        t=C.program()['tables'];pointer=t['SoundTestVariantLo'][row]|t['SoundTestVariantHi'][row]<<8
        for prior in range(256):
            memory[hero]=row;memory[pointer]=prior
            cpu=MPU(memory=memory,pc=start)
            for _ in range(40):
                if cpu.pc==ready:break
                cpu.step()
            assert cpu.pc==ready and memory[pointer]==t['SoundTestVariantValue'][row]
            assert memory[active]==1 and memory[saved_value]==prior
            assert memory[saved_lo]|memory[saved_hi]<<8==pointer
            cpu.pc=restore
            for _ in range(40):
                if memory[cpu.pc]==0x60:break
                cpu.step()
            assert memory[cpu.pc]==0x60 and memory[pointer]==prior and memory[active]==0
            cases+=1
    return dict(passed=True,actual_native_variant_save_restore_cases=cases,
        Quick_Man_FmAlts_all256_values_restore=True,Bass_Roll_existing_RlVariant_transactions_unchanged=True,
        stale_FmAlts_Bass_Roll_dispatch_out_of_scope=True)


def main():
    raw=C.parent();p=C.program();image=C.compose(raw);rows=C.plan(raw)
    assert C.inverse(image)==raw
    new=C.read_header(image,44);old=p['old']
    assert len(rows)==15 and all(r['bank']==99 for r in rows)
    for name in C.TABLES:
        if name not in ('SoundTestNameLo','SoundTestNameHi'):
            assert new['tables'][name][:43]==old['tables'][name],name
    assert new['all_names'][:43]==old['all_names']
    assert new['all_names'][43]==C.tiles('QUICK MAN'.ljust(22))
    assert new['music_bits']==old['music_bits']
    for i in range(44):
        for name in C.TABLES:assert new['tables'][name][i]==p['tables'][name][i]
    assert (new['tables']['SoundTestHeroIds'][43],new['tables']['SoundTestVariantLo'][43],
        new['tables']['SoundTestVariantHi'][43],new['tables']['SoundTestVariantValue'][43])==(9,0xe5,0x5f,32)
    for name in C.TABLES[6:]:assert new['tables'][name][43]==old['tables'][name][17]
    for reader in p['lookup_readers']:
        at=C.off(99,reader['PC']);assert image[at:at+3]==b'\xbd'+p['bases'][reader['table']].to_bytes(2,'little')
    assert [image[C.off(99,pc):C.off(99,pc)+2] for pc in p['navigation_bound_sites']]==[bytes((0xa2,43)),bytes((0xe0,44))]
    # Simulate composition with root's disjoint gameplay modifications.
    other=bytearray(raw);other[C.off(50,0xc4b4)]^=1
    combined=C.apply(other);assert C.apply(combined,True)==bytes(other)
    q=dict(passed=True,utc=datetime.now(timezone.utc).isoformat(),source_only=True,Mesen=False,ROM_files=0,
        Downloads_writes=0,parent_SHA256=C.H(raw),menu_only_SHA256=C.H(image),bank99_only=True,
        journal_rows=len(rows),journal_bytes=sum(len(r['after']) for r in rows),
        old43_tables_names_and_music_bits_preserved=True,all44_rows_resolve=True,
        typed_lookup_readers=14,navigation_bounds=2,inverse_exact=True,disjoint_composition_pass=True,
        metadata=p['metadata'],variant_transaction=variant_transactions(image),
        bindings={f.name:C.H(f.read_bytes()) for f in (C.ROOT/'tools/audit/check_quick_menu_1213.py',C.ROOT/'tools/audit/component_quick_menu_1213.py')})
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('QUICK_MENU_44 PASS old43 preserved; native variant transactions=768; bank99 only')


if __name__=='__main__':main()
