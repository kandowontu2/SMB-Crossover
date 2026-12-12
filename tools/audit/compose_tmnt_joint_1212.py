"""Reproducible private MMC5 composite. No cached ROM, asset dumps or backup."""
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json

import compose_tmnt_packed_1212 as Packed
import component_tmnt_host_1212 as Host
import compose_scrooge_dw_1212 as Dw
import optimize_tmnt_host_1212 as Fast
import optimize_tmnt_reader_1212 as Reader

ROOT,H,off,Area=Host.ROOT,Host.H,Host.off,Host.Base.Pit.Area
ROM=Host.Current.ROM
PARENT=Packed.PARENT
OUT=ROOT/'build/tmnt-joint-1212/receipt.json'
TURTLES=('LEONARDO','RAPHAEL','MICHELANGELO','DONATELLO')


def rebuild(image):
    """Recreate prior bytes from existing cartridge peers, source, and old host."""
    v=bytearray(image)
    def put(b,pc,value):
        a=off(b,pc)
        v[a:a+len(value)]=value
    old=Host.Base.program()
    for name,blob in old['a']['images'].items():
        pc,cap=Host.SLOTS[name]
        pad=Host.Joint.source_music(off(102,pc)+len(blob),cap-len(blob))
        ea=max(0,{0xbd60:0xbd5b,0xbe60:0xbe40}.get(pc+cap,0)-pc-len(blob))
        # Unreachable SEC/RTS and PLA/AND #15/RTS from the longer old host.
        tail={0xbd60:b'\x38\x60',0xbe60:b'\x68\x29\x0f\x60'}.get(pc+cap,b'')
        put(102,pc,bytes(blob)+b'\xea'*ea+tail+pad[ea+len(tail):])
    for pc,x in ((0xdfe8,'ad0260c906f00bc90cf007c912f0034cfe99a9e64cf1c8'),
                 (0xc8f1,'8d15514c60beea'),(0xc94b,'ea'*7),(0xc9aa,'ea'*7)):
        put(38,pc,bytes.fromhex(x))
    payload=Packed.K.C.Kirby.V1.source()[0][128:]
    for b in (104,107):
        put(b,0x8000,payload[(b-104)*8192:(b-103)*8192])
    dw=Dw.program()['old']['source_payload'][8192:]
    for pc,size in (*Packed.SLOTS.values(),(0xc3da,len(Fast.program()['helper']['images']['TN_HOST_HELPER']))):
        put(50,pc,dw[pc-0xc000:pc-0xc000+size])
    put(110,0xfcc0,image[off(127,0xfcc0):off(127,0xfd52)])
    if H(v)!=PARENT and H(ROM.read_bytes())==PARENT:
        from collections import Counter
        err=Counter(((i-16)//8192,(i-16)%8192//256)for i,(x,y)in enumerate(zip(v,ROM.read_bytes()))if x!=y)
        raise AssertionError((dict(err),[hex(0xa000+(i-16)%8192)for i,(x,y)in enumerate(zip(v,ROM.read_bytes()))if x!=y][:20]))
    assert H(v)==PARENT,H(v)
    return bytes(v)


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


@lru_cache(None)
def program():
    raw=ROM.read_bytes()
    if H(raw)!=PARENT:raw=rebuild(raw)
    # The frozen standalone validator was written against the WWF nightly.
    prior=SimpleNamespace(C=SimpleNamespace(parent=lambda:raw,compose=lambda data:data))
    with patch.object(Packed,'Parent',prior):p=Reader.program()
    host=Fast.program()
    assert H(p['packed'])=='a5967fc9570e608b63bf3ed40685c8451a87626f8cf166549b1b5192c4d2b063'
    assert all(host['symbols']['TnNative'+k]==v for k,v in p['APIs'].items())
    with patch.object(Host,'program',return_value=host):
        rows=Host.plan(raw)
    records=tuple(sorted((*p['records'],*rows),key=lambda r:r['offset']))
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(records,records[1:]))
    image=Packed.apply(raw,records)
    assert Packed.apply(image,records,True)==rebuild(image)==raw
    assert image==Host.apply_rows(p['packed'],rows)
    return dict(**host,player=p,records=records,raw=raw,image=image)


def compose(raw):
    p=program()
    assert H(raw)==PARENT and raw==p['raw']
    return p['image']


def inverse(image):
    old=rebuild(image)
    assert compose(old)==image
    return old


def main():
    raw=parent()
    p=program()
    image=compose(raw)
    assert inverse(image)==raw
    rows=[dict(bank=x['bank'],pc=x['PC'],role=x['role'],size=len(x['after']),before=H(x['before']),after=H(x['after']))for x in p['records']]
    q=dict(passed=True,private=True,source_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        bindings={Path(x).name:H(Path(x).read_bytes())for x in (__file__,Host.__file__,Packed.__file__,Fast.__file__,Reader.__file__)},
        roles=Host.ROLES,tracks=Host.TRACKS,rows=rows,changed_bytes=sum(x!=y for x,y in zip(raw,image)),
        unchanged_CHR_SHA256=H(image[1048592:]),mapper=5,size=len(image),installed_parent_reconstructed=True)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Joint MMC5 candidate',H(image),len(rows),q['changed_bytes'])


if __name__=='__main__':main()
