"""Prince cursor plus the qualified generic cold-music reader; private bundle."""
from functools import lru_cache
import study_prince_y_cursor_1221 as Prince
import study_music_fetch_fallthrough_1221 as Music
import music_source_pin_1221 as Pin


@lru_cache(None)
def music_program():
    raw,_=Pin.read();program=Music.program(raw)
    assert program['fits']and program['before']['images']['HOOK']==program['after']['images']['HOOK']
    return program


def compose(raw):
    p=music_program()
    image=Music.local(Prince.compose(raw),p)
    assert Prince.compose(Music.local(raw,p))==image,'Exact disjoint publisher/packet/reader composition'
    assert inverse(image,raw)==raw
    return image


def inverse(image,raw):
    return Prince.inverse(Music.local(image,music_program(),True),raw)
