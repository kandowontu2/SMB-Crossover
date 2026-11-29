"""Combine early wall contact and a safe cap landing with the stock grab controls."""

import compose_prince_climb_cap_1129 as Cap
import compose_prince_export_first_crossing_1129 as Ground
import prince_private_first_1129 as Loader

H = Loader.H


def compose(raw):
    grounded = Ground.compose(raw)
    parts, _ = Cap.components(grounded)
    rows = Loader.extract(grounded)[1]
    image = Loader.repack(grounded, parts, rows)
    assert inverse(image) == raw
    return image


def inverse(image):
    parts, _ = Cap.components(image, reverse=True)
    grounded = Loader.repack(image, parts, Loader.extract(image)[1])
    return Ground.inverse(grounded)


static_extents = Ground.static_extents
