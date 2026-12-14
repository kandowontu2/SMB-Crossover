"""In-memory proof for Goku and the reusable typed Music Test appender."""
from datetime import datetime,timezone
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU
import component_goku_menu_1213 as C

OUT=C.ROOT/'build/goku-menu-1213/receipt.json'


def transactions(image,p):
    memory=[0]*65536
    memory[0xa000:0xc000]=image[C.off(99,0xa000):C.off(99,0xa000)+8192]
    def word(pc):return memory[pc]|memory[pc+1]<<8
    start=41455;assert memory[start]==0xae and memory[41467]==0xf0
    ready=41469+memory[41468];assert ready==41499
    hero=word(start+1);saved_hi=word(41470);saved_lo=word(41478)
    saved_value=word(41487);active=word(41497)
    pattern=[0xad,active&255,active>>8,0xf0]
    restores=[pc for pc in range(ready,0xa5e0-4) if memory[pc:pc+4]==pattern]
    assert len(restores)==1
    cases=variant_cases=0
    for row in range(C.COUNT):
        t=p['tables'];pointer=t['SoundTestVariantLo'][row]|t['SoundTestVariantHi'][row]<<8
        for prior in range(256):
            memory[hero]=row;memory[C.FM_ALTS]=prior;memory[active]=0
            if pointer:memory[pointer]=prior
            cpu=MPU(memory=memory,pc=start)
            for _ in range(40):
                if cpu.pc==ready:break
                cpu.step()
            assert cpu.pc==ready
            if pointer:
                assert memory[pointer]==t['SoundTestVariantValue'][row]
                assert memory[active]==1 and memory[saved_value]==prior
                assert memory[saved_lo]|memory[saved_hi]<<8==pointer
                variant_cases+=1
            else:assert memory[active]==0
            cpu.pc=restores[0]
            for _ in range(40):
                if memory[cpu.pc]==0x60:break
                cpu.step()
            assert memory[cpu.pc]==0x60 and memory[active]==0
            if pointer:assert memory[pointer]==prior
            assert memory[C.FM_ALTS]==prior
            cases+=1
    return dict(passed=True,actual_native_transaction_cases=cases,registered_variant_cases=variant_cases,
        all45_rows_all256_prior_values=True,FmAlts_restored_or_untouched_each_case=True,
        gameplay_dispatch_out_of_scope=True)


def check_capacity(image,p):
    result={}
    for length,key in ((22,'additional_rows_22_char_names'),(1,'additional_rows_1_char_names')):
        n=p['metadata'][key]
        row=C.ROW|dict(name='A'*length)
        fitting=C.Append.append(image,C.COUNT,[row]*n)
        assert fitting['metadata']['count']==C.COUNT+n
        try:C.Append.append(image,C.COUNT,[row]*(n+1))
        except AssertionError as error:
            assert 'Owned bank99 header budget exceeded' in str(error)
        else:raise AssertionError('Header overflow must be rejected')
        result[key]=n
    # A second append must retain Goku and every existing row byte and name.
    extra=C.Append.append(image,C.COUNT,[C.ROW|dict(name='FOLLOWUP')])
    follow=C.Append.apply_records(image,extra['records'])
    assert C.Append.apply_records(follow,extra['records'],True)==image
    read=C.read_header(follow,C.COUNT+1)
    for name in C.TABLES:
        if name not in ('SoundTestNameLo','SoundTestNameHi'):
            assert read['tables'][name][:C.COUNT]==p['tables'][name]
    assert read['all_names'][:C.COUNT]==p['all_names']
    return result|dict(incremental_followup_exact=True,overflow_rejected_before_apply=True)


def main():
    raw=C.parent();p=C.program();image=C.compose(raw);rows=C.plan(raw)
    assert C.inverse(image)==raw
    new=C.read_header(image,C.COUNT);old=p['old']
    assert len(rows)==15 and all(r['bank']==99 for r in rows)
    for name in C.TABLES:
        if name not in ('SoundTestNameLo','SoundTestNameHi'):
            assert new['tables'][name][:C.OLD_COUNT]==old['tables'][name],name
    assert new['all_names'][:C.OLD_COUNT]==old['all_names']
    assert new['all_names'][44]==C.Append.tiles('GOKU')
    assert new['music_bits']==old['music_bits']
    for name in C.TABLES:assert new['tables'][name]==p['tables'][name]
    assert (new['tables']['SoundTestHeroIds'][44],new['tables']['SoundTestVariantLo'][44],
        new['tables']['SoundTestVariantHi'][44],new['tables']['SoundTestVariantValue'][44])==(24,0xe5,0x5f,128)
    for name in C.TABLES[6:]:assert new['tables'][name][44]==old['tables'][name][13]
    for reader in p['lookup_readers']:
        at=C.off(99,reader['PC']);assert image[at:at+3]==b'\xbd'+p['bases'][reader['table']].to_bytes(2,'little')
    assert [image[C.off(99,pc):C.off(99,pc)+2] for pc in p['navigation_bound_sites']]==[bytes((0xa2,44)),bytes((0xe0,45))]
    mask=bytearray(len(raw))
    for r in rows:mask[r['offset']:r['offset']+len(r['after'])]=bytes([1])*len(r['after'])
    assert all(a==b or mask[i] for i,(a,b) in enumerate(zip(raw,image)))
    assert len(raw)==len(image)
    other=bytearray(raw);other[C.off(50,0xc4b4)]^=1
    combined=C.apply(other);assert C.apply(combined,True)==bytes(other)
    q=dict(passed=True,utc=datetime.now(timezone.utc).isoformat(),source_only=True,Mesen=False,ROM_files=0,
        Downloads_writes=0,parent_SHA256=C.H(raw),menu_only_SHA256=C.H(image),bank99_only=True,
        journal_rows=len(rows),journal_bytes=sum(len(r['after']) for r in rows),
        old44_tables_names_music_bits_preserved=True,all45_rows_resolve=True,
        bytes_outside_exact_journal_unchanged=True,typed_lookup_readers=14,navigation_bounds=2,
        inverse_exact=True,disjoint_composition_pass=True,metadata=p['metadata'],
        capacity=check_capacity(image,p),variant_transaction=transactions(image,p),
        bindings={Path(f).name:C.H(Path(f).read_bytes()) for f in (__file__,C.__file__,C.Append.__file__)})
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('GOKU_MENU_45 PASS old44 preserved; native transaction cases='+str(q['variant_transaction']['actual_native_transaction_cases'])+
        '; free header bytes='+str(p['metadata']['header_free_bytes'])+
        '; remaining rows22='+str(p['metadata']['additional_rows_22_char_names'])+
        '; remaining rows1='+str(p['metadata']['additional_rows_1_char_names']))


if __name__=='__main__':main()
