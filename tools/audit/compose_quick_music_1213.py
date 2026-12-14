"""Join the dedicated Quick Man browser row and native area/event player."""
from unittest.mock import patch
from functools import lru_cache
import compose_quick_host_1213 as Host
from compose_quick_host_1213 import PARENT,H,ROOT,off

OUT=ROOT/'build/quick-music-1213'
SOURCE=Host.SOURCE.replace(' lda $5fe5',''' lda $7307
 cmp #8
 bne QGameplay
 lda $73c9
 cmp #43
 bne QOther
QGameplay:
 lda $5fe5''').replace(' lda $6aac\n pha',' lda $41\n pha\n lda #0\n sta $41\n lda $6aac\n pha').replace(' pla\n sta $6aac',' pla\n sta $6aac\n pla\n sta $41')

@lru_cache(None)
def compose(raw):
    import component_quick_menu_1213 as Menu
    assert H(raw)==PARENT
    menu=Menu.apply(raw)
    with patch.multiple(Host,SOURCE=SOURCE,OUT=OUT):
        player=Host.compose(raw,True)
    lo=off(99,0xa000)
    hi=lo+8192
    assert menu[:lo]==raw[:lo] and menu[hi:]==raw[hi:] and menu[lo:hi]!=raw[lo:hi]
    assert player[lo:hi]==raw[lo:hi]
    return player[:lo]+menu[lo:hi]+player[hi:]
