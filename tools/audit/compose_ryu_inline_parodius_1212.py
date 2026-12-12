"""NG inline component over the delivered complete Parodius lifecycle layer."""
from functools import lru_cache
from pathlib import Path
import json
import optimize_ryu_current_cycles_1212 as Fast
import compose_parodius_events_1212 as Events

ROOT,H,off,ROM=Fast.ROOT,Fast.H,Fast.off,Fast.Base.ROM
Host=Fast.Base.Host
DELIVERED='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
PARENT=DELIVERED
OUT=ROOT/'build/ryu-inline-parodius-1212/receipt.json'


@lru_cache(None)
def program():return Fast.program()


def event_view():
    p=program()
    # Events only touches executable public ingress/init sections. The packed
    # NG literal tables retain their own sections and all remain byte-literal.
    images={k:v for k,v in p['a']['images'].items()if k in Events.Current.Base.Host.SLOTS}
    return dict(p,a=dict(p['a'],images=images))


def compose(raw):
    assert H(raw)==DELIVERED
    # Resolve the unpatched source factory before Fast's scoped callback swap.
    program()
    parent=Fast.Base.Transport.inverse(Events.inverse(raw))
    image=Fast.compose(parent)
    assert H(image)=='9cf9867746469e1b4df9187661e4221cb564601eebe9e20b7344e5df38e11020'
    return Events.apply(image,Events.records(image,event_view()))


def inverse(image):
    rows=Events.records_from_source(event_view())
    prior=Events.apply(image,rows,True)
    assert H(prior)=='9cf9867746469e1b4df9187661e4221cb564601eebe9e20b7344e5df38e11020'
    raw=Events.compose(Fast.Base.Transport.compose(Fast.inverse(prior)))
    assert H(raw)==DELIVERED and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes();return raw if H(raw)==DELIVERED else inverse(raw)


def main():
    proof=json.loads(Fast.OUT.read_bytes());assert proof['passed']
    for path,sha in proof['bindings'].items():assert H((ROOT/path).read_bytes())==sha
    raw=parent();image=compose(raw);assert inverse(image)==raw
    q=dict(passed=True,candidate_SHA256=H(image),parent_SHA256=H(raw),source_only=True,ROM_files=0,
        composer_SHA256=H(Path(__file__).read_bytes()),
        source_component_proof_SHA256=H(Fast.OUT.read_bytes()),source_component_SHA256=H(Path(Fast.__file__).read_bytes()),
        retained_Parodius_records=[dict(bank=r['bank'],PC=r['PC'],bytes=len(r['after']))for r in Events.records_from_source(event_view())],
        inverse=True,header_CHR_literal=image[:16]==raw[:16]and image[1048592:]==raw[1048592:])
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n');print(q)


if __name__=='__main__':main()
