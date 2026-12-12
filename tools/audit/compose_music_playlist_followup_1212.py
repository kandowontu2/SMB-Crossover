"""Disjoint Sunny lifecycle/hurry and Chip/Dale playlist overlays over06f."""
from functools import lru_cache
from pathlib import Path
import json
import compose_sunny_events_hurry_area_1212 as Sunny
import compose_chip_variant_music_standalone_1212 as Chip

ROOT,H,ROM,PARENT=Sunny.ROOT,Sunny.H,Sunny.ROM,Sunny.PARENT
R=Sunny.Base.R
OUT=ROOT/'build/music-playlist-followup-1212/receipt.json'

@lru_cache(None)
def program():
    raw=ROM.read_bytes();assert H(raw)==PARENT
    p=Sunny.program();rows=sorted((*p['records'],*Chip.plan(raw)),key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return dict(p,records=tuple(rows),chip=Chip.Variant.component())

def apply(image,rows=None,reverse=False):
    out=bytearray(image)
    for r in program()['records']if rows is None else rows:
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert out[at:at+len(before)]==before
        out[at:at+len(after)]=after
    return bytes(out)

def compose(raw):assert H(raw)==PARENT;return apply(raw)
def inverse(image):
    raw=apply(image,reverse=True);assert H(raw)==PARENT;return raw

def main():
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    p=program();q=dict(passed=True,source_only=True,installed=False,parent_SHA256=PARENT,candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),archive_bytes=len(p['archive']['data']),cookie=p['cookie'],
        journal=[dict(offset=r['offset'],bytes=len(r['before']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in p['records']],
        bindings={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Sunny,Chip)},
        scope='Exact disjoint source composition and inverse only; root native proof and delivery separate.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Final music playlist candidate',H(image),flush=True)

if __name__=='__main__':main()
