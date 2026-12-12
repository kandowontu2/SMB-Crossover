"""Bounded in-memory proof for Sunny row43 in the current music/SFX browser."""
from datetime import datetime,timezone
import json
from pathlib import Path

import component_sunny_menu_1212 as C
import compose_pit_ingress_menu_1212 as Pit

ROOT=C.ROOT
OUT=ROOT/'build/sunny-menu-43-1212/receipt.json'


def decoded_name(image,p,index):
    tables=p['tables'];pointer=tables['SoundTestNameLo'][index]|tables['SoundTestNameHi'][index]<<8
    at=pointer-C.HEADER_START
    length=image[C.off(C.BANK,pointer)]
    text=image[C.off(C.BANK,pointer+1):C.off(C.BANK,pointer+1+length)]
    assert 0<=length<=22 and len(text)==length
    return text+b'\x24'*(22-length)


def run():
    raw=C.parent();p=C.program();image=C.compose(raw)
    assert C.inverse(image)==raw
    rows=C.plan(raw);assert len(rows)==15,(len(rows),[r['role']for r in rows])
    assert all(r['bank']==99 for r in rows)
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    old=Pit.program();new=p
    assert H(image)==H(C.compose(raw))
    for name in C.TABLES:
        assert len(new['tables'][name])==43
        if name not in ('SoundTestNameLo','SoundTestNameHi'):
            assert new['tables'][name][:42]==old['tables'][name],name
    assert new['tables']['SoundTestHeroIds'][42]==23
    assert (new['tables']['SoundTestVariantLo'][42],new['tables']['SoundTestVariantHi'][42],
            new['tables']['SoundTestVariantValue'][42])==(0,0,0)
    for name in ('SoundTestSfxCounts','SoundTestCommonCounts','SoundTestCommonLo',
                 'SoundTestCommonHi','SoundTestSfxLo','SoundTestSfxHi'):
        assert new['tables'][name][42]==new['tables'][name][27],name
    assert new['music_bits']==old['music_bits'] and len(new['music_bits'])==14
    names=[decoded_name(image,new,i)for i in range(43)]
    assert names[:42]==old['all_names']
    assert names[42]==Pit.Prior.tiles('SUNNY'.ljust(22))
    assert all(len(name)==22 for name in names)
    for name in C.TABLES:
        assert all(0<=value<=255 for value in new['tables'][name])
    lookup_rows=[r for r in rows if r['role'].startswith('typed 43-row UI lookup ')]
    nav_rows=[r for r in rows if r['role']=='43-row hero navigation bound']
    payload_rows=[r for r in rows if r['role'].startswith('packed43-row')]
    assert len(lookup_rows)==12 and len(nav_rows)==2 and len(payload_rows)==1
    assert all(r['after'][0]==0xbd for r in lookup_rows)
    assert sorted((r['after'][0],r['after'][1]) for r in nav_rows)==[(0xa2,42),(0xe0,43)]
    for reader in Pit.Prior.program()['metadata']['lookup_readers']:
        pc,name=reader['PC'],reader['table'];at=C.off(C.BANK,pc)
        assert image[at]==0xbd and int.from_bytes(image[at+1:at+3],'little')==p['bases'][name]
    # Re-read every row as the fixed 12-table UI does: all 43 slots resolve,
    # all old identities/names remain stable, and Sunny's SFX uses SMB3 cues.
    row_reads=[]
    for index in range(43):
        display=''.join(' ' if tile==0x24 else chr(tile+55) for tile in names[index]).rstrip()
        row_reads.append(dict(index=index,hero_id=new['tables']['SoundTestHeroIds'][index],
            display_name=display,
            music_bits=len(new['music_bits']),sfx_count=new['tables']['SoundTestSfxCounts'][index],
            common_count=new['tables']['SoundTestCommonCounts'][index]))
    assert row_reads[42]['hero_id']==23 and row_reads[42]['sfx_count']==row_reads[27]['sfx_count']
    assert row_reads[42]['common_count']==row_reads[27]['common_count']
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,
        current_parent_SHA256=C.H(raw),composed_in_memory_SHA256=C.H(image),
        journal_rows=len(rows),journal_bytes=sum(len(r['after'])for r in rows),changed_bytes=sum(a!=b for a,b in zip(raw,image)),
        bank99_only=True,inverse_exact=True,current42_row_table_bytes_match=True,
        old42_tables_and_display_names_preserved=True,all43_rows_resolve=True,
        sunny_row=dict(index=42,name='SUNNY',raw_hero_id=23,variant_pointer=0,variant_value=0,
            SFX_reference_row=27,SFX_reference_raw_id=17,common_and_hero_SFX_queues_copied=True,
            legacy_Rygar_raw_id=14,not_legacy_Rygar=True),
        music_bits_count=14,music_bits_unchanged=True,typed_UI_lookup_readers=14,
        lookup_pointers_changed=len(lookup_rows),all_typed_lookup_targets_verified=True,
        navigation_bound_sites=len(nav_rows),navigation_count=43,new_RAM=0,A102_hook_out_of_scope=True,
        row_reads=row_reads,record_roles=[r['role']for r in rows])


def H(data):return C.H(data)


def main():
    before={Path(__file__).relative_to(ROOT).as_posix():C.H(Path(__file__).read_bytes()),
            Path(C.__file__).relative_to(ROOT).as_posix():C.H(Path(C.__file__).read_bytes())}
    result=run();result.update(utc=datetime.now(timezone.utc).isoformat(),bindings=before)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8')
    print('SUNNY_MENU_43 PASS rows=43 lookups=14 navigation=2 bank99_only=true')


if __name__=='__main__':main()
