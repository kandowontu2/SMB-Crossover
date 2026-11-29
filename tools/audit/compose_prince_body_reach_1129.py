"""Combine physical pipe movement queries with verified held-Up admission.

Parent996a stays frozen. Pipe-only phase scoping restores ordinary staircase
progression, then the shared query/sweep component owns native pipe faces.
Every reverse step restores and authenticates the previous full ROM before
using it to regenerate the complete transformed candidate.
"""
from functools import lru_cache

import compose_prince_pipe_only_hold_1129 as Scope
import prince_pipe_world_geometry_1129 as Geometry

Near, Loader, H = Scope.Near, Scope.Loader, Scope.H
PARENT = Scope.PARENT
CANDIDATE = '3027f6930a88d275461307332334cf9f9d917340f75482d6ca15d3fd3d0939d6'


@lru_cache(maxsize=2)
def reference83(parent):
    assert H(parent) == PARENT
    return Near.Combined.inverse(Near.Base.inverse(Near.inverse(parent)))


@lru_cache(maxsize=2)
def components(parent):
    assert H(parent) == PARENT
    scoped = Scope.compose(parent)
    base = Loader.extract(scoped)[0]
    parts, query_proof = Geometry.components(reference83(parent), base)
    return parts, dict(parent_SHA256=PARENT, pipe_only_phase_SHA256=Scope.CANDIDATE,
        phase=Scope.components(parent)[1], query=query_proof,
        preserved_near_floor_Up=True, old_private_bytes=len(base[3]),
        new_private_bytes=len(parts[3]), actual_source_reference_SHA256=H(reference83(parent)))


def compose(parent):
    parts, _ = components(parent)
    image = Loader.repack(parent, parts, Loader.extract(parent)[1])
    if CANDIDATE:
        assert H(image) == CANDIDATE
    assert inverse(image) == parent
    return image


def inverse(image):
    parts, rows, _, _ = Loader.extract(image)
    world = Geometry.WORLD - 0xA000
    gate = parts[0][world:world + len(Geometry.WORLD_OLD)]
    assert gate[0] == gate[5] == 0xA9 and gate[12] == 0x4C
    origin = gate[1] + 256 * gate[6]
    old_private_bytes = origin - 0xA000
    assert 0 < old_private_bytes < len(parts[3])
    restored = Geometry.reverse_components(parts, old_private_bytes)
    scoped = Loader.repack(image, restored, rows)
    assert H(scoped) == Scope.CANDIDATE
    parent = Scope.inverse(scoped)
    assert H(parent) == PARENT
    regenerated, _ = Geometry.components(reference83(parent), Loader.extract(scoped)[0])
    assert regenerated == parts
    assert Loader.repack(scoped, regenerated, Loader.extract(scoped)[1]) == image
    return parent


def static_extents(image):
    core, _, state, _ = Loader.extract(image)[0]
    world, shim = Geometry.WORLD - 0xA000, Geometry.SHIM - 0xA000
    at = Geometry.Sweep.HOOK - 0xC0B0
    return (*Scope.static_extents(image), (3, world, core[world:world + len(Geometry.WORLD_OLD)]),
            (3, shim, core[shim:shim + len(Geometry.SHIM_OLD)]),
            (2, Geometry.Sweep.HOOK - 0xC000, state[at:at + 16]))
