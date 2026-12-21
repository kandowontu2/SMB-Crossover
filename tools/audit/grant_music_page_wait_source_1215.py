"""Record a reviewed source-only music lease; no ROM mutation or delivery."""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def run(out):
    path=ROOT/'docs/qa/music-wait-retirement-1215.json';blob=path.read_bytes();q=json.loads(blob)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    assert q['parent_SHA256']==H(raw)=='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
    assert q['source_SHA256']==H((ROOT/'tools/audit/audit_music_wait_retirement_1215.py').read_bytes())
    assert q['packed_payload_end']==13243 and q['tail_not_compressed_payload']
    start=1048592+755*1024+955
    assert bytes.fromhex(q['source_preimage'])==raw[start:start+69]
    baseline={r['marker']:r for r in q['cold_entries']};assert set(baseline)=={0,165}
    variants=q['complete_tail_independence_variants'];assert len(variants)==4
    for item in variants:
        assert len(bytes.fromhex(item['tail_hex']))==69
        assert {r['marker']for r in item['entries']}=={0,165}
        for r in item['entries']:
            assert all(r[k]for k in('all11_outputs_exact','all4_full_RAM_banks_exact','full_cookie_exact','required_reader_restore_exact'))
            assert r['cycles']==baseline[r['marker']]['cycles']
    assert q['current_chained_headers']==162
    assert all(755 not in v for v in q['chained_domains'].values())
    assert all(755 not in v for v in q['fixed_suffix_domains'].values())
    assert q['proposed_RAM']==[0xd900,0xd959]
    assert not q['Sunny_direct_or_256indexed_intersections']and not q['Sunny_direct_edges']
    assert q['Sunny_complete_CFG']==1009 and q['Zelda_complete_CFG']==1238
    grant=dict(status='ROOT_GRANTED_SOURCE_EXPERIMENT_ONLY',installable=False,Mesen=False,ROM_files=0,
        authority='Root reviewed current reader closure and four tail mutations under both actual bootstrap readers. Existing joint-music ownership; no additional ROM/RAM bank.',
        parent_SHA256=H(raw),retirement_receipt=path.relative_to(ROOT).as_posix(),retirement_SHA256=H(blob),
        retirement_source_SHA256=q['source_SHA256'],recorder_SHA256=H(Path(__file__).read_bytes()),
        source_child=dict(physical_CHR=755,offset_half_open=[955,1022],file_half_open=[start,start+67],
            maximum_bytes=67,preimage=raw[start:start+67].hex(),reserved_unchanged=[1022,1024]),
        runtime_children=[dict(physical_WRAM=4,CPU_half_open=[0xd900,0xd943],maximum_bytes=67,role='Temporary genuine-normal-NMI wait'),
            dict(physical_WRAM=4,CPU_half_open=[0xd943,0xd959],maximum_bytes=22,role='Fresh generic gateway/table split')],
        existing_sources=dict(physical_PRG=14,CPU_half_open=[0xa2ec,0xa580],physical_CHR=493,offset_half_open=[512,1024]),
        strict_runtime_bounds=dict(EXT=[0xda2c,0xdbfe],AUX=[0xd767,0xd780]),
        conditions=[
            'Complete original version11 bootstrap first; retain all11 outputs and full53/59/0B/03 cookie.',
            'Remount and verify complete worker/split before every use. Cookie alone does not authenticate temporary code.',
            'Before every later DB00/D900 bootstrap entry, existing A62 must copy and independently verify all original1024 prefix bytes. No partial bootstrap.',
            'Preserve live D9E1..<DA26 reader, DA26..<DA2C state, Sunny publicD780/core and ZeldaDC00..<DF68.',
            'EXT<=466 and AUX<=25. Contiguous488-byte EXT is rejected; no neighboring ranges are granted.',
            'Wait only under proved actual Start/Mode0/menu2/cache-invalid/empty-queue producer with coherent A14/C4/low5-or6 mappings. Prove deferred-name/CHR work cannot be generated, not only head0.',
            'Preserve AXYP/SP/live stack, low5113, live ZP, FarCall SMC, PPU cursor/buffer/mapping, DisableScreenFlag and exact Mirror_PPUMASK. Bind actual post-wait A62 refusal.',
            'Other page paths retain original blocking behavior: BGM test, in-game requests and nonempty or pending queues. No artificial controller reads/lag-counter writes.',
            'Require exact preimage/inverse, output/notes/cookie, cold/warm/fault/retry and interrupt source checks before root native/timing qualification.',
            'No installation/public candidate/Drive replacement. Further producer expansion needs separate checks; detached states and old savestates are excluded.'
        ])
    out.mkdir(parents=True,exist_ok=True);data=(json.dumps(grant,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(data)
    (ROOT/'docs/qa/allocations/music-page-wait-1215.json').write_bytes(data)
    print('SOURCE_MUSIC_WAIT_GRANTED',H(blob),start,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
