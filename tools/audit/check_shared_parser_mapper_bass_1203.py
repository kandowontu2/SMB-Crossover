"""Bass-only exact own-A-restore supplement to the frozen parser ledger.

The original FF/Sonic/Mario/Hogan protocol is unchanged. Bass's existing C
window audio wrapper saves CurrentBank on the CPU stack, temporarily maps85,
then restores precisely that saved interrupted A bank at A2:CC03.
"""
from pathlib import Path
from unittest.mock import patch

import check_shared_parser_mapper_1203 as Original

H = Original.H
BASE_SHA = '21f89014afa8df994a2f917f7448031488beb6e1669fb8915053cc7839e724a1'
BASS_SOURCE_SHA = 'b27d33b2069322f30fe262b4166b36869b302a5f846f5a4ae01846e3c1230d6f'


def qualify(raw, names=('BASS',), limit=None):
    assert tuple(names) == ('BASS',)
    assert H(Path(Original.__file__).read_bytes()) == BASE_SHA
    source = Path('src/bass_audio.s')
    assert H(source.read_bytes()) == BASS_SOURCE_SHA
    image = Original.Batch.joint_prototype(raw)[0]
    at = 16+34*8192+(0xCBF6&8191)
    code = bytes.fromhex('ad450148a9858d15512007cc688d155160')
    assert raw[at:at+len(code)] == image[at:at+len(code)] == code
    text = source.read_text()
    body = text.split('.proc BassNativeAudioTick', 1)[1].split('.endproc', 1)[0]
    assert all(token in body for token in ('lda CurrentBank', 'pha', 'BankPRGA #.bank(BassSfxLand)',
                                          'jsr BassSourceAudioTick', 'pla', 'BankPRGA a'))
    with patch.dict(Original.RESTORES, {(0xA2, 0xCC03): '2007cc688d1551'}):
        result = Original.qualify(raw, names=names, limit=limit)
    result.update(source_SHA256=H(Path(__file__).read_bytes()),
                  original_strict_mapper_SHA256=BASE_SHA,
                  exact_Bass_source_SHA256=BASS_SOURCE_SHA,
                  additional_restore=dict(mapped_tag=0xA2, PC=0xCC03,
                      caller_prefix_PC=0xCBF6, exact_prefix=code.hex(),
                      PC_minus4_to_plus3='2007cc688d1551',
                      saved_value='CurrentBank0145 pushed before temporary map85; PLA immediately precedes STA5115',
                      only_symbolic_value='the actual interrupted logical A; every retained I/O remains literal'))
    return result
