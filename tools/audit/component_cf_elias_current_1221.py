"""Pair-argument inverse adapter for the qualified local CF prefix child."""
import compose_cf_elias_accumulator_1221 as E

def compose(raw):return E.compose(raw)

def inverse(image,raw):
    restored=E.inverse(image)
    assert restored==raw
    return restored
