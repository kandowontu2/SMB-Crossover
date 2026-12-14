"""Optional, source-qualified Jay shadow-register adapter; no ROM writer.

Preserve the existing E110 DMC mapping. Only the eight actual APU store
instructions change, through preserving writers. Root owns integration.
"""
from pathlib import Path
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[2]
ROM = Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
H = lambda b:sha256(b).hexdigest()
SITES = ((0x801f,0x8d,0x4000),(0x8022,0x8d,0x4004),
         (0x8025,0x8d,0x400c),(0x802a,0x8d,0x4008),
         (0x8353,0x99,0x4000),(0x8358,0x99,0x4001),
         (0x8369,0x99,0x4003),(0x836e,0x99,0x4002))
HELPERS = {0x4000:0xec14,0x4001:0xec33,0x4003:0xec68,0x4002:0xec49}
PRIVATE = 0xbc40


def adapt(banks, *, cartridge=None):
    """Return (two banks, receipt). Accepts a separately patched host too."""
    assert len(banks) == 2 and all(len(b) == 8192 for b in banks)
    cartridge = cartridge if cartridge is not None else ROM.read_bytes()
    assert len(cartridge) == 2097168
    out = bytearray(b''.join(banks))
    code = bytearray()
    helpers = dict(HELPERS)
    for reg in (0,4,12,8):
        address = PRIVATE+len(code)
        helpers[0x8000+reg] = address
        # STA changes no flags; preserve the incoming flags around INC.
        code.extend(bytes((0x8d,0x82+reg,0x72,8,0xee,0xaa+reg,0x72,0x28,0x60)))
    assert len(code) == 36 and not any(out[PRIVATE-0x8000:PRIVATE-0x8000+len(code)])
    callback_guards = []
    for apu,pc in HELPERS.items():
        reg = apu-0x4000
        expected = bytes((0x99,0x82+reg,0x72,8,0x48,0xa9,1,
                          0x99,0xaa+reg,0x72,0x68,0x28,0x60))
        at = 16+110*8192+pc-0xe000
        assert cartridge[at:at+len(expected)] == expected, hex(pc)
        callback_guards.append(dict(bank=110,pc=pc,bytes=expected.hex()))
    patched = []
    for pc,op,apu in SITES:
        offset = pc-0x8000
        before = bytes((op,apu&255,apu>>8))
        assert out[offset:offset+3] == before, hex(pc)
        helper = helpers[apu if op == 0x99 else apu+0x4000]
        out[offset:offset+3] = bytes((0x20,helper&255,helper>>8))
        patched.append(dict(pc=pc,from_bytes=before.hex(),helper=helper))
    out[PRIVATE-0x8000:PRIVATE-0x8000+len(code)] = code
    result = [bytes(out[:8192]),bytes(out[8192:])]
    from silius_events_1214 import S
    return result,dict(passed=True,parent_banks=list(map(H,banks)),banks=list(map(H,result)),
        compressed_before=[len(S.encode(b)) for b in banks],
        compressed_after=[len(S.encode(b)) for b in result],
        source_recipe_SHA256=H(Path(__file__).read_bytes()),
        patched_APU_stores=patched,private_start=PRIVATE,private_bytes=len(code),
        E110_callback_guards=callback_guards,
        scope='Pulse/triangle/noise stores become native image and dirty intents. Initializer included. DMC4010..4013 and4015 remain direct, so host mask synchronization remains required. No emulator/native mix qualification.')


if __name__ == '__main__':
    import json
    import silius_note_audit_1214 as Audit
    prior = Audit.run()
    result = Audit.run(adapter=True)
    out = ROOT/'build/silius-note-audit-1214/proof.json'
    receipt = ROOT/'docs/qa/silius-note-audit-1214.json'
    prior['shadow_adapter'] = result
    out.write_text(json.dumps(prior,indent=2)+'\n')
    receipt.write_bytes(out.read_bytes())
