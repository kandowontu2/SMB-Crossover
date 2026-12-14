"""Self-funded CF graphics repair; compose in memory, never install a ROM.

The dependent Bowser FF alias is applied before replacing CF's own carrier.
DK Jr./Mini pages959..968 and all other CHR remain literal. The inverse
executes the embedded decoder to recover the original decoded CF carrier.
Run compression/proofs through the bounded shared-attribute output root.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import base64
import json

import compose_bowser_ff_carrier_alias_1214 as Alias
import compose_cf_lossless_art_1214 as Art
import compose_cf_resident_mount_1214 as Mount
import cf_zx02_stream_1214 as Stream

PARENT = '0371b08c6c9f804914af54f1ad8fe98f4949fe74791eafef517e48071a2323a2'
AT, SIZE = Art.PAYLOAD_AT, Art.PAYLOAD_BYTES
COOKIE_SITES = (573373, 642966)
H = lambda data: sha256(data).hexdigest()


@lru_cache(None)
def layout(payload, output='build/shared-attribute-render-1214'):
    decoded, body, shot, cookie, proof = Art.build(payload)
    receipt = Path(output) / 'receipt.json'
    stored = json.loads(receipt.read_bytes()).get('CF_ZX02_stream_1214', {}) if receipt.exists() else {}
    if (stored.get('actual_PPU_decoder_qualified') and
            stored.get('payload_SHA256') == H(decoded) and
            stored.get('source_SHA256') == H(Path(Stream.__file__).read_bytes())):
        archive = base64.b64decode(stored['archive_base64'], validate=True)
        assert H(archive) == stored['archive_SHA256']
        packed = dict(stored, archive=archive, prefix=archive[:Stream.PREFIX])
    else:
        packed = Stream.layout(decoded, Path(output))
    assert len(packed['archive']) == 15 * 1024
    assert len(body) == 8 * 1024 and len(shot) == 1024
    return decoded, body, shot, cookie, proof, packed


def compose(raw, output='build/shared-attribute-render-1214'):
    raw = bytes(raw)
    payload = raw[AT:AT + SIZE]
    assert H(payload) == Art.PARENT_PAYLOAD
    decoded, body, shot, cookie, art, packed = layout(payload, str(Path(output)))
    old_cookie = bytes.fromhex('a71f0005') + sha256(payload).digest()[:12]
    # This order is required: the alias guard still sees the old all-FF943.
    candidate = bytearray(Mount.transform(Alias.transform(raw)))
    for site in COOKIE_SITES:
        assert candidate[site:site + 16] == old_cookie
        candidate[site:site + 16] = cookie
    candidate[AT:AT + SIZE] = packed['archive'] + body + shot
    candidate = bytes(candidate)
    assert candidate[AT + SIZE:] == raw[AT + SIZE:], 'DK Jr./Mini and later CHR'
    assert candidate[1048592:AT] == raw[1048592:AT], 'Earlier art/music CHR'
    binding = dict(parent_SHA256=H(raw), candidate_SHA256=H(candidate),
                   decoded_SHA256=H(decoded), body_SHA256=H(body), shot_SHA256=H(shot),
                   cookie=cookie.hex(), old_cookie=old_cookie.hex(),
                   carrier_pages=[935, 950], body_pages=[950, 958], shot_page=958,
                   preserved_DK_Mini_pages=[959, 969], protected_FF_page=925,
                   packed_bytes=packed['packed_bytes'],
                   kernel_bytes=packed['kernel_bytes'],
                   used_archive_bytes=packed['used_archive_bytes'],
                   spare_archive_bytes=packed['spare_bytes'],
                   archive_SHA256=packed['archive_SHA256'],
                   art_pixel_proof_passed=art['passed'],
                   source_SHA256=H(Path(__file__).read_bytes()),
                   qualified=False, installed=False)
    return candidate, binding


def decode_payload(archive):
    """Use the actual stored 6502 kernel, with bounded in-memory bookkeeping."""
    archive = bytes(archive)
    assert len(archive) == Stream.PAGES * 1024
    memory = Stream.KernelMemory(dict(prefix=archive[:Stream.PREFIX], archive=archive))
    class Sink:
        def append(self, value):
            pass
    memory.writes = Sink()
    memory.output_writes = Sink()
    cpu = Stream.Z.Base.NesMPU(memory=memory, pc=Stream.ORIGIN)
    cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = 83, 71, 109, 0x31, 224
    cpu.stPushWord(0x5aff)
    for _ in range(16000000):
        if (cpu.pc, cpu.sp) == (0x5b00, 224):
            break
        assert memory[cpu.pc] and cpu.disassemble[memory[cpu.pc]][0] != '???'
        cpu.step()
    else:
        raise AssertionError('Stored CF decoder exceeded inverse bound')
    assert cpu.p & 1 and memory.cbank == 0xce
    # The resident ROM restores and verifies the temporary FF BSS separately.
    memory.ram[2][:1280] = b'\xff' * 1280
    return bytes(memory.ram[1] + memory.ram[2] + memory.ram[3])


def inverse(image, expected_parent=None):
    image = bytes(image)
    decoded = decode_payload(image[AT:AT + 15 * 1024])
    parent_payload = Art.transform_payload(decoded, reverse=True)
    cookie = bytes.fromhex('a71f0006') + sha256(decoded).digest()[:12]
    old_cookie = bytes.fromhex('a71f0005') + sha256(parent_payload).digest()[:12]
    _, body, shot, _, _, _ = layout(parent_payload)
    assert image[AT + 15 * 1024:AT + SIZE] == body + shot
    parent = bytearray(image)
    for site in COOKIE_SITES:
        assert parent[site:site + 16] == cookie
        parent[site:site + 16] = old_cookie
    parent[AT:AT + SIZE] = parent_payload
    parent = Alias.inverse(Mount.inverse(bytes(parent)))
    if expected_parent is not None:
        assert H(parent) == expected_parent
    assert compose(parent)[0] == image, 'Exact codec/art/resident inverse'
    return parent


def transform(raw, reverse=False):
    return inverse(raw) if reverse else compose(raw)[0]
