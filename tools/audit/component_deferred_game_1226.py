"""Pure joint Browser95/Game154 proposal; no shared source files are edited.

Requires the new typed Load16/17 status ABI, C1 failure/C0 success. Existing
generic0..15 retain their loader ABI. Input A and
transport016A are dead at both old callbacks; Game caller X/Y are dead before
semantic use at its sole normal66:A818 continuation. Browser X/Y likewise
are not input parameters to99:A13E; real continuation qualification is needed.
Sunny BGM loading belongs to the composed A99 typed17 guard after QuietReset.
CV3 rows10..12 require their native tag3..5 code for both Music and SFX.
"""
from hashlib import sha256
from pathlib import Path
import component_madeline_bgm_route_1226 as Old
from component_compact_music_menu_1213 import assemble

H = lambda data: sha256(data).hexdigest()
SLOTS = {'BROWSER': (0xa2ec, 95), 'GAME': (0xa34b, 154)}
GAME_PREIMAGE = 'e325b30a8cb483c99b2bda4849fe7737e7a8cd978eae3b9bacdbe571daf8a617'
GAME = '''
.segment "GAME"
Game:
 lda $6002
 cmp #4
 bne NotZelda
 lda $73f8
 beq GameConfirm
 lda #16
 bcs GameLoad
Madeline:
 lda #6
 bne Prep
NotZelda:
 cmp #5
 bne NotCV
 lda $5fe7
 beq GameConfirm
 cmp #4
 beq Getsu
 bcs GameConfirm
 adc #2
 bne GameLoad
Getsu:
 lda #8
 bne GameLoad
NotCV:
 cmp #16
 bne Sonic
 lda $730b
 and #$60
 beq GameConfirm
 cmp #$60
 beq GameConfirm
 cmp #$40
 lda #5
 rol a
GameLoad:
 cmp #16
 bcs TypedLoad
 jsr $a3e5
GameConfirm:
 lda #$94
 ldx #$be
 ldy #$58
GameCall:
 sty $016c
 stx $016d
 jmp $015a
Sonic:
 cmp #43
 bne Pit
 lda $5ffe
 sbc #3
 cmp #2
 bcs GameConfirm
 adc #13
 bne GameLoad
Pit:
 cmp #6
 bne Mario
 ldx $5fe0
 dex
 bne GameConfirm
 lda #15
 bne GameLoad
Mario:
 tax
 bne Direct
 lda $730a
 cmp #4
 bne GameConfirm
 lda #6
 bne GameLoad
Direct:
 ldx #6
FindDirect:
 cmp DirectRaw,x
 beq DirectHit
 dex
 bpl FindDirect
 bmi GameConfirm
DirectHit:
 lda DirectTag,x
 bpl GameLoad
DirectTag:
 .byte 17,1,2,7,8,9,12
'''


