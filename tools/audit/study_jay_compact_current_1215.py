"""Private compact-header/current-font rebase; no FIFO, NMI or delivery."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
import argparse,json
import study_jay_kernel_space_1215 as compact
import study_jay_pending_portrait_1215 as portrait
import study_jay_inner_preserve_1215 as font

current=portrait.current
pending=current.pending
H=lambda b:sha256(b).hexdigest()
FONT=1048592+331*1024


def ranges():return current.ranges()+[(FONT,FONT+257)]


@lru_cache(None)
def reference():
    base=pending.Inputs.current()
    with patch.object(pending,'program',portrait.program):
        image,info=compact.prototype(base)
    assert info['fit']['header_used']==1160
    labels=info['labels']
    gate=labels['PageNoYield']-8
    at=gate-0xb800
    assert info['header'][at:at+8]==bytes((0xad,0xcb,0xbf,0xf0,3,0x20,labels['Yield']&255,labels['Yield']>>8))
    stub=lambda:(b'',dict(NoYield=labels['PageNoYield']),b'',{}, {})
    with patch.object(pending,'program',stub):code,font_labels=font.kernel()
    assert len(code)==256 and base[FONT:FONT+6]==bytes.fromhex('a50848a50948')
    image=bytearray(image)
    image[FONT:FONT+257]=code+b'\xea'
    packet=current.packet.P
    payload=bytearray(packet.carrier(image))
    expected=labels['Expected']-0xb800
    assert payload[expected:expected+16]==info['cookie']
    cookie=bytes.fromhex('aa102014')+sha256(b'Jay compact current font1215\0'+bytes(payload)+code).digest()[:12]
    payload[expected:expected+16]=cookie
    for i,page in enumerate(packet.PAGES):
        lo=packet.CHR+page*1024
        image[lo:lo+1024]=payload[i*1024:(i+1)*1024]
    lo=packet.CHR+packet.WAVE*1024+192
    image[lo:lo+832]=payload[9216:]
    for lo in packet.COOKIE_SITES[:2]:image[lo:lo+16]=cookie
    info=dict(info,cookie=cookie,header=bytes(payload[:1280]),font_code_SHA256=H(code),
              font_labels=font_labels,font_gate=gate)
    assert all(any(lo<=i<hi for lo,hi in ranges())
               for i,(a,b) in enumerate(zip(base,image)) if a!=b)
    return base,bytes(image),info


def compose(raw):
    assert H(raw)==current.PARENT
    base,image,info=reference()
    assert current.packet.Codec.decode(current.packet.P.carrier(raw)[1024:9787],10855)==info['decoded']
    for at in current.HOOKS:assert raw[at]==base[at]
    assert raw[888642:888848]==base[888642:888848]
    assert raw[FONT:FONT+257]==base[FONT:FONT+257]
    result=bytearray(raw)
    for lo,hi in ranges():result[lo:hi]=image[lo:hi]
    return bytes(result)


def inverse(raw,parent):
    expected=compose(parent)
    result=bytearray(raw)
    for lo,hi in ranges():
        assert raw[lo:hi]==expected[lo:hi]
        result[lo:hi]=parent[lo:hi]
    return bytes(result)


def main(output):
    raw=pending.Inputs.S.T.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image,raw)==raw
    _,_,info=reference()
    baseline=portrait.compose(raw)
    old=current.reference()[2]
    old_labels=dict(old['labels'],Entry=0xb850,DecodePass=0xb8f0,PutByte=0xba63,
                    ComparePass=0xbace,DirectByte=0xb88b,DirectIndex=0xbacd)
    rows=[]
    for name in ('JAY MCCRAY','STEVE HERMANN'):
        a,before=compact.source_run(baseline,old_labels,name)
        b,after=compact.source_run(image,info['labels'],name)
        for bank in (1,2,3):
            assert bytes(b.ram[bank][0x1fe0:0x1ff0])==info['cookie']
            b.ram[bank][0x1fe0:0x1ff0]=a.ram[bank][0x1fe0:0x1ff0]
        differences=[(bank,i) for bank in range(8)
                     for i,(x,y) in enumerate(zip(a.ram[bank],b.ram[bank])) if x!=y]
        assert all(bank==1 and 0x1800<=i<0x1fe0 for bank,i in differences),differences[:20]
        native=[i for lo,hi in ((0,0x100),(0x145,0x17b),(0x200,0x800),(0x5c00,0x8000))
                for i in range(lo,hi) if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not native,native[:20]
        assert (a.vram,a.rawtags,a.chr_latches,a.ppuctrl)==(b.vram,b.rawtags,b.chr_latches,b.ppuctrl)
        assert [v['AXYP_SP'][:5] for v in before['public_return']]==[v['AXYP_SP'][:5] for v in after['public_return']]
        rows.append(dict(name=name,parent=before,candidate=after,all_initialized_state_exact_outside_kernel=True))
    result=dict(source_only=True,installable=False,Mesen=False,ROM_files=0,passed=True,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        inverse_exact=True,fit=info['fit'],font_gate=info['font_gate'],rows=rows,
        missing=['FIFO integration','actual NMI/lifecycle/PPU/raster budget',
                 'fault/interrupt/warm/foreign/repeat and native qualification'])
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print('JAY_COMPACT_CURRENT',H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    main(p.parse_args().output)
