"""Private immediate token counter in Prince's existing temporary decoder.

The original final254B decoder and compressed streams stay literal. No install.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
import argparse,json,traceback
import study_prince_match_stack_1221 as Parent
import music_source_pin_1221 as Pin
import qualify_prince_y_cursor_1221 as Q

H=lambda b:sha256(b).hexdigest()
_known={}


@lru_cache(None)
def program():
    old=Parent.program();main=old['main_source'];extra=old['extra_source']
    for before,after in(
        ('stx BitsLeft\n','stx TokenCount+1\n'),
        ('lda BitsLeft\n','TokenCount:\nlda #0\n'),
        ('sta BitsLeft\n','sta TokenCount+1\n'),
        ('dec BitsLeft\n','dec TokenCount+1\n')):
        assert main.count(before)==1,before
        main=main.replace(before,after)
    fields=dict(old['labels'])
    for _ in range(4):
        ext,a=Parent.G.assemble(extra,0xc26a,fields)
        code,b=Parent.G.assemble(main,0xc000,dict(fields,**a))
        fields.update(a);fields.update(b)
    assert len(code)==168 and len(ext)==80
    return dict(main=code.ljust(169,b'\xea'),extra=ext,labels=fields,
        main_source=main,extra_source=extra)


def inspect(raw):
    digest=H(raw)
    if digest not in _known:
        base=Pin.normalize(raw)
        prior=Parent.compose(Parent.Parent.compose(base))
        info=Parent.inspect(prior)
        assert Parent.P.Packet.carrier(raw)==Parent.P.Packet.carrier(prior)
        assert raw[Parent.P.COOKIE:Parent.P.COOKIE+16]==info['cookie']
        _known[digest]=dict(info)
    return dict(_known[digest])


def edits():
    a,b=Parent.program(),program()
    return ((Parent.P.DECODER,a['main'],b['main']),
            (Parent.P.Packet.WORKER+0x16a,a['extra'],b['extra']))


def compose(raw):
    info=inspect(raw);data=bytearray(Parent.P.Packet.carrier(raw))
    for at,old,new in edits():
        assert data[at:at+len(old)]==old
        data[at:at+len(old)]=new
    cookie=Parent.P.Packet.Packet.cookie(info['chunks'],data[:info['used']])
    image=Parent.Codec.mount(raw,bytes(data),cookie)
    _known[H(image)]=dict(info,carrier=bytes(data),header_bytes=bytes(data[:len(info['header_bytes'])]),
        decoder=bytes(data[Parent.P.DECODER:Parent.P.DECODER+254]),cookie=cookie)
    assert inverse(image,raw)==raw
    return image


def inverse(image,raw):
    data=bytearray(Parent.P.Packet.carrier(image))
    for at,old,new in edits():
        assert data[at:at+len(new)]==new
        data[at:at+len(old)]=old
    restored=Parent.Codec.mount(image,bytes(data),raw[Parent.P.COOKIE:Parent.P.COOKIE+16])
    assert restored==raw
    return restored


def cold(image):
    with patch.object(Q.Base,'CPU',Q.TimedCPU),\
        patch.object(Q.Base,'Transport',Parent.Parent.Parent.I.Transport),\
        patch.object(Q.Base.Change,'inspect',inspect),\
        patch.object(Q.Cold.C,'compatibility',Parent.Parent.Codec.Build.compatibility):
        return Q.Base.cold(image)


def run(out):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    q=dict(passed=False,source_only=True,installable=False,ROM_files=0,Mesen=False,
        parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()))
    out.mkdir(parents=True,exist_ok=True);path=out/'receipt.json'
    try:
        image=compose(raw);a,b=inspect(raw),inspect(image)
        assert a['packed']==b['packed']and a['chunks']==b['chunks']and a['rows']==b['rows']
        restore=len(a['header_bytes'])+sum(len(a['packed'][i])for i in(0,3,1))
        assert a['carrier'][restore:restore+254]==b['carrier'][restore:restore+254]
        q.update(candidate_SHA256=H(image),layout=dict(main_used=168,main_owner=169,helper_used=80,
            helper_owner=80,labels=program()['labels'],final_original254_literal=True,
            compressed_streams_literal=True,no_new_allocation=True))
        path.write_text(json.dumps(q,indent=2)+'\n')
        before,x=cold(raw);after,y=cold(image)
        Q.Base.compare(before,after,a,b)
        q.update(passed=True,whole=dict(parent=x,child=y,cycles_saved=x['total_source_CPU_cycles']-y['total_source_CPU_cycles'],
            full_public_final_state_and_ordered_IO_equal=True),
            remaining='Temporary instruction-operand lifetime, fault/retry and reached interrupt proof; root native timing. No installation qualification.')
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
        path.write_text(json.dumps(q,indent=2)+'\n')
    print('PRINCE_IMMEDIATE_CONTROL',q['whole']['cycles_saved'],q['candidate_SHA256'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