def program():
    browser = Old.SOURCE
    assert browser.startswith('\n pha\n')
    browser = browser.replace('\n pha\n', '\n', 1)
    cv3 = '''SkipPit:
 cmp #10
 bcc ButtonDone
 cmp #13
 bcs SkipCV3
 sbc #6
 bne Prep
SkipCV3:
'''
    assert browser.count(cv3) == 1
    browser = browser.replace(cv3, 'SkipPit:\n')
    dispatch = ' bcc Kind\n sbc #60\n bne Prep\nKind:\n'
    assert browser.count(dispatch) == 1
    browser = browser.replace(dispatch, ''' bcc CheckCV3
 sbc #60
 bne Prep
CheckCV3:
 cmp #10
 bcc Kind
 cmp #13
 bcs Kind
 sbc #6
 bne Prep
Kind:
''')
    browser = browser.replace(' cmp #65\n beq Mini\n lda #1\n bne Prep\nMini:\n lda #2\n bne Prep\n',
        ' cmp #65\n lda #2\n bcs Prep\n lsr a\n bne Prep\n')
    # This stub occupies the unreachable fallthrough after raw4's always
    # taken BCS. Both relative branches fit their real assembled distances.
    browser = browser.replace('Madeline:\n lda #6\n bne Prep\n', '')
    # CMP42/BEQ reaches Sunny with Z1. The A99 guard owns its one typed17
    # load after stopping audio; no legacy0 attempt may consume a read fault.
    browser = browser.replace('Sunny:\n txa\nPrep:\n',
                              'Sunny:\n beq ButtonDone\nPrep:\n')
    tail = ''' pla
 sta $016a
 lda #$3e
 sta $016c
 lda #$a1
 sta $016d
 lda #$e3
 jmp $015a
'''
    assert tail in browser
    browser = browser.replace(tail, ' lda #$e3\n ldx #$a1\n ldy #$3e\n jmp GameCall\n')
    source = '.segment "BROWSER"\nBrowser:\n' + browser + '''
TypedLoad:
 jsr $a3e5
 bcc GameConfirm
 lda #1
 rts
DirectRaw:
 .byte 23,31,41,32,42,36,26
''' + GAME
    return assemble(source, SLOTS), source


def plan(raw):
    obj, source = program()
    expected, _ = Old.Asm.assemble(Old.SOURCE, 0xa2ec)
    assert Old.span(raw, 14, 0xa2ec, 95) == expected, 'Current Madeline95B Browser required'
    assert H(Old.span(raw, 14, 0xa34b, 154)) == GAME_PREIMAGE, 'Literal original Game154B required'
    assert Old.span(raw, 20, 0xbe58, 7) == bytes.fromhex('adfc7f2920f02e')
    assert Old.span(raw, 99, 0xa13e, 5) == bytes.fromhex('ad08732940')
    records = []
    for name, (pc, cap) in SLOTS.items():
        code = obj['images'][name]
        assert len(code) <= cap, (name, len(code), cap)
        records.append(dict(offset=Old.off(14, pc), before=Old.span(raw, 14, pc, cap),
            after=code.ljust(cap, b'\xea'), role='Joint same-envelope ' + name + ' typed owner confirm'))
    image = Old.apply(raw, records)
    assert Old.apply(image, records, True) == raw
    assert Old.span(image, 14, 0xa3e5, 3) == Old.span(raw, 14, 0xa3e5, 3)
    return records, dict(source_only=True, qualified=False, installed=False,
        source=source, source_SHA256=H(source.encode()), candidate_SHA256=H(image),
        sizes={name: len(data) for name, data in obj['images'].items()}, symbols=obj['symbols'],
        literal_public_Load=0xa3e5, no_new_allocation=True,
        contracts='Typed Load16=Zelda/17=Sunny status. Browser CV3 rows10..12 preload matching tags3..5 for both Music and SFX; all other generic1..15 routes retain their Kind behavior except dead caller C/X/Y. Old20:BE58 killsA and returns0; failure1 returns before cheat/publication. Browser Sunny bypasses legacy0 and requires the composed99 typed17 guard after QuietReset. Browser99:A13E killsA. Shared016A is a dead transport temporary, not an argument read by either callback.',
        remaining=['Full typed routing, continuation, liveSMC, IRQ/NMI and first-use/fault qualification before integration.'])


def _route(raw, pc, values, *, typed_success=True):
    from verify_native_relocation import NesMPU
    m = [0] * 65536
    m[0xa000:0xc000] = Old.span(raw, 14, 0xa000, 8192)
    for at, value in values.items():
        m[at] = value
    m[0x16a] = 91
    c = NesMPU(memory=m, pc=pc)
    c.a, c.x, c.y, c.p, c.sp = 91, 57, 103, 0x31, 0xdf
    c.stPushWord(0x799f)
    loads = []
    for _ in range(800):
        if c.pc in (0x15a, 0x79a0):
            return dict(loads=loads, terminal=c.pc, A=c.a, SP=c.sp,
                        target=[m[0x16c] | m[0x16d] << 8, c.a])
        if c.pc == 0xa3e5:
            loads.append(c.a)
            if c.a in (16, 17):
                assert c.p & c.CARRY, ('Typed request did not default to failure', c.a)
                c.p = (c.p & ~c.CARRY) | (0 if typed_success else c.CARRY)
            c.pc = c.stPopWord() + 1
            continue
        assert m[c.pc], (hex(c.pc), c.sp)
        c.step()
    raise AssertionError(('Route bound', hex(c.pc), c.sp))


