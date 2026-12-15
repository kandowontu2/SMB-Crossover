"""Record root's explicit UI-only split of the qualified PRG111 tail."""
import json
from pathlib import Path
from hashlib import sha256


def main():
    proof=json.loads(Path('build/ff-main-hot-lag-1214/receipt.json').read_bytes())['PRG111_UI_funding_1214']
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image=sha256(raw).hexdigest()
    assert proof['passed']and proof['owner_reader_qualification']and proof['current_SHA256']==image
    assert image=='a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8'
    at=16+111*8192+0x1e1a
    assert raw[at:at+480]==bytes([255])*480
    result=dict(granted=True,parent=image,physical_PRG=111,A_CPU=[0xbe1a,0xbffa],
        physical_offset=at,bytes=480,preimage_SHA256=sha256(raw[at:at+480]).hexdigest(),
        owners=[dict(name='lives portrait bridge',start=0xbe1a,end_exclusive=0xbefa,capacity=224),
                dict(name='canonical-name auxiliary helpers',start=0xbefa,end_exclusive=0xbfba,capacity=192),
                dict(name='lives portrait CHR-loan tail (explicit revised root grant)',start=0xbfba,end_exclusive=0xbffa,capacity=64)],
        constraints=['Preserve complete music pool A000..<BE1A and vectors BFFA..<C000.',
          'A-window UI execution only; all actor/health/power/EXP/music state must be preserved.',
          'This source-qualified initialized-producer lease is not helper behavior/native qualification.',
          'Do not expand either owner into adjacent reservations without an explicit revised split.'],
        qualification=proof)
    Path('docs/qa/ui-prg111-grant-1214.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Granted UI-only111 BE1A..<BFFA, split224/192/64',flush=True)


if __name__=='__main__':main()
