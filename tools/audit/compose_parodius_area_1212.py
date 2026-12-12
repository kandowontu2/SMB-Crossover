"""Combine the shared owner path and fixed instrument page on MMC5."""
from functools import lru_cache
import compose_parodius_retire_1212 as Gate
import compose_parodius_fast_1212 as Fast
import study_parodius_player_savings_1212 as Page

Core,H,ROOT,ROM,off=Fast.Core,Fast.H,Fast.ROOT,Fast.ROM,Fast.off
NAMES,ROLES,TRACKS,PARENT=Fast.NAMES,Fast.ROLES,Fast.TRACKS,Fast.PARENT
HOST='e91422c57755d514712190aa92d0fc7daf5dc1ed9ece626e89738815b4e7f7f5'


@lru_cache(None)
def program():
    return dict(Fast.program(),pa=Page.fast_program())


@lru_cache(None)
def instrument():
    r=Page.proposal()
    return [dict(role='Fixed instrument page',bank=42,PC=r['PC'],offset=off(42,r['PC']),
                 before=r['before'],after=r['after'])]


@lru_cache(None)
def compose(raw):
    host=Fast.compose(raw)
    assert H(host)==HOST
    assert Gate.apply(raw)==Fast.Prior.apply(raw,Fast.Prior.ingress())
    assert program()['symbols']['JPaPre']==Gate.HOST_ENTRY
    return Fast.Prior.apply(host,instrument())


def inverse(image):
    host=Fast.Prior.apply(image,instrument(),True)
    assert H(host)==HOST
    raw=Fast.inverse(host)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)