def qualify_routes(raw):
    records, info = plan(raw)
    image = Old.apply(raw, records)
    game_cases, browser_cases, failure_cases = 0, 0, 0
    fields = {0: 0x730a, 4: 0x73f8, 5: 0x5fe7, 6: 0x5fe0, 16: 0x730b, 43: 0x5ffe}
    for owner in range(44):
        for value in range(256) if owner in fields else (0,):
            values = {0x6002: owner}
            if owner in fields:
                values[fields[owner]] = value
            before = _route(raw, 0xa34b, values)
            after = _route(image, 0xa34b, values)
            expected = [16] if owner == 4 and value else [17] if owner == 23 else before['loads']
            assert after['loads'] == expected, (owner, value, before, after)
            assert after['terminal'] == 0x15a and after['target'] == [0xbe58, 0x94] and after['SP'] == before['SP']
            if expected and expected[0] in (16, 17):
                failed = _route(image, 0xa34b, values, typed_success=False)
                assert failed['terminal'] == 0x79a0 and failed['A'] == 1 and failed['SP'] == 0xdf
                failure_cases += 1
            game_cases += 1
    for hero in range(75):
        for kind in (0, 1):
            for pressed in range(256):
                values = {0x7308: pressed, 0x73c9: hero, 0x73ca: kind}
                before = _route(raw, 0xa2ec, values)
                after = _route(image, 0xa2ec, values)
                expected = ([hero - 7] if pressed == 128 and 10 <= hero <= 12 else
                            [] if (hero, kind, pressed) == (42, 0, 128) else before['loads'])
                assert expected == after['loads'], (hero, kind, pressed, before, after)
                assert after['terminal'] == 0x15a and after['target'] == [0xa13e, 0xe3] and after['SP'] == before['SP']
                browser_cases += 1
    return dict(passed=True, source_only=True, files_written=0, sizes=info['sizes'],
        symbols=info['symbols'], candidate_SHA256=H(image),
        Game_cases=game_cases, Browser_cases=browser_cases, typed_failure_cases=failure_cases,
        scope='Exact unchanged route truth tables over all256 variant bytes and all256 pressed bytes. Loader is intercepted only to test route/status transport; no producer/native qualification is claimed.')


