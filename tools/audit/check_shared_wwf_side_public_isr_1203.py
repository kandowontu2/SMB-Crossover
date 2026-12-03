"""Normal-ready source-API supplement to immutable6aa2 ISR core.

The sole additional symbolic mapper event is the NMI-only CHR publisher's
own-A restoration at fixed FE:80A8. Its exact CurrentBank/PHA/mapBE/JSR/TAX/
PLA/STA5115/TXA ancestry is bound; no other hardware event is relaxed.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_shared_wwf_side_isr_1203 as Core

H=lambda data:sha256(data).hexdigest()
CORE_SHA='6aa2fb2fb7a0ef18deb6c1fedb46e033386f08ef8fe9fc0acae28a9bd1622571'
MM_SOURCE_SHA='83a46b7e0900f0bca284fbbb3a4436f583b004bb762f79f3a2358d72131cd8cb'
NAMES=('PORTRAIT:LEONARDO','PORTRAIT:RAPHAEL','PORTRAIT:MICHELANGELO',
       'PORTRAIT:DONATELLO','BOX:BASS')


def qualify(raw,names=NAMES,limit=None):
    assert set(names)<=set(NAMES)
    assert H(Path(Core.__file__).read_bytes())==CORE_SHA
    assert H(Path('src/mmc5.s').read_bytes())==MM_SOURCE_SHA
    image=Core.C.transform(raw)
    at=16+126*8192+(0x809A&8191)
    code=bytes.fromhex('ad450148a9be8d1551203da0aa688d15518a')
    assert raw[at:at+len(code)]==image[at:at+len(code)]==code
    source=Path('src/mmc5.s').read_text()
    bridge=source.split('StartPublication:\n',1)[1].split('::DwResidentGraphicsSelector:',1)[0]
    assert all(t in bridge for t in('lda CurrentBank','pha','sta MMC5_PRG_BANK_A',
               'jsr X5PublishChr','tax','pla','txa'))
    with patch.dict(Core.RESTORES,{(0xFE,0x80A8):'3da0aa688d1551'}):
        value=Core.qualify(raw,names=names,limit=limit)
    value.update(public_protocol_SHA256=H(Path(__file__).read_bytes()),
        executed_core_SHA256=CORE_SHA,
        additional_restore=dict(tag=0xFE,PC=0x80A8,full_bridge_PC=0x809A,
            full_bridge_bytes=code.hex(),signature_PC_minus4='3da0aa688d1551',
            saved_value='CurrentBank0145 pushed before temporary BE CHR publication; PLA immediately before STA5115',
            source_path='src/mmc5.s',source_SHA256=MM_SOURCE_SHA),
        retained_counterexample=dict(stage='Frozen-core6aa2 normal-public protocol smoke',
            name='PORTRAIT:LEONARDO',cut=[-1,0x166],vector='nmi',
            mismatch='FE80A8 oldD9/newD7 own-A restore in the existing pending mapper gap; no other vector event or final state difference.'),
        all_non_own_A_vector_and_foreground_hardware_effects_strict=True)
    return value
