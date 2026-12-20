"""Private portrait replay after the original cooperative scene finishes."""
from unittest.mock import patch
import study_jay_font_candidate_1215 as font
from qualify_cf_history_cursor_1215 import adapt

current = font.current
pending = current.pending
ORIGINAL_PROGRAM = pending.program


def source(text):
    for before, after in (
        ('SceneGate:\n php\n pha\n', 'SceneGate:\n php\n'),
        (' pla\n plp\n jsr OriginalScene\n', ' plp\n jsr OriginalScene\n'),
        ('ForeignScene:\n pla\n plp\n', 'ForeignScene:\n plp\n'),
        ('Completed:\n pla\n plp\n', 'Completed:\n dec $073f\n pla\n plp\n'),
    ):
        assert text.count(before) == 1, before
        text = text.replace(before, after)
    return text


def program():
    make = adapt(pending, ORIGINAL_PROGRAM, [
        ('    front,fl=Mount.assemble(source,ORIGIN)',
         '    source=fix_source(source)\n    front,fl=Mount.assemble(source,ORIGIN)')])
    make.__globals__['fix_source'] = source
    return make()


def compose(raw):
    current.reference.cache_clear()
    try:
        with patch.object(pending, 'program', program):
            return font.compose(raw)
    finally:
        current.reference.cache_clear()