def qualify_browser_callbacks(raw):
    """Actual A14/A99 callbacks; only declared dead X/Y/SMC016A may differ."""
    import study_cf_main_hot_lag_1214 as Hot
    from qualify_jukebox_interrupts_1226 import regs
    records, info = plan(raw)
    image = Old.apply(raw, records)
    banks, boot = Hot.boot_banks(raw)
    rows = []
    for hero, kind, pressed in ((0,0,0),(1,0,128),(1,1,128),(8,0,128),(8,1,128),
            (42,0,128),(42,1,128),(65,0,128),(65,1,128),(66,0,128),(66,1,128),
            (74,0,0),(74,1,64),(42,0,32),(42,0,16),(0,0,4),(0,0,1)):
        before = Old._seed(raw, banks, hero, kind, pressed=pressed)
        after = Old._seed(image, banks, hero, kind, pressed=pressed)
        a, ar = Old._run(before)
        b, br = Old._run(after)
        # Input X/Y are caller-dead; branch flags are consumed by MenuIdle.
        assert (a.a, a.sp, a.pc) == (b.a, b.sp, b.pc)
        addresses = (*range(0x100), *range(0x15a,0x17b), *range(0x101+a.sp,0x800), *range(0x5c00,0x8000))
        differences = [(at, before[at], after[at]) for at in addresses if before[at] != after[at]]
        assert all(at == 0x16a for at, _, _ in differences), (hero,kind,pressed,differences[:12])
        assert tuple(map(bytes,before.ram[1:])) == tuple(map(bytes,after.ram[1:]))
        assert (before.maps,before.low,before.chr,before.upper,before.address,before.toggle,before.buffer,
                before.vram,before.ppuctrl,before.ppumask) == (after.maps,after.low,after.chr,after.upper,
                after.address,after.toggle,after.buffer,after.vram,after.ppuctrl,after.ppumask)
        if (hero, kind, pressed) == (42, 0, 128):
            # Retiring the old warm legacy0 preloader removes only its C4
            # header-read mapping pair. Actual guarded17 cold/fault behavior
            # is qualified in the complete composition, not this old99 run.
            assert before.IO[:2] == [(0x5116, 4), (0x5116, before.maps[2])]
            assert before.IO[2:] == after.IO
        else:
            assert before.IO == after.IO
        rows.append(dict(hero=hero,kind=kind,pressed=pressed,regs_before=regs(a),regs_after=regs(b),
                         dead_SMC_differences=differences, cycles=[ar['cycles'],br['cycles']]))
    return dict(passed=True, cases=len(rows), rows=rows, actual_A14_A99=True,
                actual_boot=boot, candidate_SHA256=H(image))


def qualify_browser_flags(raw):
    """All C/V/D/I inputs through the real affected CF Browser callbacks."""
    import study_cf_main_hot_lag_1214 as Hot
    from qualify_jukebox_interrupts_1226 import machine, until
    records, info = plan(raw)
    image = Old.apply(raw, records)
    banks, boot = Hot.boot_banks(raw)
    prepared, digest, cases = {}, sha256(), 0
    for tag in (1, 2):
        m = Old._seed(raw, banks, 65, 0)
        Old._run(m, a=tag, pc=Old.LOAD)
        prepared[tag] = tuple(bytes(v) for v in m.ram[4:])
    for hero in range(61, 66):
        for flags in (0x20 | c | v | d | i for c in (0, 1) for v in (0, 64)
                      for d in (0, 8) for i in (0, 4)):
            pair = []
            for code in (raw, image):
                m = Old._seed(code, prepared[2 if hero == 65 else 1], hero, 0)
                c = machine(m, 0xa2ec, a=91, x=57, y=103, p=flags)
                c.stPushWord(0x5aff)
                until(c, (0x5b00, 0xd7), bound=4000000)
                pair.append(((c.a, c.x, c.y, c.p, c.sp, c.pc),
                             Old._snapshot(m, c.sp), tuple(m.IO)))
            assert pair[0] == pair[1], ('Affected Browser full flag return', hero, flags)
            digest.update(bytes((hero, flags, *pair[1][0][:5])))
            cases += 1
    return dict(passed=True, actual_A14_A99=True, actual_boot=boot,
                cases=cases, rows=list(range(61, 66)), C_V_D_I_inputs=16,
                exact_AXYP_SP_PC_persistent_memory_and_ordered_IO=True,
                case_SHA256=digest.hexdigest(), candidate_SHA256=H(image),
                source_only=True, files_written=0)


