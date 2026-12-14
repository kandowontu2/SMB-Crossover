"""Verify the integrated browser, score and gameplay image. No ROM files."""
import json
from pathlib import Path
from unittest.mock import patch
import component_quick_menu_1213 as Menu
import compose_quick_music_1213 as C
import check_kirby_joint_irq_1211 as IRQ
from compose_turtle_variants_1213 import Lease,Selector
from verify_native_relocation import NesMPU

off,H=C.off,C.H

def reverse(image,journal):
    raw=bytearray(image)
    for row in journal['menu']:
        start=row['offset']
        data=bytes.fromhex(row['before'])
        assert H(raw[start:start+len(data)])==row['after']
        raw[start:start+len(data)]=data
    kirby=Lease.Holes.C.Kirby.V1.source()[0][128:]
    for a,z in ((0x91cc,0x92af),(0x92cd,0x943c),(0x996b,0x9a62)):
        raw[off(104,a):off(104,z)]=kirby[a-0x8000:z-0x8000]
    start=off(50,C.Host.START)
    dw=Selector.Dw.program()['old']['source_payload']
    n=journal['host_bytes']
    raw[start:start+n]=dw[C.Host.START-0xa000:C.Host.START-0xa000+n]
    raw[off(9,0xaa5c):off(9,0xaa5e)]=bytes.fromhex('d6aa')
    raw[off(126,0x99fe):off(126,0x9a10)]=bytes.fromhex('ad0260c90fd008a9fb8d15514c00b84c54c8')
    assert H(raw)==C.PARENT
    return bytes(raw)

def routes(image,s):
    mem=bytearray(65536)
    for bank,pc in ((50,0xc000),(126,0x8000)):
        start=off(bank,pc)
        mem[pc:pc+8192]=image[start:start+8192]
    cases=0
    for menu in (0,8):
        for hero in (17,18,43):
            for variant in range(256):
                for roll in (0,1):
                    mem[0x6002],mem[0x7307],mem[0x73c9],mem[0x5fe5],mem[0x5feb]=9,menu,hero,variant,roll
                    c=NesMPU(memory=mem,pc=0x99fe)
                    for _ in range(30):
                        if c.pc in (0xc854,s['QActive']):break
                        c.step()
                    quick=bool(variant&32) and (menu!=8 or hero==43)
                    assert c.pc==(s['QActive'] if quick else 0xc854)
                    assert mem[0x5116]==(0xb2 if quick else 0xa6)
                    cases+=1
    return cases

def main():
    raw=Menu.ROM.read_bytes()
    image=C.compose(raw)
    with patch.object(C.Host,'SOURCE',C.SOURCE):host=C.Host.program(True)
    j=dict(menu=[dict(offset=r['offset'],before=r['before'].hex(),after=H(r['after'])) for r in Menu.plan(raw)],
           host_bytes=len(host['images']['QM']))
    assert reverse(image,j)==raw
    assert image[1048592:]==raw[1048592:] and image[:16]==raw[:16]
    assert image[off(104,0x8000):off(104,0x8044)]==image[off(126,0x8000):off(126,0x8044)]
    q=dict(passed=True,parent=H(raw),candidate=H(image),undo=j,irq=IRQ.fixed(raw,image),
           variant_cases=routes(image,host['symbols']),scope='Dispatch and static vector checks. Native playback tested separately.',
           sources={Path(p).name:H(Path(p).read_bytes()) for p in (__file__,C.__file__,C.Host.__file__,Menu.__file__,C.Host.Score.__file__)})
    (C.OUT/'source.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print(q['candidate'],j['host_bytes'],q['variant_cases'])

if __name__=='__main__':main()
