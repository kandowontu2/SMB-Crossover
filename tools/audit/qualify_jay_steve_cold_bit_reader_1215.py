"""Coherent current Jay/Steve full cold and initialized-state comparison."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import compose_jay_steve_cold_bit_reader_1215 as Change
import study_jay_steve_cold_bit_reader_1215 as Study

T,N,W=Study.T,Study.N,Study.W


def compare(a,b,raw,image):
    old,new=Change.inspect(raw),Change.inspect(image)
    original=tuple(bytes(b.ram[bank][0x1fe0:0x1ff0])for bank in(1,2,3))
    original_inner=bytes(b.ram[1][0x1b9d:0x1bad])
    assert all(v==new['cookie']for v in original)and original_inner==new['cookie']
    for bank in(1,2,3):b.ram[bank][0x1fe0:0x1ff0]=old['cookie']
    b.ram[1][0x1b9d:0x1bad]=old['cookie']
    # Feed the same normalized cookie image into the precise retired-kernel
    # comparison; all other bytes, including all runtime/actor banks, are exact.
    normalized=bytearray(image)
    for at in Change.COOKIE_SITES:normalized[at:at+16]=old['cookie']
    try:result=Study.compare(a,b,raw,bytes(normalized))
    finally:
        for bank,value in zip((1,2,3),original,strict=True):b.ram[bank][0x1fe0:0x1ff0]=value
        b.ram[1][0x1b9d:0x1bad]=original_inner
    assert a.ppu_reads==b.ppu_reads and a.ppu_log==b.ppu_log,'Ordered PPU writes/read counts'
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=T.ROM.read_bytes();image=Change.compose(raw)
    assert Change.inverse(image)==raw and Change.compose(image)==image
    old,new=Change.inspect(raw),Change.inspect(image)
    assert Study.candidate(raw)[Change.CHR+371*1024:Change.CHR+371*1024+0x39d]==image[Change.CHR+371*1024:Change.CHR+371*1024+0x39d]
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    q=dict(passed=False,source_qualified=False,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),composer_source_SHA256=Change.H(Path(Change.__file__).read_bytes()),
        study_source_SHA256=Change.H(Path(Study.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,
        old_cookie=old['cookie'].hex(),new_cookie=new['cookie'].hex(),packet_used=old['used'],decoded_bytes=len(old['decoded']),rows=[])
    outer['Jay_Steve_cold_bit_reader_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    for name in('JAY MCCRAY','STEVE HERMANN'):
        parent,prow=Study.cold(raw,name);candidate,crow=Study.cold(image,name)
        result=compare(parent,candidate,raw,image)
        q['rows'].append(dict(name=name,parent=prow,candidate=crow,cycles_saved=prow['total_CPU']-crow['total_CPU'],**result))
        assert q['rows'][-1]['cycles_saved']==1752454
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('JAY_STEVE_COHERENT_COLD',name,q['rows'][-1]['cycles_saved'],flush=True)
    q['passed']=True;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