def qualify_cv3_callbacks(raw):
    """Prepared real old/new CV3 callbacks, both Kinds and every C/V/D/I."""
    import study_cf_main_hot_lag_1214 as Hot
    from qualify_jukebox_interrupts_1226 import machine, until, regs
    records, info = plan(raw)
    image = Old.apply(raw, records)
    boot, bootstrap = Hot.boot_banks(raw)
    prepared = {}
    for tag in (3, 4, 5):
        m = Old._seed(raw, boot, 10, 0)
        Old._run(m, a=tag, pc=Old.LOAD)
        prepared[tag] = tuple(bytes(v) for v in m.ram[4:])
    count, digest = 0, sha256()
    for hero in (10, 11, 12):
        for kind in (0, 1):
            for flags in (0x20 | c | v | d | i for c in (0, 1) for v in (0, 64)
                          for d in (0, 8) for i in (0, 4)):
                pair = []
                for code in (raw, image):
                    m = Old._seed(code, prepared[hero - 7], hero, kind)
                    c = machine(m, 0xa2ec, a=91, x=57, y=103, p=flags)
                    c.stPushWord(0x5aff)
                    until(c, (0x5b00, 0xd7), bound=4000000)
                    pair.append((regs(c), Old._snapshot(m, c.sp), tuple(m.IO)))
                assert pair[0][:2] == pair[1][:2], ('CV3 callback ABI', hero, kind, flags)
                if kind:
                    assert pair[1][2][:2] == ((0x5116, 4), (0x5116, 0xe2))
                    assert pair[1][2][2:] == pair[0][2], ('CV3 SFX warm mapping pair', hero, flags)
                else:
                    assert pair[0][2] == pair[1][2], ('CV3 Music ordered IO', hero, flags)
                digest.update(bytes((hero, kind, flags, *pair[1][0][:5])))
                count += 1
    return dict(passed=True, source_only=True, files_written=0,
        cases=count, rows=[10,11,12], kinds=[0,1], C_V_D_I_inputs=16,
        actual_old_new_callbacks=True, exact_AXYP_SP_PC_memory=True,
        ordered_IO='Music exact; SFX adds only initial warm C4 header-map/restore pair.',
        prepared_by_actual_original_public_Load=True, bootstrap=bootstrap,
        case_SHA256=digest.hexdigest(), candidate_SHA256=H(image))


