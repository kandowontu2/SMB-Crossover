"""Private exact composition of qualified Prince and music decoder changes."""
from functools import lru_cache
import study_prince_y_cursor_1221 as Prince
import study_prince_match_stack_1221 as Match
import study_music_fetch_fallthrough_1221 as Reader
import compose_music_token_copy_1221 as Music
import music_source_pin_1221 as Pin


@lru_cache(None)
def programs():
    raw,_=Pin.read()
    return Reader.program(raw),Music.program(raw)


def apply_music(raw,reverse=False):
    reader,music=programs()
    if reverse:return Reader.local(Music.local(raw,music,True),reader,True)
    return Music.local(Reader.local(raw,reader),music)


def compose(raw):
    image=apply_music(Match.compose(Prince.compose(raw)))
    assert Match.compose(Prince.compose(apply_music(raw)))==image,'Exact disjoint composition'
    assert inverse(image,raw)==raw
    return image


def inverse(image,raw):
    y_parent=Prince.compose(raw)
    return Prince.inverse(Match.inverse(apply_music(image,True),y_parent),raw)
