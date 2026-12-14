"""Compare adapted DMC requests against source while executing the actual CPU gate."""
from collections import Counter
import json
from pathlib import Path
from silius_bridge_1214 import check, SOURCE, ROOT, S
from component_celeste_dmc_1214 import BASE

# Short attacks from the installed kit, preserving source rates for valid requests.
SLOTS={0xb0:0,0xc0:1,0xd0:2,0xe0:5,0xf0:6}
TABLE=0xbe00


def adapt(request):
    rate,level,addr,length=request
    if request==bytes.fromhex('8d1040a9'):
        # The source indexes beyond its table into fixed-bank instructions.
        rate,level,addr=13,52,0xe0
    elif rate>15 or level!=52 or length not in (62,63):
        raise ValueError(request.hex())
    return bytes((rate,level,(BASE-0xc000)//64+SLOTS[addr],3))


def install(mem):
    rom=S.ROM.read_bytes()
    at=16+125*8192
    mem[0xc000:0xe000]=bytes(8192)
    mem[0xe000:]=rom[at:at+8192]
    for pc in (0x8758,0x875f,0x8766,0x876d):
        assert bytes(mem[pc:pc+3])==bytes.fromhex('b951bf')
        mem[pc+1:pc+3]=TABLE.to_bytes(2,'little')
    for i in range(0,208,4):
        req=bytes(mem[0xbf51+i:0xbf55+i]) if i<112 else bytes.fromhex('8d1040a9')
        mem[TABLE+i:TABLE+i+4]=adapt(req)


def observer(counts,source):
    def observe(song,events):
        data=bytearray(events)
        for j in range(0,len(data),2):
            if data[j]!=16:
                continue
            assert data[j:j+8:2]==bytes([16,17,18,19])
            req=bytes(data[j+1:j+8:2])
            if source:
                req=adapt(req)
                data[j+1:j+8:2]=req
            assert req[0]<=15 and req[1]==52 and 219<=req[2]<=225 and req[3]==3
            counts[song,req.hex()]+=1
        return data
    return observe


def main():
    raw=Path('C:/NES/Journey to Silius (USA).nes').read_bytes()
    assert S.H(raw)==SOURCE
    plan=json.loads((ROOT/'docs/qa/silius-state-1214.json').read_bytes())
    expected=Counter()
    actual=Counter()
    # Compare the byte streams after normalizing only the four DMC registers.
    rows=check(raw,plan,observe=observer(expected,True),reference=True)
    for key,row in rows.items():
        plan['areas'][str(key)]['comparison_hash']=row['hash']
    verified=check(raw,plan,prepare=install,observe=observer(actual,False))
    assert expected==actual and all(any(s==key for s,_ in actual) for key in rows)
    report=dict(rows=verified,requests=sum(actual.values()),slots=SLOTS,
        parent=S.H(S.ROM.read_bytes()),scope='Injected CPU test with E125 preselected. Adapted short samples. No DMA, routing or listening test.')
    out=ROOT/'build/silius-kit-1214/proof.json'
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
