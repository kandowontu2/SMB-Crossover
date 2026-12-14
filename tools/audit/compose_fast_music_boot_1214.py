"""Compose the two qualified codec layers; keep the full eager archive."""
import compose_sunny_bit_reader_1214 as Basic
import compose_sunny_inline_bits_1214 as Inline


def transform(raw,reverse=False):
    return Basic.inverse(Inline.inverse(raw)) if reverse else Inline.compose(Basic.compose(raw))


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)
