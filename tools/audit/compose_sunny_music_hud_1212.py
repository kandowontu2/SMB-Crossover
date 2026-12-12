"""Combine the source-checked Sunny candidate with the standard HUD latch fix."""
from pathlib import Path
from functools import lru_cache
import json
import compose_sunny_music_1212 as Base
import component_hud_chr_upper_reset_1212 as Hud

ROOT,H,ROM,PARENT,Menu=Base.ROOT,Base.H,Base.ROM,Base.PARENT,Base.Menu
OUT=ROOT/'build/sunny-music-hud-1212/receipt.json'


@lru_cache(None)
def program():
    raw=ROM.read_bytes();assert H(raw)==PARENT
    rows=sorted((*Base.program()['records'],*Hud.plan(raw)),key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    return dict(Base.program(),records=tuple(rows))


def apply(raw,reverse=False):
    result=bytearray(raw)
    for r in program()['records']:
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset'];assert result[at:at+len(before)]==before,r['role']
        result[at:at+len(after)]=after
    return bytes(result)


def compose(raw):assert H(raw)==PARENT;return apply(raw)
def inverse(image):
    raw=apply(image,True);assert H(raw)==PARENT and compose(raw)==image;return raw


def main():
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    q=dict(passed=True,private=True,installed=False,allocation_granted=False,parent_SHA256=PARENT,
        candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        base_source_SHA256=H(Path(Base.__file__).read_bytes()),HUD_source_SHA256=H(Path(Hud.__file__).read_bytes()),
        scope='Exact composition/inverse only. Includes current font upper reset; native combined tests and source art lease remain open.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('Sunny plus HUD candidate',H(image))


if __name__=='__main__':main()
