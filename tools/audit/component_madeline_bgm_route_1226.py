"""Pure source-only Madeline Browser preload repair in its existing95B.

No writer, installer, emulator, archive extraction or additional allocation.
The A14 Game and public Load entries and all95 successor bytes stay literal.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path

import compact_madeline_names_1226 as Asm

ROOT = Path(__file__).resolve().parents[2]
PIN = Asm.PIN
H = lambda value: sha256(value).hexdigest()
BANK, START, END, LOAD = 14, 0xa2ec, 0xa34b, 0xa3e5
PREIMAGE = '2bc3931423067f69ed360caadf169873cea6fd6385883a419929b60145135b6f'
SOURCE = '''
 pha
 lda $7308
 cmp #$80
 bne ButtonDone
 lda $73c9
 cmp #1
 beq Madeline
 cmp #66
 bcc Kind
 sbc #60
 bne Prep
Kind:
 ldx $73ca
 bne ButtonDone
 cmp #41
 bne SkipPit
 lda #15
 bne Prep
SkipPit:
 cmp #10
 bcc ButtonDone
 cmp #13
 bcs SkipCV3
 sbc #6
 bne Prep
SkipCV3:
 cmp #42
 beq Sunny
 cmp #61
 bcc ButtonDone
 cmp #65
 beq Mini
 lda #1
 bne Prep
Mini:
 lda #2
 bne Prep
Sunny:
 txa
Prep:
 jsr $a3e5
ButtonDone:
 pla
 sta $016a
 lda #$3e
 sta $016c
 lda #$a1
 sta $016d
 lda #$e3
 jmp $015a
Madeline:
 lda #6
 bne Prep
'''


def off(bank, pc):
    return Asm.off(bank, pc)


def span(raw, bank, pc, count):
    return Asm.span(raw, bank, pc, count)


def apply(raw, records, inverse=False):
    return Asm.apply(raw, records, inverse)


def source_closure(raw):
    assert H(span(raw, BANK, START, END - START)) == PREIMAGE
    assert span(raw, 99, 0xa13e, 7) == bytes.fromhex('ad08732940f01f')
    assert span(raw, 99, 0xa381, 7) == bytes.fromhex('e8e04b9002a200')
    assert sorted(span(raw,99,0xab3f,75)) == list(range(75))
    ordinary = bytes.fromhex('8d6a01a9ec8d6c01a9a28d6d01a98e205a01')
    caller = span(raw,66,0xa775,18)
    if caller == ordinary:
        actual_caller = dict(bank=66, PC=0xa775, selector=0x8e,target=START, continuation=0xa787)
    else:
        # The composed jukebox uses the same ordinary foreground protocol.
        # Bind its actual outer98 target and unique nested14 descriptor in
        # the source-owned MAIN child instead of assuming the old66 bytes.
        assert caller[:4] == bytes.fromhex('8d6a01a9')
        assert caller[5:9] == bytes.fromhex('8d6c01a9')
        assert caller[10:] == bytes.fromhex('8d6d01a9e2205a01')
        target = caller[4] | caller[9] << 8
        assert 0xbaa2 <= target < 0xbb6e
        main = span(raw,98,0xbaa2,0xbb6e - 0xbaa2)
        locations = [0xbaa2 + i for i in range(len(main) - 17) if main[i:i+18] == ordinary]
        assert len(locations) == 1
        actual_caller = dict(outer_bank=66, outer_PC=0xa775, outer_target=[98,target],
            bank=98, PC=locations[0], selector=0x8e,target=START,
            contract='Literal ordinary outer/nested Main FarCall; source-owned jukebox MAIN child only.')
    assert span(raw, 66, 0xa787, 3) == bytes.fromhex('4c5da7')
    assert span(raw, 1, 0xa000, 33) == bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    paths = ('src/character_select.s', 'src/sound_test.s', 'src/reset.s',
             'tools/audit/component_jukebox_1226.py')
    sources = {p:H((ROOT / p).read_bytes()) for p in paths}
    code = (ROOT / paths[0]).read_text()
    assert 'SoundInput:\n  farcall SoundTestInput' in code
    sound = (ROOT / paths[1]).read_text()
    assert '.proc SoundTestInput\n lda CrossoverMenuPressed' in sound
    assert 'Playback:\n lda CrossoverMenuPressed' in sound
    return dict(source_SHA256=sources,
        actual_current_caller=actual_caller,
        new_jukebox_caller='Existing ordinary nested Main FarCall in component_jukebox_1226.Original; same A14 target and foreground argument-store contract.',
        admission='Initialized Mode0/task3/menu8; Hero0..74, Kind0/1. Exact pressed80 preloads. Hero1 routes6 beforeKind, likeHero66.',
        A99_entry_A_N_Z_dead=dict(bank=99, PC=0xa13e, instruction='LDA7308'),
        transport='Retain original STA016A afterPLA. 0169 loads argument016A,016B JSRs A13E; its firstLDA killsA/N/Z. Original foreground transport carries C/V/D/I literally. TemporaryX is qualified through actual A99 fullreturn.',
        retained_public_PCs=dict(Browser=START, Game=END, Load=LOAD),
        narrow_scope='No arbitrary computed/foreign mapping, corrupted tuple or oldsavestate contract.')


def plan(raw):
    raw = bytes(raw)
    closure = source_closure(raw)
    code, symbols = Asm.assemble(SOURCE, START)
    assert len(code) == END - START == 95
    record = dict(offset=off(BANK, START), before=span(raw, BANK, START, 95),
                  after=code, role='Madeline Hero1 preloads Celeste tag6 before BGM/SFX Kind gate')
    image = apply(raw, [record])
    assert apply(image, [record], True) == raw
    assert image[:off(BANK, START)] == raw[:off(BANK, START)]
    assert image[off(BANK, END):] == raw[off(BANK, END):]
    receipt = dict(source_only=True, installed=False, allocation_granted=False,
        native_qualified=False, bytes=95, envelope=[BANK,START,END], symbols=symbols,
        parent_SHA256=H(raw), candidate_SHA256=H(image), before_SHA256=PREIMAGE,
        after_SHA256=H(code), source_SHA256=H(SOURCE.encode()), source_closure=closure,
        savings='TwoNOPs2B; LDXKind preservesHeroA and removes redundantLDAHero3B; afterKind Hero<66 makes BCSafterCMP65/BEQ impossible2B; SunnyKind0 hasX0 soTXA replacesLDA0 for1B. Eight bytes fund CMP1/BEQ and LDA6/BNE; originalSTA016A retained.',
        public_Game_and_Load_literal=True,
        remaining=['Actual fullreturn/temporaryX and IRQ/lagNMI CPU controls.',
                   'Root composed first-use, real PPU/audio/interrupt timing and native BGM qualification.'])
    return [record], receipt


def _prefix(raw, values, *, initial_a=91, initial_x=57, initial_y=103, flags=0x31):
    from verify_native_relocation import NesMPU
    m = [0] * 65536
    m[0xa000:0xc000] = span(raw, BANK, 0xa000, 8192)
    for address, value in values.items():
        m[address] = value
    m[0x16a] = initial_a
    c = NesMPU(memory=m, pc=START)
    c.a, c.x, c.y, c.p, c.sp = initial_a, initial_x, initial_y, flags, 0xdf
    c.stPushWord(0x799f)
    for _ in range(200):
        if c.pc in (LOAD, 0x15a):
            return c, m
        c.step()
    raise AssertionError(('Browser prefix bound', hex(c.pc)))


def qualify_prefix(raw):
    records, receipt = plan(raw)
    image = apply(raw, records)
    digest, routes = sha256(), Counter()
    for hero in range(75):
        for kind in (0,1):
            for pressed in range(256):
                values = {0x73c9:hero, 0x73ca:kind, 0x7308:pressed}
                old, a = _prefix(raw, values)
                new, b = _prefix(image, values)
                expected = old.pc == LOAD or hero == 1 and pressed == 0x80
                assert (new.pc == LOAD) == expected, (hero,kind,pressed)
                assert (old.y,old.sp + (3 if old.pc == LOAD else 0),old.p & 0x7c) == (new.y,new.sp + (3 if new.pc == LOAD else 0),new.p & 0x7c), (hero,kind,pressed)
                if new.pc == LOAD:
                    assert new.a == (6 if hero == 1 else old.a)
                    routes[hero,kind,new.a] += 1
                else:
                    assert (new.a,b[0x16c],b[0x16d]) == (0xe3,0x3e,0xa1)
                if pressed != 0x80 or hero >= 66 or hero == 1:
                    assert old.x == new.x
                digest.update(bytes((hero,kind,pressed,old.pc == LOAD,new.pc == LOAD,new.a,new.x,new.p)))
    status_cases = 0
    for hero in range(75):
        for kind in (0,1):
            for pressed in (0,0x40,0x80):
                for flags in (0x20|c|v|d|i for c in (0,1) for v in (0,64)
                              for d in (0,8) for i in (0,4)):
                    values = {0x73c9:hero,0x73ca:kind,0x7308:pressed}
                    old,_ = _prefix(raw,values,flags=flags)
                    new,_ = _prefix(image,values,flags=flags)
                    assert (old.y,old.p & 0x7c) == (new.y,new.p & 0x7c)
                    if hero != 1 or pressed != 128:
                        assert old.pc == new.pc and old.a == new.a
                        assert old.p == new.p
                    else:
                        assert new.pc == LOAD and new.a == 6
                    status_cases += 1
    receipt.update(prefix_cases=75*2*256, all256_pressed_bytes=True,
        separate_C_V_D_I_controls=status_cases,
        case_SHA256=digest.hexdigest(), typed_preload_routes=[dict(hero=h,kind=k,tag=t,cases=n)
            for (h,k,t),n in sorted(routes.items())])
    return receipt


def _seed(image, banks, hero, kind, *, pressed=0x80):
    from qualify_jukebox_interrupts_1226 import Bus
    m = Bus(image)
    for index, data in enumerate(banks, 4):
        m.ram[index][:] = data
    m.maps[1], m[0x145] = 0x8e, 0x8e
    m[0x7307], m[0x771], m[0x139] = 8, 0, 255
    m[0x73c9], m[0x73ca], m[0x73cb], m[0x7308] = hero,kind,0,pressed
    # Genuine retained same-hero portrait; ordinary A playback does not need
    # to rebuild or borrow an arbitrary cold actor. Queue starts empty.
    m[0x2ff], m[0x2fb], m[0x7382] = hero,0,0
    m[0x16a] = 91
    m.clear()
    return m


def _run(m, *, a=91, watch=None, bound=4000000, pc=START):
    from qualify_jukebox_interrupts_1226 import machine, until
    c = machine(m, pc, a=a, x=57, y=103, p=0x31)
    c.stPushWord(0x5aff)
    result = until(c, (0x5b00,0xd7), bound=bound, watch=watch)
    return c, result


def _snapshot(m, sp):
    addresses = (*range(0x100),*range(0x15a,0x17b),*range(0x101+sp,0x800),*range(0x5c00,0x8000))
    return (bytes(m[i] for i in addresses),tuple(map(bytes,m.ram[1:])),
            tuple(m.maps),m.low,tuple(m.chr),m.upper,m.address,m.toggle,m.buffer,
            bytes(m.vram),m.ppuctrl,m.ppumask)


def qualify_full(raw, *, fixture=None, boot=None, interrupts=False):
    """Actual A14/A99 fullreturns, with genuine existing bootstrap/cache code.

    ``fixture`` may be root's composed metadata/art/music candidate, provided
    its old95B Browser and public input entry still bind. No callbacks are
    stubbed. Warm controls cover all75 rows and bothKinds; cold controls use
    current66 plus new1. Native/raster/listening claims are deliberately absent.
    """
    from qualify_jukebox_interrupts_1226 import regs, vector
    if boot is None:
        from study_cf_main_hot_lag_1214 import boot_banks
        boot, boot_receipt = boot_banks(fixture or raw)
    else:
        boot_receipt = dict(root_supplied=True, banks_SHA256=list(map(H,boot)))
    base = bytes(fixture or raw)
    records, receipt = plan(base)
    image = apply(base, records)
    prepared = {None:tuple(boot)}
    rows, first_uses = [], []
    def banks_for(tag):
        if tag not in prepared:
            m = _seed(base, boot, 66, 0)
            c, result = _run(m, a=tag, pc=LOAD)
            prepared[tag] = tuple(bytes(v) for v in m.ram[4:])
            first_uses.append(dict(tag=tag, **result,
                cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex()))
        return prepared[tag]
    for hero in range(75):
        for kind in (0,1):
            probe,_ = _prefix(image,{0x73c9:hero,0x73ca:kind,0x7308:128})
            tag = probe.a if probe.pc == LOAD else None
            seed = banks_for(tag)
            pair = []
            for code in (base,image):
                m = _seed(code,seed,hero,kind)
                events = []
                def watch(c):
                    if c.memory.maps[1] == 0x8e and c.pc == LOAD:
                        events.append(c.a)
                c, result = _run(m,watch=watch)
                pair.append((regs(c),_snapshot(m,c.sp),tuple(m.IO),events,result))
            assert pair[0][:2] == pair[1][:2], ('Full Browser return',hero,kind,
                pair[0][0],pair[1][0],
                [(i,next(((j,a,b) for j,(a,b) in enumerate(zip(x,y)) if a != b),None))
                 for i,(x,y) in enumerate(zip(pair[0][1],pair[1][1])) if x != y],
                pair[0][2][:8],pair[1][2][:8])
            if hero == 1:
                assert pair[1][2][:2] == ((0x5116,4),(0x5116,0xe2))
                assert pair[1][2][2:] == pair[0][2]
            else:
                assert pair[0][2] == pair[1][2], ('Warm ordered IO',hero,kind)
            assert pair[1][3] == ([tag] if tag is not None else [])
            rows.append(dict(hero=hero,kind=kind,preload=tag,return_regs=list(pair[1][0]),
                             cycles=[pair[0][4]['cycles'],pair[1][4]['cycles']]))
    cold = []
    for hero in (66,1):
        for kind in (0,1):
            pair = []
            for code in ((base,image) if hero == 66 else (image,)):
                m = _seed(code,boot,hero,kind)
                calls, pending, uses = [], False, []
                def watch(c):
                    nonlocal pending
                    if c.memory.maps[1] == 0x8e and c.pc == LOAD:
                        calls.append(c.a)
                    if c.memory.maps[1] == 0xe3 and c.pc == 0xa13e:
                        pending = True
                        uses.append(dict(entry_A=c.a,first_instruction='LDA7308'))
                c,result = _run(m,watch=watch)
                assert calls == [6]
                assert pending
                pair.append((regs(c),_snapshot(m,c.sp),tuple(m.IO),result,uses))
                assert bytes(m.ram[5]) == prepared[6][1]
                assert bytes(m.ram[6]) == prepared[6][2]
            if hero == 66:
                assert pair[0][:3] == pair[1][:3], ('Cold temporary retirement',kind)
            cold.append(dict(hero=hero,kind=kind,tag=6,actual_fullreturn=True,
                             cold_cycles=pair[-1][3]['cycles'],input_entry=pair[-1][4]))
    receipt.update(passed=True, fullreturn_cases=len(rows), fullreturn_rows=rows,
        cold_cases=cold, actual_cache_first_uses=first_uses, bootstrap=boot_receipt,
        callbacks_stubbed=False, all75_bothKinds_AXYP_SP_RAM_maps_equal=True,
        old74_IO_literal=True, new1_only_added_warm_C_loan_IO=[[0x5116,4],[0x5116,0xe2]],
        root_native_claimed=False)
    receipt['argument_first_use'] = qualify_argument(base,image,banks_for(6))
    if interrupts:
        receipt['interrupts'] = qualify_interrupts(base, image, banks_for(6))
    return receipt


def qualify_argument(base,image,banks):
    """Poison the old argument byte; retain its actual writer before consumer.

    All75 normal Hero rows/bothKinds reach the actual foreground transport and
    full A99 return. Full RAM/SMC equality has no016A exception at finalreturn.
    The original STA016A remains in the95B proposal, and every poison is
    overwritten before its actual foreground argument load.
    """
    _,p = plan(base)
    tail = p['symbols']['ButtonDone'] + 1
    assert span(image,BANK,tail,3) == bytes.fromhex('8d6a01')
    digest, writers, cases = sha256(),Counter(),0
    for hero in range(75):
        for kind in (0,1):
            reference = None
            for argument in (0,91,255):
                m = _seed(image,banks,hero,kind)
                m[0x16a] = argument
                m.clear()
                entries = []
                def watch(c):
                    if c.memory.maps[1] == 0xe3 and c.pc == 0xa13e:
                        entries.append(c.a)
                c,result = _run(m,pc=tail,watch=watch)
                assert entries == [91]
                writes = [(point,at,value) for point,at,value in m.writes if at == 0x16a]
                assert writes and writes[0] == ((BANK,tail),0x16a,91), (hero,kind,argument,writes[:1])
                writers[writes[0][0]] += 1
                observable = (c.a,c.x,c.y,c.p,c.sp,_snapshot(m,c.sp),tuple(m.IO))
                if reference is None:
                    reference = observable
                else:
                    assert observable == reference, ('Argument first-use return',hero,kind,argument)
                digest.update(bytes((hero,kind,argument,c.a,c.x,c.y,c.p)))
                cases += 1
    return dict(passed=True,cases=cases,argument_values=[0,91,255],
        actual_transport_argument_load=True,original_STA016A_retained=True,
        actual_writer_before_argument_load=True,A99_first_LDA7308_kills_A_N_Z=True,
        exact_public_AXYP_SP_and_all_live_RAM_SMC_maps_IO=True,
        final_016A_not_masked=True,case_SHA256=digest.hexdigest(),
        first_overwrite=[dict(bank=point[0],PC=point[1],cases=n)
                         for point,n in sorted(writers.items())],
        scope='Initialized pureA input only; other pressed bytes skip every preload and inherit the ordinary outer FarCall A==SafecallA contract. Root native/ISR schedule remains separate.')


def qualify_interrupts(base, image, banks):
    """Every reached changed Browser head executes real IRQ and lagNMI."""
    from qualify_jukebox_interrupts_1226 import vector, regs
    counts, heads, minimum = Counter(),set(),255
    for hero,kind,pressed in ((1,0,128),(1,1,128),(66,0,128),(41,0,128),(0,1,128),(0,0,0),(0,0,64)):
        m = _seed(image,banks,hero,kind,pressed=pressed)
        seen = set()
        def watch(c):
            nonlocal minimum
            if c.memory.maps[1] != 0x8e or not START <= c.pc < END or c.pc in seen:
                return
            seen.add(c.pc)
            heads.add(c.pc)
            for event in ('IRQ','NMI'):
                old,a = vector(c,event,base)
                new,b = vector(c,event,image)
                assert _snapshot(old,c.sp) == _snapshot(new,c.sp)
                assert old.IO == new.IO
                if event == 'IRQ':
                    assert b['steps'] > 0
                minimum = min(minimum,b['minimum_SP'])
                counts[event] += 1
        _run(m,watch=watch)
    assert minimum > 0x7a
    return dict(passed=True,cuts=dict(counts),distinct_Browser_heads=len(heads),
                minimum_SP=minimum,whole_actual_IRQ_and_lagNMI=True,
                exact_AXYP_SP_PC_live_stack_SMC_RAM_banks_IO=True,
                scope='Main hasNmiDisableFF. No normal-NMI partial packet or physical raster schedule is manufactured.')


def qualify(raw, *, fixture=None, boot=None, interrupts=True):
    """Aggregate only bounded in-memory checks; no files or native execution."""
    prefix = qualify_prefix(fixture or raw)
    receipt = qualify_full(raw,fixture=fixture,boot=boot,interrupts=interrupts)
    receipt['prefix_qualification'] = prefix
    receipt['component_file_SHA256'] = H(Path(__file__).read_bytes())
    return receipt
