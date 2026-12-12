"""Root resource decision for the narrow current MMC5 music archive range."""
from pathlib import Path
import json
import compose_sunny_music_hud_1212 as C

ROOT,H=C.ROOT,C.H
OUT=ROOT/'build/sunny-storage-1212/receipt.json'


def main():
    names=('celeste-chr-tail-current','celeste-chr-tail-leases-current','hud-chr-upper-reset','sunny-cache-roster')
    q={name:json.loads((ROOT/'build'/f'{name}-1212/receipt.json').read_bytes())for name in names}
    a,b,h,n=[q[name]for name in names]
    assert a['parent_SHA256']==b['parent_SHA256']==C.PARENT
    assert a['local_render_checks_passed']and a['source_table_keeper_exclusion_passed']
    assert b['passed']and b['normal_initialized_typed_candidate_producer_clauses_passed']
    assert b['prior_exact_current_receipt_SHA256']==H((ROOT/'build/celeste-chr-tail-current-1212/receipt.json').read_bytes())
    assert h['passed']and n['passed']and n['all101_completed']and len(n['rows'])==101
    assert all(r['cache']['foreign_tail_reads']==r['cache']['foreign_private_writes']==0 for r in n['rows'])
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert C.inverse(image)==raw
    for r in C.Hud.plan(raw):assert image[r['offset']:r['offset']+len(r['after'])]==r['after']
    start=1048592+743*1024;end=1048592+756*1024
    asset=(ROOT/'chr/characters/celeste-mario.chr').read_bytes();assert len(asset)==16384
    assert raw[start:end]==asset[3*1024:]
    assert image[1048592:start]==raw[1048592:start]and image[end:]==raw[end:]
    assert image[10]==10 and raw[10]==9 and len(raw)==len(image)==2097168
    archive=C.program()['cache']['data'];assert len(archive)<=end-start
    assert image[start:start+len(archive)]==archive and image[start+len(archive):end]==raw[start+len(archive):end]
    resource=dict(passed=True,allocation_granted=True,parent_SHA256=C.PARENT,candidate_SHA256=H(image),
        CHR=dict(owner='MMC5 joint-music archive',physical_1KiB_pages=list(range(743,756)),bytes=end-start,
                 payload_bytes=len(archive),payload_SHA256=H(archive),remaining_reserved_bytes=end-start-len(archive),
                 prior_owner='Unused tail of exact current Celeste source asset; live body pages740..742 retained'),
        WRAM=dict(header_byte10=10,total_bytes=65536,unchanged_existing_banks=[0,1,2,3],
            new_banks={'4':'Sunny native code, dispatcher and cold kernel','5':'Original Sunny bank12',
                       '6':'Original Sunny bank11','7':'Cold compressed-input scratch'}),
        PRG_reserved=[{'bank':62,'CPU':[0xa0d3,0xa154],'owner':'Compact exact-mapping publisher'},
                      {'bank':62,'CPU':[0xa154,0xa275],'owner':'Sunny cold/warm constructor'},
                      {'bank':110,'CPU':[0xfd52,0xfd80],'owner':'Joint Sunny E bridge and late-play tail'}],
        requires_HUD_upper_reset=True,source_safety=dict(local_all26poses_both_faces=True,current48writer_boundaries=True,
            current54table_bindings=True,current_typed_constructor_and_restore_domains=True,
            actual101_openings_no_foreign_tail_reads_or_new_RAM_writes=True),
        scope='Root grants this range for current normal initialized roster producers and their typed private-frame/FarCall contracts, with the bound HUD repair. Not an arbitrary corrupted-state or old-savestate promise. Does not qualify the final playback build or install it.',
        evidence={name:H((ROOT/'build'/f'{name}-1212/receipt.json').read_bytes())for name in names},
        source_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(resource,separators=(',',':'))+'\n')
    print('Root music storage grant',len(archive),'of',end-start,'bytes')


if __name__=='__main__':main()
