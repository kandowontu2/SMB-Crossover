"""Mount the CF cold decoder in its existing invalid FF state prefix.

The original admission wrapper, publication/failure tails and native CHR
checkpoint remain at their existing PCs. The temporary decoder owns only the
already invalid CF RAM2 C000..<C500 state prefix. Its all-stream/two-pass entry
must restore C78 before RTS and leave A mapped to physical RAM2.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import base64
import json

import compose_metal_warm_header_1214 as M
M.source_classes()  # Establish the existing small py65 dependency path.
from compose_quick_empty_work_1214 import assemble

PARENT = '0371b08c6c9f804914af54f1ad8fe98f4949fe74791eafef517e48071a2323a2'
BANK, CORE, CORE_END = 78, 0xCE68, 0xCF86
CORE_SHA256 = '4ff6dba9864d455fc02047c2512e4f90909ff9c977bc61e7fd25aff607c65ffa'
FIRST, FIRST_END, MAP, MAP_END = 0xCE93, 0xCEEC, 0xCF67, 0xCF86
OLD_FIRST = bytes.fromhex('a90085058503a9018506a5068d45018d1551a9a085042067cfa204ad07209103c8d0f8e604cad0f3a50438e90485042067cfa204ad0720d103f0034c12cfc8d0f3e604cad0eee605a505c918f00ba504c9c0d0c2e6064c9dce')
OLD_MAP = bytes.fromhex('a9038d3051a5051869a78d2b512c0220a90c8d0620a0008c0620ad072060ff')
H = lambda data: sha256(data).hexdigest()
off = lambda pc: 16 + BANK * 8192 + (pc & 8191)


def program(prefix_pages=2, entry=0xA000):
    """Produce only resident PRG edits; never write a CF carrier or header."""
    assert 1 <= prefix_pages <= 4 and 0xA000 <= entry < 0xA000 + 256 * prefix_pages
    source = '''
 lda #2
 sta $0145
 sta $5115
 jsr $cf67
 lda #0
 sta $03
 lda #$a0
 sta $04
 ldx #PREFIX_PAGES
Copy:
 lda $2007
 sta ($03),y
 iny
 bne Copy
 inc $04
 dex
 bne Copy
 jsr DECODER_ENTRY
 bcc $cf12
 lda #0
 sta $03
 lda #$a0
 sta $04
 ldx #5
 ldy #0
 lda #$ff
Fill:
 sta ($03),y
 iny
 bne Fill
 inc $04
 dex
 bne Fill
 lda #$a0
 sta $04
 ldx #5
 lda #$ff
Verify:
 cmp ($03),y
 bne $cf12
 iny
 bne Verify
 inc $04
 dex
 bne Verify
 jmp $ceec
'''
    body, labels = assemble(source, FIRST, dict(PREFIX_PAGES=prefix_pages, DECODER_ENTRY=entry))
    assert len(body) <= FIRST_END - FIRST, len(body)
    mapper, map_labels = assemble('''
 lda #3
 sta $5130
 lda #$a7
 sta $512b
 bit $2002
 lda #$0c
 sta $2006
 ldy #0
 sty $2006
 lda $2007
 rts
''', MAP)
    assert len(mapper) <= MAP_END - MAP
    return ((FIRST, body + b'\xff' * (FIRST_END - FIRST - len(body))),
            (MAP, mapper + b'\xff' * (MAP_END - MAP - len(mapper)))), dict(
                prefix_pages=prefix_pages, entry=entry, resident_loop_bytes=len(body),
                resident_mapper_bytes=len(mapper), labels=labels)


def transform(raw, reverse=False, prefix_pages=2, entry=0xA000):
    edits, _ = program(prefix_pages, entry)
    image = bytearray(raw)
    originals = (OLD_FIRST, OLD_MAP)
    # Bind unchanged native checkpoint/publication/restore code too. Headers
    # remain a separate owner and may be recomputed for a changed exact payload.
    reconstructed = bytearray(raw[off(CORE):off(CORE_END)])
    for (pc, candidate), original in zip(edits, originals):
        at = off(pc)
        assert bytes(raw[at:at + len(original)]) == (candidate if reverse else original), hex(pc)
        reconstructed[pc - CORE:pc - CORE + len(original)] = original
        image[at:at + len(original)] = original if reverse else candidate
    assert H(reconstructed) == CORE_SHA256
    assert image[1048592:] == raw[1048592:]
    return bytes(image)


def compose(raw, prefix_pages=2, entry=0xA000):
    edits, _ = program(prefix_pages, entry)
    if raw[off(FIRST):off(FIRST_END)] == edits[0][1]:
        assert transform(transform(raw, True, prefix_pages, entry), False, prefix_pages, entry) == raw
        return bytes(raw)
    return transform(raw, False, prefix_pages, entry)


def inverse(image, expected_parent=None, prefix_pages=2, entry=0xA000):
    raw = transform(image, True, prefix_pages, entry)
    assert compose(raw, prefix_pages, entry) == image
    if expected_parent is not None: assert H(raw) == expected_parent
    return raw


def integrated_fixture(raw, archive_receipt):
    """Build a RAM-only source fixture; root owns all cartridge output."""
    import compose_bowser_ff_carrier_alias_1214 as Alias
    import compose_cf_lossless_art_1214 as Art
    import cf_zx02_stream_1214 as Kernel
    receipt = json.loads(Path(archive_receipt).read_bytes())['CF_ZX02_stream_1214']
    assert receipt['actual_PPU_decoder_qualified'] and receipt['actual_PPU_decoder']['passed']
    assert receipt['source_SHA256'] == H(Path(Kernel.__file__).read_bytes())
    payload, body, shot, cookie, _ = Art.build(raw[2006032:2030608])
    archive = base64.b64decode(receipt['archive_base64'])
    assert len(archive) == 15360 and H(archive) == receipt['archive_SHA256']
    assert H(payload) == receipt['payload_SHA256'] and cookie.hex() == receipt['new_cookie']
    old_cookie = raw[off(CORE_END):off(CORE_END) + 16]
    positions = [i for i in range(16, 1048592 - 15) if raw[i:i + 16] == old_cookie]
    assert len(positions) == 2, positions
    image = bytearray(compose(Alias.compose(raw)))
    image[2006032:2030608] = archive + body + shot
    for at in positions: image[at:at + 16] = cookie
    image = bytes(image)
    assert image[1048592 + 959 * 1024:1048592 + 969 * 1024] == raw[1048592 + 959 * 1024:1048592 + 969 * 1024]
    assert image[1048592 + 925 * 1024:1048592 + 926 * 1024] == raw[1048592 + 925 * 1024:1048592 + 926 * 1024]
    assert image[1048592 + 740 * 1024:1048592 + 756 * 1024] == raw[1048592 + 740 * 1024:1048592 + 756 * 1024]
    allowed = [(off(FIRST), off(FIRST_END)), (off(MAP), off(MAP_END)),
               (Alias.off(Alias.CHANGE), Alias.off(Alias.CHANGE) + 1),
               (2006032, 2030608)] + [(at, at + 16) for at in positions]
    assert all(any(lo <= at < hi for lo, hi in allowed) for at, (a, b) in enumerate(zip(raw, image)) if a != b)
    return image, payload, cookie, dict(archive_SHA256=H(archive), payload_SHA256=H(payload),
        cookie=cookie.hex(), cookie_sites=positions, all_changes_in_explicit_owned_ranges=True,
        protected925_959_968_and_music740_755_exact=True, archive_receipt_SHA256=H(Path(archive_receipt).read_bytes()))


def qualify_integrated(raw, image, payload, cookie):
    W, N, Watch = M.source_classes(); bundle = W.Symbols.bundle()
    _, layout = program(); rows = []
    expected_payloads = (raw[2006032:2030608], payload)
    old_cookie = raw[off(CORE_END):off(CORE_END) + 16]
    for form in range(4):
        endpoints, constructor_states, cold = [], [], []
        for index, code in enumerate((raw, image)):
            m = Watch(dict(bundle, raw=code)); M.fields(m)
            N.put(m, SelectedCharacter=31, FmGroups=form << 3, CurrentPlayer=0,
                  PlayerStatus=0, PlayerSize=1, PlayerFacingDir=1, GamePauseStatus=0)
            for bank in (1, 2, 3): m.ram[bank][:] = b'\x9d' * 8192
            m.header_watch = True; M.clear(m)
            counts = dict(mounted=0, FF_readbacks=0)
            def observe(c):
                if index and c.pc == 0xA000 and m.rawtags[1] == 2:
                    assert bytes(m.ram[2][:512]) == image[2006032:2006544]
                    assert m.ram[2][0x1FE0] == m.ram[3][0x1FE0] == 0
                    counts['mounted'] += 1
                if index and c.pc == layout['labels']['Verify'] and m.rawtags[2] == 206:
                    counts['FF_readbacks'] += 1
            c = M.invoke(m, 0xBF38, 115, observe=observe)
            assert c.p & 1 and not m.violations and not m.blocked, ('Actual cold failed', form, index, c.p, m.violations[:3], m.blocked[:3], m.ppu_reads, m.rawtags)
            expected = expected_payloads[index]
            for bank in (1, 2, 3):
                wanted = bytearray(expected[(bank - 1) * 8192:bank * 8192])
                if bank == 2:
                    wanted[0x1FE0:0x1FF0] = cookie if index else old_cookie
                    wanted[0x1FE2] = form
                assert bytes(m.ram[bank]) == wanted, ('Exact cold payload', form, index, bank)
            writes = m.ram_writes
            invalidations = {bank: next(i for i, q in enumerate(writes) if q == (bank, 0x1FE0, 0)) for bank in (2, 3)}
            first_payload = next(i for i, (bank, at, _) in enumerate(writes) if bank in (1, 2, 3) and at != 0x1FE0)
            assert max(invalidations.values()) < first_payload
            valid = [i for i, q in enumerate(writes) if q == (2, 0x1FE0, 0xA7)]
            assert len(valid) == 1 and valid[0] == len(writes) - 1
            if index: assert counts == dict(mounted=1, FF_readbacks=1280), counts
            endpoints.append(((c.a, c.x, c.y, c.p, c.sp, c.pc),
                bytes(list.__getitem__(m, slice(0, 0x17B))),
                bytes(list.__getitem__(m, slice(0x101 + c.sp, 0x200))),
                tuple(m.rawtags), tuple(m.chr_latches), m.ppuctrl, m.toggle))
            cold.append(dict(cycles=c.processorCycles, buffered_reads=m.ppu_reads,
                invalidations=invalidations, first_payload=first_payload, valid_write=valid[0], **counts))
            # The existing scene helper authenticates the complete cookie and
            # enters the real public15 source constructor through its router.
            M.clear(m); result = M.invoke(m, 0xBFCB, 115)
            assert not result.p & 1 and not m.violations and not m.blocked
            assert m.ram[2][0x2E1] == 1 and m.ram[2][0x2E0] == form
            constructor_states.append((bytes(m.ram[2][:1280]),
                (result.a, result.x, result.y, result.p, result.sp, result.pc),
                bytes(list.__getitem__(m, slice(0, 0x17B))), tuple(m.rawtags), tuple(m.chr_latches)))
        assert endpoints[0] == endpoints[1], ('Cold caller checkpoint', form)
        assert constructor_states[0] == constructor_states[1], ('Native scene constructor', form)
        rows.append(dict(form=form, original=cold[0], candidate=cold[1],
                         exact_original_caller_checkpoint=True, genuine_scene_constructor_exact=True))
        print('CF_RESIDENT_FORM ' + json.dumps(rows[-1]), flush=True)
    faults = []
    for offset in (0, 1279):
        class FaultWatch(Watch):
            enabled = False
            def __getitem__(self, at):
                value = super().__getitem__(at)
                if self.enabled and isinstance(at, int) and at == 0xA000 + offset and self.rawtags[1] == 2:
                    return value ^ 1
                return value
        m = FaultWatch(dict(bundle, raw=image)); M.fields(m)
        N.put(m, SelectedCharacter=31, FmGroups=0, CurrentPlayer=0, PlayerStatus=0)
        for bank in (1, 2, 3): m.ram[bank][:] = b'\x9d' * 8192
        m.header_watch = True; M.clear(m)
        def arm(c):
            if c.pc == layout['labels']['Verify'] and m.rawtags[2] == 206: m.enabled = True
        c = M.invoke(m, 0xBF38, 115, observe=arm)
        assert m.enabled and not c.p & 1 and not m.violations and not m.blocked
        assert not any(q == (2, 0x1FE0, 0xA7) for q in m.ram_writes)
        assert m.ram[2][0x1FE0] == m.ram[3][0x1FE0] == 0
        assert (c.a, c.x, c.y, c.p, c.sp, c.pc) == (83, 71, 109, 0x70, 224, 0x5B00)
        assert tuple(m.rawtags) == (254, 215, 2, 255)
        faults.append(dict(physical_RAM=2, offset=offset, carry_clear=True,
                           header_never_published=True, native_caller_and_map_restored=True))
    return dict(passed=True, forms=rows, full24576_payload_and_full16_header_verified=True,
        actual_FF_readback_faults=faults,
        actual512_prefix_mount_and1280_FF_readback=True, both_invalidated_before_mount=True,
        valid_header_last_private_write=True, actual_public15_scene_constructor_all4_classes=True,
        scope='Actual current resident and mounted6502 decoder with bufferedPPUDATA through the existing source model, all four normal typed CF classes. No native run, live audioNMI or independent global CHR-reader allocation claim.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--prefix-pages', type=int, default=2)
    ap.add_argument('--entry', type=lambda s: int(s, 0), default=0xA000)
    ap.add_argument('--qualify-archive', type=Path)
    args = ap.parse_args()
    raw = M.ROM.read_bytes(); image = compose(raw, args.prefix_pages, args.entry)
    assert inverse(image, prefix_pages=args.prefix_pages, entry=args.entry) == raw
    assert compose(image, args.prefix_pages, args.entry) == image
    _, layout = program(args.prefix_pages, args.entry)
    result = dict(parent_SHA256=H(raw), resident_only_candidate_SHA256=H(image),
                  source_SHA256=H(Path(__file__).read_bytes()), layout=layout,
                  transform_roundtrip=True, all_CHR_unchanged=True,
                  original_admission_wrapper_unchanged=True,
                  original_full16_header_publication_unchanged=True,
                  original_failure_and_publication_restore_unchanged=True,
                  no_5113_or_new_WRAM=True, executable_candidate=False,
                  status='Resident funding only; requires mounted actual two-pass decoder and compressed streams before execution.')
    if args.qualify_archive:
        candidate, payload, cookie, binding = integrated_fixture(raw, args.qualify_archive)
        result.update(integrated_candidate_SHA256=H(candidate), integration_bindings=binding,
                      integration=qualify_integrated(raw, candidate, payload, cookie),
                      status='Integrated in-memory source cold/constructor fixture; root owns native queue and final cartridge composition.')
    p = args.output / 'receipt.json'; aggregate = json.loads(p.read_bytes())
    aggregate['CF_resident_mount_1214'] = result
    p.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__': main()
