"""Combine the isolated stage cue with one missing Gimmick page per idle update."""
from unittest.mock import patch
import compose_gimmick_refill_only_1215 as cache
import study_stage_queue_1215 as queue


def apply(raw, operation):
    with patch.multiple(cache,
        BASE='15490b71727ffb715026c19e36e5393d965ee03c867e07f2a45507fb0e97b53a',
        CHILD='d1e136fb1094bba4dc70ca238afae0b11e2d51ecaec2e9762d5ebaf41874570e'):
        return operation(raw)


def compose(raw):
    return apply(queue.compose(raw), cache.compose)


def inverse(image):
    return queue.inverse(apply(image, cache.inverse))
