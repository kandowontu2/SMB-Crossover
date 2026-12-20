"""Private joined FIFO/font/frontend/NMI recipe on exact current A146.

Unqualified experiment, never a Downloads installer. Native tests and all
failure/interrupt/lifecycle/rendering gates must pass before any delivery.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import argparse,json
import study_jay_compact_current_1215 as parent
import study_jay_screen_identity_1215 as screen
import study_jay_typed_nmi_bridge_v2_1215 as bridge
from qualify_cf_history_cursor_1215 import adapt

H=lambda b:sha256(b).hexdigest()
current=parent.current
pending=parent.pending


@lru_cache(None)
def reference():
    import study_jay_kernel_early_1215 as builder
    make=adapt(parent,parent.reference.__wrapped__,[
        ("with patch.object(pending,'program',portrait.program):",
         "with patch.object(pending,'program',screen.program):"),
        ('compact.prototype(base)','builder.prototype(base)'),
        ("assert info['fit']['header_used']==1160",
         "assert info['fit']['header_used']<=1280")])
    make.__wrapped__.__globals__.update(builder=builder,screen=screen)
    base,image,info=make()
    assert info['frontend_labels']['ScreenIdentity']==screen.program()[3]['ScreenIdentity']
    return base,image,info


def ranges():
    at=bridge.C.off(116,bridge.C.PRE)
    return parent.ranges()+[(at,at+328)]


def compose_header(raw):
    assert H(raw)==current.PARENT
    base,image,info=reference()
    assert current.packet.Codec.decode(current.packet.P.carrier(raw)[1024:9787],10855)==info['decoded']
    for at in current.HOOKS:assert raw[at]==base[at]
    assert raw[888642:888848]==base[888642:888848]
    assert raw[parent.FONT:parent.FONT+257]==base[parent.FONT:parent.FONT+257]
    result=bytearray(raw)
    for lo,hi in parent.ranges():result[lo:hi]=image[lo:hi]
    return bytes(result)


def compose(raw):
    image=compose_header(raw)
    _,_,info=reference()
    result=bridge.compose(image,info['frontend_labels']['ScreenIdentity'],info['labels']['Pump'])
    assert all(any(lo<=i<hi for lo,hi in ranges())
               for i,(a,b) in enumerate(zip(raw,result)) if a!=b)
    return result


def inverse(image,parent_raw):
    expected=compose(parent_raw)
    result=bytearray(image)
    for lo,hi in ranges():
        assert image[lo:hi]==expected[lo:hi]
        result[lo:hi]=parent_raw[lo:hi]
    return bytes(result)


def main(output):
    raw=pending.Inputs.S.T.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image,raw)==raw
    _,_,info=reference()
    modules=(parent,screen,bridge,pending)
    result=dict(source_only=True,installable=False,native_qualified=False,Mesen=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes()) for m in modules},
        exact_owned_spans=True,inverse_exact=True,fit=info['fit'],
        Pump=info['labels']['Pump'],ScreenIdentity=info['frontend_labels']['ScreenIdentity'],
        scope='Recipe/rebase only. No CPU or emulator execution of the joined image. No ROM file produced.')
    output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print('JAY_FIFO_CURRENT_RECIPE',H(image),info['fit'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path)
    main(p.parse_args().output)