def qualify_cv3_consumers(raw, image):
    """Actual cold UI, BF50, NMI, Stop and foreign-cache continuations."""
    import json
    from unittest.mock import patch
    import qualify_music_first_consumers_1226 as Q
    import component_deferred_music_boot_1226 as Core
    parent = Core.source_parent(raw)
    ledger_path = Core.ROOT / 'docs/qa/bgm-bank-fit-1226.json'
    ledger = json.loads(ledger_path.read_bytes())['rows']
    expected = {(r['tag'], r['bank']): r['output_SHA256'] for r in ledger}
    tags = Old.span(raw,14,0xa488,16)
    loads, native_entries, publications = [], [], []
    BaseBus, BaseCPU = Q.ConsumerBus, Q.ConsumerCPU
    class Bus(BaseBus):
        def __init__(self, *args, **kwargs):
            self.cv_reads, self.cv_pending = 0, None
            super().__init__(*args, **kwargs)
        def __getitem__(self, at):
            value = super().__getitem__(at)
            if at == 0x2007:
                self.cv_reads += 1
            return value
        def __setitem__(self, at, value):
            if at == 0x73cc and value == 1 and getattr(self, 'watch_consumers', False):
                hero = self[0x73c9]
                if hero in (10,11,12):
                    assert self.cv_pending is None
                    assert self.ram[4][0x1ff0] == tags[hero - 7]
                    publications.append((hero,self[0x73ca],self.ram[4][0x1ff0]))
            return super().__setitem__(at,value)
    class CPU(BaseCPU):
        def step(self):
            m = self.memory
            if getattr(m, 'watch_consumers', False):
                point = Q.point(self)
                pending = m.cv_pending
                if pending and (*point,self.sp) == pending['return']:
                    tag = pending['tag']
                    assert m.ram[4][0x1ff0] == tags[tag]
                    pending['PPUDATA_reads'] = m.cv_reads - pending.pop('reads_before')
                    pending['header'] = bytes(m.ram[4][0x1ff0:0x1ff4]).hex()
                    if pending['PPUDATA_reads']:
                        pending['output_SHA256'] = [H(m.ram[b]) for b in (5,6)]
                        assert pending['output_SHA256'] == [expected[tag,b] for b in (5,6)]
                    del pending['return']
                    loads.append(pending)
                    m.cv_pending = None
                if point == (0x8e,0xa3e5) and self.a in (3,4,5):
                    assert m.cv_pending is None
                    ret = (m[0x101+self.sp] | m[0x102+self.sp] << 8) + 1
                    m.cv_pending = dict(tag=self.a,hero=m[0x73c9],kind=m[0x73ca],
                        SP=self.sp,reads_before=m.cv_reads,
                        **{'return':(0x8e,ret,self.sp+2)})
                if point == (5,0xbf50) and m[0x73c9] in (10,11,12):
                    hero, kind = m[0x73c9], m[0x73ca]
                    assert m.cv_pending is None and m.ram[4][0x1ff0] == tags[hero - 7]
                    assert bytes(m.ram[5][0x1f50:0x1f60]) != b'\x5a' * 16
                    native_entries.append((hero,kind))
            return super().step()
    with patch.object(Q,'ConsumerBus',Bus), patch.object(Q,'ConsumerCPU',CPU):
        primary = Q.run(parent,only='sound',image=image,sound_targets=(10,11,12),browse_kind=1)
        assert all(r['returned'] for r in primary['rows'])
        ready, bootstrap = Q.Reset.execute(image)
        banks = tuple(map(bytes,ready.ram[4:8]))
        authority = Q.Packet.Current.Cadence.Previous.Authority
        bundle = dict(authority.scoped_load(authority.AUTHORITY),raw=image)
        with Q.T.context(), patch.object(Q.Hot,'boot_banks',lambda unused:(banks,{})), \
             patch.object(Q.T.W,'ControllerBus',Bus), patch.object(Q.N,'Bus',Bus), \
             patch.object(Q.N,'NesMPU',CPU), patch.object(Q.UI.F,'NesMPU',CPU), \
             patch.object(Q.UI.F,'invoke',Q.native_invoke):
            m = Q.UI.seed(bundle,0)
            Q.N.invoke(m,'SoundTestEnter')
            Q.nmi(m); Q.UI.key(m,0); Q.nmi(m); Q.UI.key(m,0); Q.nmi(m)
            transitions = []
            sequence = ((10,1),(11,1),(12,1),(1,1),(11,1),
                        (42,0),(11,1),(8,1),(12,1),(12,1))
            def settle():
                Q.nmi(m); Q.UI.key(m,0); Q.nmi(m)
            for hero,kind in sequence:
                if m[0x73ca] != kind:
                    Q.UI.key(m,32); settle()
                for _ in range(75):
                    if m[0x73c9] == hero:
                        break
                    Q.UI.key(m,4); settle()
                assert (m[0x73c9],m[0x73ca],m[0x73cb]) == (hero,kind,0)
                before = Q.snapshot(m)
                first_load = len(loads)
                play = Q.action(m,'CV3 cache-chain Play',lambda:Q.UI.key(m,128))
                assert play['returned'] and m[0x73cc] == 1
                tick = Q.action(m,'CV3 cache-chain first NMI',lambda:Q.nmi(m))
                assert tick['returned']
                stop = Q.action(m,'CV3 cache-chain Stop',lambda:Q.UI.key(m,16))
                assert stop['returned'] and m[0x73cc] == 0
                stopped = Q.action(m,'CV3 cache-chain stopped NMI',lambda:Q.nmi(m))
                assert stopped['returned'] and m[0x73cc] == m[0x73cd] == 0
                transitions.append(dict(hero=hero,kind=kind,before=before,
                    after=Q.snapshot(m),loads=loads[first_load:],all_returns=True))
                Q.UI.key(m,0); Q.nmi(m)
    assert set((h,1) for h in (10,11,12)) <= set(native_entries)
    assert any(r['PPUDATA_reads'] == 0 and r['hero'] == 12 for r in loads)
    return dict(passed=True,source_only=True,Mesen=False,files_written=0,
        candidate_SHA256=H(image),primary_actions=len(primary['rows']),
        cold_UI_rows=[10,11,12],both_Kinds=True,first_and_stopped_NMI_returned=True,
        BF50_ready_entries=len(native_entries),BF50_rows_kinds=sorted(set(native_entries)),
        Playing1_ready_publications=len(publications),loads=loads,
        foreign_cache_transitions=transitions,bootstrap=bootstrap,
        source_ledger_SHA256=H(ledger_path.read_bytes()),
        scope='Actual controller UI and loaded native code. Every cold tag3/4/5 output matched its existing bank5/6 ledger before callback; BF50 required prepared tag before execution. Native/raster checks remain root-owned.')


