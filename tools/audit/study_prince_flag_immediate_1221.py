"""Private paired flag shifts; same169+80B temporary Prince ownership."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
import argparse,json,traceback
import study_prince_control_immediate_1221 as Parent

H=lambda b:sha256(b).hexdigest()
_known={}
OLD_INSPECT=Parent.inspect


@lru_cache(None)
def program():
    old=Parent.program();main=old['main_source'];extra=old['extra_source']
    for before,after in(
        ('sta Flags\n','sta FlagBits+1\n'),
        ('lsr Flags\nbcs Odd\nlsr Flags\nbcs Match\n',
         'FlagBits:\nlda #0\nlsr a\nbcs Odd\nlsr a\nsta FlagBits+1\nbcs Match\n'),
        ('Odd:\nlsr Flags\nbcs Extended\n','Odd:\nlsr a\nsta FlagBits+1\nbcs Extended\n'),
        ('Done:\nsty $03\nldy #0\nldx #0\nclv\nrts\n',
         'Done:\nsty $03\ntay\ntax\nclv\nrts\n')):
        assert main.count(before)==1,before
        main=main.replace(before,after)
    fields=dict(old['labels'])
    for _ in range(4):
        ext,a=Parent.Parent.G.assemble(extra,0xc26a,fields)
        code,b=Parent.Parent.G.assemble(main,0xc000,dict(fields,**a))
        fields.update(a);fields.update(b)
    assert len(code)==168 and len(ext)==80
    return dict(main=code.ljust(169,b'\xea'),extra=ext,labels=fields,main_source=main,extra_source=extra)


def inspect(raw):
    return dict(_known[H(raw)])if H(raw)in _known else OLD_INSPECT(raw)


def local(raw,reverse=False):
    old,new=Parent.program(),program();data=bytearray(Parent.Parent.P.Packet.carrier(raw))
    rows=((Parent.Parent.P.DECODER,old['main'],new['main']),
        (Parent.Parent.P.Packet.WORKER+0x16a,old['extra'],new['extra']))
    for at,a,b in rows:
        if reverse:a,b=b,a
        assert data[at:at+len(a)]==a,hex(at)
        data[at:at+len(a)]=b
    return bytes(data)


def compose(raw):
    prior=Parent.compose(raw);info=OLD_INSPECT(prior);data=local(prior)
    cookie=Parent.Parent.P.Packet.Packet.cookie(info['chunks'],data[:info['used']])
    image=Parent.Parent.Codec.mount(prior,data,cookie)
    _known[H(image)]=dict(info,carrier=data,header_bytes=data[:len(info['header_bytes'])],
        decoder=data[Parent.Parent.P.DECODER:Parent.Parent.P.DECODER+254],cookie=cookie)
    assert inverse(image,raw)==raw
    return image


def inverse(image,raw):
    prior=Parent.compose(raw)
    restored=Parent.Parent.Codec.mount(image,local(image,True),prior[Parent.Parent.P.COOKIE:Parent.Parent.P.COOKIE+16])
    assert restored==prior
    return Parent.inverse(restored,raw)


def cold(image):
    with patch.object(Parent,'inspect',inspect):return Parent.cold(image)


def run(out):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();image=compose(raw)
    q=dict(passed=False,source_only=True,installable=False,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),parent_source_SHA256=H(Path(Parent.__file__).read_bytes()))
    out.mkdir(parents=True,exist_ok=True);path=out/'receipt.json'
    try:
        a,b=inspect(raw),inspect(image)
        assert a['packed']==b['packed']and a['chunks']==b['chunks']and a['rows']==b['rows']
        before,x=cold(raw);after,y=cold(image)
        Parent.Q.Base.compare(before,after,a,b)
        q.update(passed=True,whole=dict(parent=x,child=y,cycles_saved=x['total_source_CPU_cycles']-y['total_source_CPU_cycles']),
            layout=dict(main_used=168,main_owner=169,helper_used=80,labels=program()['labels'],no_new_allocation=True),
            remaining='A0 at Done, dispatch-A deadness, all operand writers/readers and ISR/fault/native checks. No installation qualification.')
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        assert (Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()==raw
        path.write_text(json.dumps(q,indent=2)+'\n')
    print('PRINCE_IMMEDIATE_FLAGS',q['whole']['cycles_saved'],H(image),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
