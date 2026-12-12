"""Mapped-bank safe revision of the frozen Sunny host dispatch source."""
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/audit"))
sys.path.insert(0, str(ROOT / "tools/reference"))
import component_sunny_host_1212 as FrozenHost
import component_sunny_native_1212 as Native

FROZEN_HOST_SHA256 = "2ab59eb12e7e0a462eaacd673707d830dae8a051810b873f90cc8b15216ef297"
HOST_ORIGIN = FrozenHost.HOST_ORIGIN
HOST_LIMIT = FrozenHost.HOST_LIMIT
SOURCE_CUE_MAP = FrozenHost.SOURCE_CUE_MAP
CROSSOVER_ROLE_NAMES = FrozenHost.CROSSOVER_ROLE_NAMES
PUBLIC_ENTRY = 0xD780


def source_text():
    assert sha256(Path(FrozenHost.__file__).read_bytes()).hexdigest() == FROZEN_HOST_SHA256
    source = FrozenHost.source_text()
    old_fields = """ lda HostTag,x
 sta $74f6
 rts
HostBank:"""
    new_fields = """ lda HostTag,x
 sta $74f6
 lda $74f6
 sta $5115
 rts
HostBank:"""
    update = """HostUpdate:
 lda #$73"""
    mapped_update = """HostUpdate:
 lda $74f6
 sta $5115
 lda #$73"""
    stop = """HostStop:
 lda #$73"""
    mapped_stop = """HostStop:
 lda $74f6
 sta $5115
 lda #$73"""
    assert source.count(old_fields) == 1
    assert source.count(update) == 1 and source.count(stop) == 1
    source = source.replace(old_fields, new_fields).replace(update, mapped_update).replace(stop, mapped_stop)
    return source


def component():
    """Assemble mapped host in memory; no build/compiler side effects."""
    source = source_text()
    assembled = Native.Mixer.Joint.Kirby.V1.assemble(
        source, {"SY_HOST": (HOST_ORIGIN, HOST_LIMIT - HOST_ORIGIN)})
    image = assembled["images"]["SY_HOST"]
    return dict(image=image, symbols=assembled["symbols"], source=source,
        source_sha256=sha256(source.encode()).hexdigest(),
        frozen_source_sha256=FROZEN_HOST_SHA256,
        slot=(HOST_ORIGIN, len(image)), source_cue_map=SOURCE_CUE_MAP,
        crossover_role_names=CROSSOVER_ROLE_NAMES,
        banks=tuple(Native.Source.CUE_BANKS[cue] for cue in SOURCE_CUE_MAP),
        song_indices=tuple(Native.Source.CUE_INDICES[cue] for cue in SOURCE_CUE_MAP),
        score_tags=tuple(5 if Native.Source.CUE_BANKS[cue] == 12 else 6 for cue in SOURCE_CUE_MAP))
