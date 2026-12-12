"""One reversible core change over the initial MMC5 room trial."""
from functools import lru_cache
import compose_scrooge_area_1212 as Base
import optimize_scrooge_zp_1212 as Loan
import compose_scrooge_core_fast_1212 as Writer

Core,Host,Dw,Area=Base.Core,Base.Host,Base.Dw,Base.Area
H,ROM,ROOT,off,PARENT=Base.H,Base.ROM,Base.ROOT,Base.off,Base.PARENT
NAME,ROLES,TRACKS,SONGS,one=Base.NAME,Base.ROLES,Base.TRACKS,Base.SONGS,Base.one
ORIGINAL='e67c0e1dc8246942b2a2e3004d2713905e941eb53ea360c39bb9a2aae9a83e13'


@lru_cache(None)
def program():
    p=Base.program()
    q=Loan.revise(Writer.program(),compact=True)
    assert q['score']==p['sc']['score']
    for k in ('ScNativeInitTrack','ScNativePlay','ScUnreachable'):
        assert p['sc']['symbols'][k]==q['symbols'][k]
    return dict(p,sc=q)


@lru_cache(None)
def overlay():
    old=Core.program()['images']['SC_CORE']
    new=program()['sc']['images']['SC_CORE']
    return (Host.change(49,Core.START,old,new,'Six-byte save and fixed sweep writes'),)


@lru_cache(None)
def compose(raw):
    image=Base.compose(raw)
    assert H(image)==ORIGINAL
    new=Host.Pit.Prior.apply(image,overlay())
    first=off(49,Core.START)
    assert new[:first]==image[:first] and new[first+len(overlay()[0]['after']):]==image[first+len(overlay()[0]['after']):]
    return new


def inverse(image):
    base=Host.Pit.Prior.apply(image,overlay(),True)
    assert H(base)==ORIGINAL
    original=Base.inverse(base)
    assert compose(original)==image
    return original


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


if __name__=='__main__':
    import run_scrooge_openings_1212 as Open
    raw=parent()
    image=compose(raw)
    assert inverse(image)==raw
    print(H(image),flush=True)
    Open.run(image,'candidate',ROOT/'build/scrooge-fast-opening-1212/receipt.json')
