"""Table-driven source-only child of coop_full_selector.

API: source(rows,catalog), code(rows,catalog,base=ENTRY), check().
No installer, ROM writer, mapper edit or new RAM allocation. The existing
31-byte BACKUP and parked selector byte remain at their original addresses.
Only selector field dispatch changes; bases/owners/variants remain literal.
Run checks through the bounded runner, output build/coop-selector-compact.
"""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from unittest.mock import patch

import coop_full_selector as S

ENTRY, BACKUP, EXTENDED = S.ENTRY, S.BACKUP, S.EXTENDED
H = lambda b: sha256(b).hexdigest()


def selector(rows,catalog):
    """Keep the original row ordering and all three public tables verbatim.

    ZP03/04 and entry Y are saved on the genuine stack while reading the
    field. They are restored before the original index/invalid tail. Thus
    even out-of-domain variant results retain original Y on rejection.
    """
    original = S.selector(rows,catalog)
    assert original.count('invalid:\n') == 1
    tail = original[original.index('invalid:\n'):]
    assert list(S.FIELDS) == list(range(32)) and S.FIELDS[22] is None
    fields = [S.FIELDS[i] or (0,0,0) for i in range(32)]
    low = bytes(addr & 255 for addr,_,_ in fields)
    high = bytes(addr >> 8 for addr,_,_ in fields)
    masks = bytes(mask for _,mask,_ in fields)
    shifts = bytes(shift for _,_,shift in fields)
    return """
resolve:
ldx $7309
cpx #$20
bcc @field
jmp @invalid
field:
cpx #$16
bne @read
lda #$00
jmp @index
read:
tya
pha
lda $03
pha
lda $04
pha
lda @fieldLow,x
sta $03
lda @fieldHigh,x
sta $04
ldy #$00
lda ($03),y
and @fieldMask,x
ldy @fieldShift,x
beq @ready
shift:
lsr a
dey
bne @shift
ready:
tax
pla
sta $04
pla
sta $03
pla
tay
txa
ldx $7309
cpx #$00
bne @extra
cmp #$04
bne @index
bit $7ffc
bpl @index
lda #$0a
jmp @index
extra:
cpx #$09
beq @bass
cpx #$0a
bne @index
pha
lda $5fe5
and #$40
jmp @extraResult
bass:
pha
lda $5fe5
and #$20
extraResult:
beq @compactOrdinary
pla
lda #$02
bne @index
compactOrdinary:
pla
jmp @index
"""+tail+f"""
fieldLow:
.hex {low.hex()}
fieldHigh:
.hex {high.hex()}
fieldMask:
.hex {masks.hex()}
fieldShift:
.hex {shifts.hex()}
"""


def source(rows,catalog):
    parent = S.source(rows,catalog)
    old, new = S.selector(rows,catalog), selector(rows,catalog)
    assert parent.count(old) == 1 and parent.endswith(old)
    return parent[:-len(old)]+new


def code(rows,catalog,base=ENTRY):
    result = bytes(S.assemble(source(rows,catalog),base))
    assert base+len(result) <= BACKUP
    return result


def decoder_checks(rows,catalog):
    """Compare actual assembled public resolver A/X/Y/P, scratch and stack.

    All256 raw field values, stale shared flags and Madeline level bits are
    exercised, plus all224 foreign slot bytes. No fixture files are emitted.
    """
    from py65.devices.mpu6502 import MPU
    base = 0xa000
    old, new = bytes(S.assemble(S.selector(rows,catalog),base)), bytes(S.assemble(selector(rows,catalog),base))
    memories, cpus = [], []
    for blob in (old,new):
        m = bytearray((i*23+17) & 255 for i in range(65536))
        m[base:base+len(blob)] = blob
        memories.append(m)
        cpus.append(MPU(memory=m))
    cases, maximum_extra, minimum_sp = 0, 0, 255
    # Use every256-bit pattern for a field's byte. Exceptional slots also
    # see all4 combinations of their two shared high alternate flags.
    inputs = []
    for slot,field in S.FIELDS.items():
        for value in range(256):
            for flags in ((0,32,64,96) if slot in (9,10) else (0,)):
                for level in ((0,0x80,0xff) if slot == 0 else (0,)):
                    inputs.append((slot,value,flags,level))
    inputs.extend((slot,0,0,0) for slot in range(32,256))
    for case,(slot,value,shared,level) in enumerate(inputs):
        results = []
        for m,cpu in zip(memories,cpus):
            m[0x7309],m[0x7ffc],m[0x5fe5] = slot,level,shared
            field = S.FIELDS.get(slot)
            if field:
                m[field[0]] = value
                if slot in (9,10):
                    m[0x5fe5] = (m[0x5fe5] & ~0x60) | shared
            m[3],m[4] = 0x87,0x96
            cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp = 0x31,0x53,(case*13+0x69)&255,0x30 | (case & 0xcf),0xef
            cpu.pc = base
            cpu.processorCycles = 0
            cpu.stPushWord(0x7fff)
            saved_live = bytes(m[0x1ee:0x200])
            minimum = cpu.sp
            for steps in range(250):
                if cpu.pc == 0x8000:
                    break
                cpu.step()
                minimum = min(minimum,cpu.sp)
            else:
                raise AssertionError(('decoder timeout',slot,value,hex(cpu.pc)))
            assert cpu.sp == 0xef and bytes(m[0x1ee:0x200]) == saved_live
            assert (m[3],m[4]) == (0x87,0x96)
            results.append((cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.processorCycles))
            minimum_sp = min(minimum_sp,minimum)
        assert results[0][:5] == results[1][:5], (slot,value,shared,level,results)
        maximum_extra = max(maximum_extra,results[1][5]-results[0][5])
        cases += 1
    return dict(passed=True,cases=cases,original_decoder_bytes=len(old),compact_decoder_bytes=len(new),
                saved_bytes=len(old)-len(new),maximum_added_CPU_cycles=maximum_extra,
                minimum_SP=minimum_sp,entry_SP=0xef,
                exact='Actual A/X/Y/P/SP, ZP03/04 and live caller stack; original three selector tables retained byte for byte.')