def native_load_frames(raw, image):
    """Capture real UI/confirm frames at public LoadPHP; no invented callers.

    Returned CPU/memory objects are resumable to the real native_invoke
    sentinel PC5B00/SP E0. Each capture includes the complete page1/SMC image.
    The observer stops only at the declared public entry; no loader is stubbed.
    """
    from unittest.mock import patch
    import qualify_music_first_consumers_1226 as Q
    import component_deferred_music_boot_1226 as Core
    parent = Core.source_parent(raw)
    Base, frames = Q.ConsumerCPU, []
    class Capture(Base):
        def step(self):
            m = self.memory
            if getattr(m, 'watch_consumers', False) and Q.point(self) == (0x8e, 0xa3e5):
                memory = Q.N.fork(m)
                cpu = Base(memory=memory, pc=self.pc)
                cpu.a, cpu.x, cpu.y, cpu.p, cpu.sp = self.a, self.x, self.y, self.p, self.sp
                cpu.processorCycles = self.processorCycles
                summary = dict(target=self.a, menu=m[0x7307], hero=m[0x73c9], kind=m[0x73ca],
                    SP=self.sp, AXYP=[self.a,self.x,self.y,self.p],
                    return_PC=(m[0x101+self.sp] | m[0x102+self.sp] << 8) + 1,
                    C_window=m.rawtags[2], C_shadow=m[0x7da1], CurrentBank=m[0x145],
                    page1=bytes(m[0x100:0x200]).hex(),
                    live_stack=bytes(m[0x101+self.sp:0x1e1]).hex(),
                    terminal_PC=0x5b00, terminal_SP=0xe0,
                    producer='UI.seed/Start finalization; actual CrossoverMenuInput FarCall')
                frames.append(dict(cpu=cpu, memory=memory, summary=summary))
                raise Q.OwnerConsumer(dict(edge='Actual public LoadPHP frame observer', **summary))
            return super().step()
    with patch.object(Q, 'ConsumerCPU', Capture):
        Q.run(parent, only='select', image=image)
        Q.run(parent, only='sound', image=image, sound_targets=(8,42))
        Q.run(parent, only='sound', image=image, sound_targets=(47,), browse_kind=1)
    return frames


