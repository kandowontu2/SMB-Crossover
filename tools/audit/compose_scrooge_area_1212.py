"""Compose the complete Scrooge playlist against the Pit nightly, in memory."""
from functools import lru_cache
from pathlib import Path
import compose_scrooge_host_1212 as Host
import compose_scrooge_core_1212 as Core
import compose_scrooge_dw_1212 as Dw

H,ROOT,ROM,off,PARENT=Host.H,Host.ROOT,Host.ROM,Host.off,Host.PARENT
NAME,ROLES,TRACKS,SONGS=Host.NAME,Host.ROLES,Host.TRACKS,Host.SONGS
Area,Base=Host.Pit.Area,Host.Pit
one=Host.one


@lru_cache(None)
def program():
    p=Host.program()
    for k in ('ScNativeInitTrack','ScNativePlay'):
        assert p['symbols'][k]==Core.program()['symbols'][k],(k,hex(Core.program()['symbols'][k]))
    return dict(p,sc=Core.program(),dw_reader=Dw.program())


@lru_cache(None)
def changes():
    program()
    rows=tuple(sorted((*Host.gate(),*Host.retirement(),*Host.host_rows(),*Core.rows(),*Dw.program()['records']),
                      key=lambda r:r['offset']))
    for a,b in zip(rows,rows[1:]):
        assert a['offset']+len(a['after'])<=b['offset'],(a['role'],b['role'],a['bank'],a['PC'],b['PC'])
    return rows


@lru_cache(None)
def compose(raw):
    assert H(raw)==PARENT==Core.PARENT==Dw.PARENT
    assert Host.source_order()['order']==list(SONGS)
    assert len(Host.plan(raw))+len(Core.plan(raw))+len(Dw.plan(raw))==len(changes())
    image=Host.Pit.Prior.apply(raw,changes())
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:] and len(image)==2097168
    for bank in (43,109,110,119,120,125,127):
        a=off(bank,0xfffa)
        assert image[a:a+6]==raw[a:a+6]
    for bank in (49,126):
        a=off(bank,0x8000)
        assert image[a:a+68]==raw[a:a+68]
    return image


def inverse(image):
    raw=Host.Pit.Prior.apply(image,changes(),True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


if __name__=='__main__':
    import run_scrooge_openings_1212 as Open
    raw=parent()
    image=compose(raw)
    assert inverse(image)==raw
    print('Combined image',H(image),flush=True)
    Open.run(image,'candidate',ROOT/'build/scrooge-opening-1212/receipt.json')