def check():
    import coop_alias_checks as audit
    import coop_kirby_flight as flight
    from roster_madeline_1226 import roster
    from coop_partner_pose import compile_poses
    from coop_multibody import registry
    base = audit.N.Lives.T.B.ROM.read_bytes()
    image = bytearray(audit.M.compose(audit.K.probe(base)))
    flight.install(image)
    raw = audit.C.source_parent(base)
    rows = roster(raw)
    profiles = S.snapshots(raw,rows)
    single, split = compile_poses(bytes(image))
    catalogs = [('single_page',sorted(single)),
                ('all_102',sorted(set(single)|set(split))),
                ('expansion_registry',list(registry(all_partners=True)))]
    assert len(rows) == len(profiles) == 102
    result = dict(passed=False,source_only=True,parent_SHA256=H(image),
                  parent_source_SHA256=H(Path(S.__file__).read_bytes()),
                  input_profiles_SHA256=H(b''.join(n.encode()+profiles[n] for n in sorted(profiles))),
                  backup_half_open=[BACKUP,BACKUP+31],parked_selector=BACKUP+31,
                  additional_persistent_RAM_bytes=0,catalogs={},decoder=None)
    decoder_catalog = catalogs[1][1]
    result['decoder'] = decoder_checks(rows,decoder_catalog)
    matrices = {}
    for name,catalog in catalogs:
        old_blob, new_blob = S.code(rows,catalog), code(rows,catalog)
        assert len(old_blob)-len(new_blob) >= 200
        # Invoke the parent's exact matrix, with the sole code-producing
        # function replaced in memory. Its profile inputs remain unchanged.
        key = tuple(catalog)
        if key not in matrices:
            with patch.object(S,'code',code):
                matrices[key] = S.matrix(rows,profiles,catalog)
        matrix = matrices[key]
        result['catalogs'][name] = dict(matrix,parent_bytes=len(old_blob),
                                       saved_bytes=len(old_blob)-len(new_blob))
    # The proposed expansion binds the same dynamic menu ABI. Only its
    # source-producing function is substituted; no image composer is called.
    import coop_expansion as E
    placement = []
    for full in (False,True):
        with patch.object(E,'menu',S.code):
            module,old_data,entry,old_draw = E.payload(bytes(image),rows,full=full)
        with patch.object(E,'menu',code):
            compact,new_data,new_entry,new_draw = E.payload(bytes(image),rows,full=full)
        assert new_entry == entry and old_draw-new_draw == len(old_data)-len(new_data) == 210
        assert new_data[:len(module['blob'])] == old_data[:len(module['blob'])]
        assert 0xa000+len(new_data) <= BACKUP
        assert list(compact['names']) == list(module['names'])
        chunks = (module.get('repack') or {}).get('chunks',[])
        chunk_ranges = []
        for chunk in chunks:
            start = E.PAGES.index(chunk['page'])*1024+chunk['offset']
            end = start+chunk['bytes']
            assert start >= len(old_data) and end <= 6144
            assert len(new_data) <= len(old_data) <= start
            chunk_ranges.append([0xa000+start,0xa000+end])
        placement.append(dict(full=full,menu_entry=entry,old_dispatcher=old_draw,
                              new_dispatcher=new_draw,parent_payload_bytes=len(old_data),
                              compact_payload_bytes=len(new_data),saved_bytes=210,
                              gap_before_BACKUP=BACKUP-(0xa000+len(new_data)),
                              released_half_open=[0xa000+len(new_data),0xa000+len(old_data)],
                              preserved_repack_ranges=chunk_ranges))
    result['expansion_placement'] = placement
    result.update(passed=True,allocated_bytes=0,artifact_files_created=0,
                  scope='Source CPU and original102-profile A/Start matrix only. No native mapper, rendering, IRQ/NMI or installation qualification.',
                  integration='Import code as menu in coop_expansion; its payload/dispatcher offsets naturally move down by saved_bytes. The fixed BACKUP B800..B81F and parked B81F selector byte are unchanged. ZP03/04 are borrowed transiently and restored; native ISR closure remains required.')
    return result


if __name__ == '__main__':
    print(json.dumps(check(),indent=2))