def qualify_caller_transport(raw):
    """Native confirm ancestry, actual BF return and caller-X liveness."""
    from unittest.mock import patch
    import qualify_music_first_consumers_1226 as Q
    from check_tmnt_render_oa import address
    T, N, UI, Hot = Q.T, Q.N, Q.UI, Q.Hot
    banks, bootstrap = Hot.boot_banks(raw)
    authority = Q.Packet.Current.Cadence.Previous.Authority
    bundle = dict(authority.scoped_load(authority.AUTHORITY), raw=raw)
    Base = Q.ConsumerCPU
    rows, transport = [], []
    class Probe(Exception):
        pass
    class CPU(Base):
        def step(self):
            m = self.memory
            tag, pc = Q.point(self)
            if getattr(m, 'probe_admission', False) and (tag, pc) == (0xc2, 0xa7fc):
                assert m[0x16d] == 0xbf
                raise Probe(self)
            if (tag, pc) == (0xc2, 0xa82a) and getattr(m, 'probe_live', False):
                m.x_live = True
                m.y_live = True
            if getattr(m, 'x_live', False):
                op, mode = self.disassemble[m[self.pc]]
                if op in ('LDX','TAX','TSX'):
                    m.x_live = False
                    m.x_kills.append((tag, pc, op))
                else:
                    assert mode not in ('abx','zpx','inx') and op not in ('TXA','TXS','INX','DEX','CPX','STX'), ('Returned GameX read before overwrite',tag,hex(pc),op,mode)
            if getattr(m, 'y_live', False):
                op, mode = self.disassemble[m[self.pc]]
                if op in ('LDY','TAY'):
                    m.y_live = False
                    m.y_kills.append((tag,pc,op))
                else:
                    assert mode not in ('aby','zpy','iny') and op not in ('TYA','INY','DEY','CPY','STY'), ('Returned GameY read before overwrite',tag,hex(pc),op,mode)
            return super().step()
    def interrupts(seed):
        for kind in ('IRQ','NMI'):
            m = N.fork(seed.memory)
            m.probe_admission = m.probe_live = m.x_live = m.y_live = False
            c = Base(memory=m,pc=seed.pc)
            c.a,c.x,c.y,c.p,c.sp = seed.a,seed.x,seed.y,seed.p,seed.sp
            old = c.a,c.x,c.y,c.p,c.sp,c.pc
            smc = bytes(m[0x15a:0x17b])
            c.nmi() if kind == 'NMI' else c.irq()
            for steps in range(300000):
                if (c.pc,c.sp) == (seed.pc,seed.sp):
                    break
                c.step()
            else:
                raise AssertionError(('Admission interrupt bound',kind,Q.point(c)))
            assert (c.a,c.x,c.y,c.p,c.sp,c.pc) == old
            assert bytes(m[0x15a:0x17b]) == smc and m[0x16d] == 0xbf
            transport.append(dict(kind=kind,steps=steps,target_high=0xbf))
    with T.context(), patch.object(Hot,'boot_banks',lambda unused:(banks,bootstrap)), \
         patch.object(T.W,'ControllerBus',Q.ConsumerBus), patch.object(N,'Bus',Q.ConsumerBus), \
         patch.object(N,'NesMPU',CPU), patch.object(UI.F,'NesMPU',CPU), \
         patch.object(Q,'ConsumerCPU',CPU), patch.object(UI.F,'invoke',Q.native_invoke):
        for slot in (0,4,22,31):
            base = UI.seed(bundle,slot)
            m = N.fork(base)
            m.probe_admission = True
            try:
                UI.key(m,16)
            except Probe as found:
                c = found.args[0]
                interrupts(c)
            else:
                raise AssertionError(('Actual admission return not reached',slot))
            for continuing in (0,1):
                m = N.fork(base)
                N.put(m,CrossoverContinue=continuing)
                m.probe_admission = False
                m.probe_live, m.x_live, m.y_live, m.x_kills, m.y_kills = True,False,False,[],[]
                result = UI.key(m,16)
                N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=result['A'],x=result['X'],y=result['Y'],p=result['P'])
                assert not m.x_live and m.x_kills and not m.y_live and m.y_kills
                rows.append(dict(slot=slot,continuing=continuing,first_X_kill=m.x_kills[0],first_Y_kill=m.y_kills[0]))
    return dict(passed=True,actual_admission_FarCall_return_high_BF=True,
                interrupts=transport,caller_X_dead_cases=rows,bootstrap=bootstrap,
                source_only=True,files_written=0)
