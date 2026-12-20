"""Private header-local BG11 FIFO source experiment; no generic publisher edit.

Uses only the existing1280-byte executable header and packet. The constant
restore requires the typed native-area BG11 contract qualified separately.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse
import json
import study_jay_kernel_early_1215 as Early
import study_jay_fifo_current_1215 as Joined

H = lambda value: sha256(value).hexdigest()
ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
PIN = 'a1464b5bae60663f3bf586fcfa0691d82fd3ecd8f875912a82cfcf556789e8f1'
ORIGINAL_PROGRAM = Early.program
ORIGINAL_REFERENCE = Joined.reference


def program(old,quantum=32):
    mapper = Early.MAPPER_NEW
    assert mapper.count(' stx $5123\n') == 1
    mapper = mapper.replace(' stx $5123\n',' stx $512b\n')
    pump = Early.G.F.PUMP
    before = ' lda #251\n sec\n sbc $bfc4\n'
    assert pump.count(before) == 1
    assert ' lda $bfc5\n cmp #3\n bne FullQuantum\n'+before in pump
    pump = pump.replace(before,' lda #251\n sbc $bfc4\n')
    before = 'PublishReload:\n stx $0146\nPublishCount:'
    assert pump.count(before) == 1
    pump = pump.replace(before,'RestoreBg11:\n lda #3\n sta $512b\nPublishReload:\nPublishCount:')
    make = Early.G.clone(ORIGINAL_PROGRAM,[
        ("fit['header_used']==1279","fit['header_used']==1280"),
    ],dict(MAPPER_NEW=mapper))
    with patch.object(Early.G.F,'PUMP',pump):
        code,labels,fit = make(old,quantum)
    fit.update(BG11_source_mapping=True,restores_BG11_physical_page=3,
        writes_ReloadCHRBank=False,carry_funding='CMP BFC5,#3 equal fallthrough sets C1; LDA#251 preserves it; retire SEC only there',
        producer_restore_before_Count_last=True,generic_publisher_unchanged=True)
    return code,labels,fit


def reference(quantum=32):
    # Existing joined recipe rebinds font and frontend entries by actual labels.
    ORIGINAL_REFERENCE.cache_clear()
    try:
        with patch.object(Early,'program',lambda old,**kwargs:program(old,quantum)):
            return ORIGINAL_REFERENCE()
    finally:
        ORIGINAL_REFERENCE.cache_clear()


def compose(raw,quantum=32):
    with patch.object(Joined,'reference',lambda:reference(quantum)):
        return Joined.compose(raw)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--quantum',type=int,choices=(16,32,64),default=32)
    args = parser.parse_args()
    raw = ROM.read_bytes()
    assert H(raw) == PIN
    image = compose(raw,args.quantum)
    _,_,info = reference(args.quantum)
    result = dict(passed=True,layout_only=True,source_only=True,native_qualified=False,installable=False,
        allocation_granted=False,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        quantum=args.quantum,fit=info['fit'],labels=info['labels'],
        publisher_129_bytes_literal=(image[16+62*8192+0xD3:16+62*8192+0x154] == raw[16+62*8192+0xD3:16+62*8192+0x154]),
        source_SHA256=H(Path(__file__).read_bytes()),
        remaining=['Native area/BG11 producer closure and source constructors/protocol',
            'Actual first-pump all-other-CHR invariants, sync fallback/failure/reentry',
            'Native PPU raster/scroll/CHR restoration and timing; root owns Mesen'])
    args.output.mkdir(parents=True,exist_ok=True)
    path = args.output/'receipt.json'
    previous = json.loads(path.read_text()) if path.exists() else {}
    previous['BG11_layout'] = result
    path.write_text(json.dumps(previous,indent=2)+'\n')
    assert ROM.read_bytes() == raw
    print('BG11_LAYOUT',H(image),info['fit']['header_used'],flush=True)


if __name__ == '__main__':
    main()
