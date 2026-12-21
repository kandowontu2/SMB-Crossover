"""Bind the nested A62 source gate to its reviewed compact eager parent."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import study_music_eager_boot_funding_1215 as F

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def main(out):
    path=ROOT/'docs/qa/music-eager-boot-funding-1215.json';blob=path.read_bytes();q=json.loads(blob)
    raw=F.S.ROM.read_bytes();p=F.program();at=16+62*8192+0x154
    old=p['before']['images']['SY_ROM_BOOT'];new=p['after']['images']['SY_ROM_BOOT']
    assert q['parent_SHA256']==H(raw)=='a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
    assert q['source_SHA256']==H(Path(F.__file__).read_bytes())
    assert raw[at:at+278]==old and len(new)==244 and H(new)==q['after_SHA256']
    assert q['public_comparison']['passed']and q['public_comparison']['exact_AXYP_SP_live_stack_ZP_all_RAM_maps_PPU_IO']
    assert [(r['kind'],r['cases'])for r in q['public_comparison']['cases']]==[('warm',256),('visible_refusal',256),('cold',2)]
    assert len(q['public_comparison']['fault_readbacks'])==5
    for row in p['after']['instructions']:
        if row['op']in('JSR','JMP')and row['mode']=='abs':
            assert not 0xa248<=row['operand']<0xa275
        if row['mode']=='rel':assert not 0xa248<=row['operand']<0xa275
    grant=dict(status='ROOT_GRANTED_SOURCE_EXPERIMENT_ONLY',installable=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),funding_receipt=path.relative_to(ROOT).as_posix(),funding_SHA256=H(blob),
        funding_source_SHA256=q['source_SHA256'],recorder_SHA256=H(Path(__file__).read_bytes()),
        compact_parent=dict(physical_PRG=62,CPU_half_open=[0xa154,0xa248],bytes=244,SHA256=H(new)),
        child=dict(physical_PRG=62,CPU_half_open=[0xa248,0xa275],file_half_open=[at+244,at+289],
            maximum_bytes=45,original_preimage=raw[at+244:at+289].hex(),post_compact_preimage='ea'*45),
        requirements=[
            'Compose only after the exact reviewed compact full eager constructor. Preserve all244 parent bytes and both entry/public caller contracts.',
            'Gate only the existing page-wait source lifetime. No new RAM allocation, partial bootstrap, release or installation permission.',
            'Prove all external entry/data-reader closure. The source study identifies only publicA154 but does not itself qualify a new callable tail.',
            'Mode0/menu2, invalid generic cache, empty/pending-free text and CHR queues, coherent A/C shadows and low-bank selector must all be established before normal NMI.',
            'FarCall or hardware A-window loan must restore the exact native A14 map before NMI. Preserve all typed page-decoder registers/live stack/SMC/state and fallback behavior.',
            'Retain original1024-byte eager copy/readback, full boot outputs/cookie, Sunny/Zelda/public wrappers and original decode failures.',
            'Any unconsumed child bytes stay reserved. Readonly padding is not a neighboring grant. Qualify runtime/native timing before delivery.'
        ])
    out.mkdir(parents=True,exist_ok=True);data=(json.dumps(grant,indent=2)+'\n').encode()
    (out/'receipt.json').write_bytes(data);(ROOT/'docs/qa/allocations/music-wait-gate-1215.json').write_bytes(data)
    print('MUSIC_WAIT_GATE_SOURCE_GRANTED',H(new),'A248..<A275',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args().output)
