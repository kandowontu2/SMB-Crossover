"""Source-only A99 stopped ZeldaII owner guard; exact existing envelopes.

No writer, emulator or allocation.  Root must supply the A14 A16 API whose
carry reports authenticated readiness.  Normal initialized Mode8 owns HpValid0.
"""
from hashlib import sha256
from pathlib import Path
import compact_madeline_names_1226 as Asm

H = lambda data: sha256(data).hexdigest()
START, STOP, OLD_STOP = 0xa13e, 0xa2a2, 0xa286
INPUT_PREIMAGE = '60b7c86a1693e88436b93ec96f54fd0bbf23f345474e3dc066e1e9cd016845ba'
MAIN = '''
Input:
 lda $7308
 and #$40
 beq Navigate
 jsr QuietReset
 lda #3
 sta $7eb9
 sta $7307
 lda #1
 sta $0775
 rts
Navigate:
 lda $7308
 and #12
 beq Category
 jmp $a366
Changed:
 lda $73ca
 bne Queue
 ldx #2
Alias:
 lda $ab8a,x
 cmp $73c9
 beq AliasFound
 dex
 bpl Alias
 bmi Queue
AliasFound:
 lda $ab8d,x
 sta $73c9
Queue:
 jmp $a3a7
Category:
 lda $7308
 and #$20
 beq Track
 lda $73ca
 eor #1
 sta $73ca
 lsr a
 sta $73cb
 beq Stop
Track:
 lda $7308
 and #3
 beq Playback
 pha
 jsr $b500
 stx $05
 ldx $73cb
 pla
 and #2
 beq NextTrack
 dex
 bpl TrackReady
 ldx $05
 dex
 bpl TrackReady
NextTrack:
 inx
 cpx $05
 bcc TrackReady
 ldx #0
TrackReady:
 stx $73cb
Stop:
 lda #0
 sta $73cc
 sta $73cd
 jsr $a2a9
 lda #2
 sta $73cd
 jmp Changed
Done:
 lda $02fb
 bpl DoneReturn
 jmp $e4d7
DoneReturn:
 rts
Playback:
 lda $7308
 and #$10
 bne Stop
 lda $7308
 bpl Done
 jsr QuietReset
 ldx $73c9
 jmp $ad09
Guard:
 ; Equality establishes C1 for the actual Load16 saved-P protocol.
 cpx #8
 bne StageCall
 lda #16
 sta $016a
 lda #$e5
 sta $016c
 lda #$a3
 sta $016d
 lda #$8e
 jsr $015a
 bcs Stop
StageCall:
 jsr StageVariant
Kind:
 lda $73ca
 beq Music
 lda $73d0
 cmp #6
 bcc Effect
 sbc #9
 cmp #3
 bcc Effect
 lda #6
 sta $73d0
Effect:
 lda $6002
 pha
 lda $73d0
 sta $6002
 sta $016a
 lda #$25
 sta $016c
 lda #$a4
 sta $016d
 lda #$9d
 jsr $015a
 pla
 sta $6002
 jsr $a497
 ldy #0
 lda ($03),y
 jsr $a40d
 iny
 lda ($03),y
 sta $73cf
 jsr $a58c
 jmp Play
Music:
 ldx $73cb
 lda $a7d0,x
 sta $73cf
 jmp Play
'''
STAGE = '''
StageVariant:
 jsr $a2a2
 sta $73d0
 jsr $a3f8
 beq StageDone
 sta $73c7
 sta $04
 lda $a732,x
 sta $73c6
 sta $03
 ldy #0
 lda ($03),y
 sta $73c8
 jsr $ad74
 sta ($03),y
 lda #1
 sta $73c5
StageDone:
 rts
'''
TAIL = '''
QuietReset:
 lda #0
 sta $73cc
 sta $73cd
 jmp $b56f
Play:
 lda #1
 sta $73cc
 sta $73cd
 jmp Changed
'''


def plan(raw):
    raw = bytes(raw)
    assert H(Asm.span(raw,99,START,STOP-START)) == INPUT_PREIMAGE
    assert Asm.span(raw, 99, START, 7) == bytes.fromhex('ad08732940f01f')
    assert Asm.span(raw, 99, 0xa3a4, 3) == bytes.fromhex('4c86a2')
    assert Asm.span(raw, 99, 0xa2a2, 6) == bytes.fromhex('bde0a5293f60')
    assert Asm.span(raw, 99, 0xad09, 11) == bytes.fromhex('ad0873c980d0034c6fb560')
    assert Asm.span(raw, 99, 0xb56f, 6) == bytes.fromhex('adca734c1ea2')
    # The moved Changed, Kind and Done entries have no remaining same-bank
    # direct callers outside this replaced body and the owned6B old veneer.
    bank = Asm.span(raw, 99, 0xa000, 8192)
    for target, expected in ((0xa16e, [0xa296]), (0xa21e, [0xb572]), (0xa299, [0xa1de])):
        positions = []
        for op in (0x20, 0x4c):
            needle, at = bytes((op, target & 255, target >> 8)), 0
            while (at := bank.find(needle, at)) >= 0:
                positions.append(0xa000 + at)
                at += 1
        assert sorted(positions) == expected, (hex(target), positions)
    main,symbols = Asm.assemble(MAIN+TAIL+STAGE,START)
    assert len(main) <= STOP-START, ('Input bytes',len(main),STOP-START)
    body = main.ljust(STOP-START,b'\xea')
    assert len(body) == STOP - START
    gate, _ = Asm.assemble('lda $7308\ncmp #$80\nbne Return\njmp Guard\nReturn:\nrts',
        0xad09, {'Guard':symbols['Guard']})
    assert len(gate) == 11
    rows = []
    def add(pc, after, role):
        rows.append(dict(offset=Asm.off(99, pc), before=Asm.span(raw,99,pc,len(after)),
                         after=bytes(after), role=role))
    add(START, body, 'Compact existing Input; retain publicInput and A2A2 raw leaf')
    add(0xad09, gate, 'Retain exactPressed80 admission, then placed owner guard')
    add(0xb56f, bytes.fromhex('20a9a24cdaa4'), 'Existing6B kind veneer becomes shared restore/reset tail')
    add(0xa3a4,b'\x4c'+symbols['Stop'].to_bytes(2,'little'),'Retarget actual navigation privateStop caller')
    assert Asm.span(raw,99,0xac5c,3) == bytes.fromhex('20f2a1')
    add(0xac5c,b'\x20'+symbols['StageVariant'].to_bytes(2,'little'),'Retarget actual picture privateStageVariant caller')
    image = Asm.apply(raw, rows)
    assert Asm.apply(image, rows, True) == raw
    return rows, dict(source_only=True, qualified=False, installed=False, new_allocation=0,
        parent_SHA256=H(raw), candidate_SHA256=H(image), source_SHA256=H(Path(__file__).read_bytes()),
        Input_envelope=[START, STOP], Input_bytes=len(main), reserved=STOP-START-len(main),
        symbols=symbols, records=len(rows), exact_inverse=True,
        preimages=[dict(offset=r['offset'],bytes=r['before'].hex(),SHA256=H(r['before'])) for r in rows],
        typed_scope='InitializedMode8, HpValid0, Hero0..74, Kind0/1, actual pressed priority. Guard only canonical ZeldaIIrow8; row47 reachability is not enlarged.',
        funding='ExistingInput356B + exact11B/6B veneers only. Retarget exact3B navigation/picture privatecallers. Compact family clamp and Kind0/1 dispatch; relocatedStop/Done; sharedreset; existingHpValid0 storeomission. AdjacentA2A2/B575 literal.',
        API='CPX#8 equality supplies C1 through the native FarCall to A14:A3E5 A16. It returns Cclear authenticatedZelda-ready/Csetfailure, preservingA/X/Y and allotherflags. Cset branches to existingStop semantics beforePlaying1.',
        pending=['Full original/candidate caller returns and success/failure publication controls.',
                 'Actual newAPI16 status implementation, cold/readback faults, ISR and native playback.'])


apply = Asm.apply


def _run(image, banks, hero, kind, pressed=128, *, api_control=None, fault=None):
    import component_madeline_bgm_route_1226 as Route
    import qualify_jukebox_interrupts_1226 as Native
    class Bus(Native.Bus):
        def __getitem__(self, at):
            value = super().__getitem__(at)
            if at == 0x2007:
                self.PPU_reads += 1
                if self.PPU_reads == fault:
                    self.injected = True
                    return value ^ 1
            return value
    m = Bus(image)
    m.PPU_reads, m.injected = 0, False
    for index,data in enumerate(banks,4):
        m.ram[index][:] = data
    m.maps[1],m[0x145] = 0x8e,0x8e
    for at,value in ((0x7307,8),(0x771,0),(0x139,255),(0x73c9,hero),
                     (0x73ca,kind),(0x73cb,0),(0x7308,pressed),
                     (0x2ff,hero),(0x2fb,0),(0x7382,0),(0x7c4,0xa5),(0x16a,91)):
        m[at] = value
    m.clear()
    events, active = [], None
    def watch(c):
        nonlocal active
        if active and (c.pc,c.sp) == active['return']:
            saved = active['AXYP']
            assert (c.a,c.x,c.y,c.p & 0xce) == (saved[0],saved[1],saved[2],saved[3] & 0xce)
            active['carry_return'] = c.p & 1
            active = None
        if c.memory.maps[1] == 0x8e and c.pc == 0xa3e5 and c.a == 16:
            assert c.p & 1, ('CPX equality must survive actual native FarCall to LoadPHP',
                            hero,kind,pressed,c.x,c.p,len(events))
            assert m[0x73cc] == m[0x73cd] == m[0x7382] == m[0x73c5] == 0
            assert c.x == hero, 'Literal RawID leaf preserves HeroX before variant arming'
            ret = (m[0x101+c.sp] | m[0x102+c.sp]<<8) + 1
            event = dict(write_index=len(m.writes),SP=c.sp,AXYP=[c.a,c.x,c.y,c.p],
                         header_before=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
                         **{'return':(ret,c.sp+2)})
            events.append(event)
            if api_control is None:
                active = event
            else:
                # Explicit semantic ABI control, never called a cold proof.
                if api_control:
                    m.ram[4][0x1ff2] = 0
                c.p = (c.p & ~1) | api_control
                c.pc = (c.stPopWord()+1)&65535
                c.processorCycles += 6
                event['carry_return'] = api_control
    c,result = Route._run(m,watch=watch)
    assert active is None
    publications = [i for i,(_,at,value) in enumerate(m.writes) if at == 0x73cc and value == 1]
    if events:
        assert len(events) == 1 and hero == 8 and pressed == 128
        failed = events[0]['carry_return']
        assert not publications if failed else publications and publications[0] > events[0]['write_index']
    return m,c,dict(result,API16=events,Playing1_publications=len(publications),
                    PPU_reads=m.PPU_reads,fault_injected=m.injected)


def qualify(raw, *, cases=None):
    """Real complete old/new Input returns; only new A16 ABI is controlled."""
    import component_madeline_bgm_route_1226 as Route
    import qualify_jukebox_interrupts_1226 as Native
    from study_cf_main_hot_lag_1214 import boot_banks
    before_source = H(Path(__file__).read_bytes())
    records,info = plan(raw)
    image = apply(raw,records)
    boot,boot_receipt = boot_banks(raw)
    prepared = {None:boot}
    def banks_for(hero,kind):
        prefix,_ = Route._prefix(raw,{0x73c9:hero,0x73ca:kind,0x7308:128})
        tag = prefix.a if prefix.pc == Route.LOAD else None
        if tag not in prepared:
            m = Route._seed(raw,boot,0,0)
            Route._run(m,pc=Route.LOAD,a=tag)
            prepared[tag] = tuple(map(bytes,m.ram[4:]))
        return prepared[tag]
    if cases is None:
        cases = [(h,k,128) for h in range(75) for k in (0,1)]
        cases += [(h,k,p) for h in (0,8) for k in (0,1) for p in range(256)]
    digest,calls,count = sha256(),0,0
    for hero,kind,pressed in cases:
        banks = banks_for(hero,kind)
        pair = []
        for code in (raw,image):
            m,c,result = _run(code,banks,hero,kind,pressed,api_control=0)
            pair.append((Native.regs(c),Route._snapshot(m,c.sp),tuple(m.IO),result))
        assert pair[0][:2] == pair[1][:2], ('Full Input return',hero,kind,pressed,
            pair[0][0],pair[1][0],
            [(i,next(((n,a,b) for n,(a,b) in enumerate(zip(x,y)) if a != b),None))
             for i,(x,y) in enumerate(zip(pair[0][1],pair[1][1])) if x != y])
        if hero != 8 or pressed != 128:
            assert pair[0][2] == pair[1][2], ('Non-Zelda ordered IO',hero,kind,pressed)
        expected = int(hero == 8 and pressed == 128)
        assert len(pair[1][3]['API16']) == expected
        calls += expected
        digest.update(bytes((hero,kind,pressed,*pair[1][0][:5])))
        count += 1
    assert H(Path(__file__).read_bytes()) == before_source
    return dict(passed=True,source_only=True,Mesen=False,files_written=0,installed=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=before_source,
        exact_inverse=True,full_return_cases=count,case_SHA256=digest.hexdigest(),
        expected_API16_calls=calls,bootstrap=boot_receipt,
        exact_AXYP_SP_live_RAM_maps_SMC=True,non_Zelda_ordered_IO_exact=True,
        API16_abstract_status_control=True,actual_cold_API_qualified=False,
        scope='Complete actual A14 Browser/A99 Input/Reset/variant/Cue/Queue and prepared real immutable score packets. Only the new A16 return is an explicitly stubbed ready ABI; native FarCall/argument/C1 entry transport executes. Actual cold/status/failure controls are separate.',placement=info)


def qualify_api(raw, fixture):
    """Root's actual Load16/cold/readback failure integration; no callbacks."""
    import qualify_deferred_music_boot_1226 as Reset
    import qualify_jukebox_interrupts_1226 as Native
    records,info = plan(fixture)
    image = apply(fixture,records)
    ready,bootstrap = Reset.execute(image)
    banks = tuple(map(bytes,ready.ram[4:]))
    assert banks[0][0x1ff0:0x1ff4] == bytes.fromhex('00590b80')
    cases = []
    for kind in (0,1):
        for fault in (None,2,131,260,520,1025,1538,2064):
            m,c,result = _run(image,banks,8,kind,fault=fault)
            event = result['API16'][0]
            assert event['carry_return'] == int(fault is not None)
            assert m[0x73cc] == int(fault is None) and m[0x7307] == 8
            if fault is None:
                assert m.ram[4][0x1ff0:0x1ff4] == bytes.fromhex('00590b82')
            else:
                assert result['fault_injected'] and not result['Playing1_publications']
                assert m.ram[4][0x1ff1:0x1ff3] != bytes.fromhex('590b')
                assert m[0x73c5] == 0
                class StoppedCPU(Native.CPU):
                    def step(self):
                        if self.pc in (0xc43d,0xac8f) and self.memory.maps[(self.pc-0x8000)//8192] == 4:
                            raise AssertionError(('Unready owner after failed ensure',hex(self.pc)))
                        return super().step()
                n = StoppedCPU(memory=m,pc=0x5b00)
                n.p,n.sp = 0x31,0xd7
                n.nmi()
                result['actual_stopped_NMI'] = Native.until(n,(0x5b00,0xd7))
                assert m[0x73cc] == 0 and m[0x7307] == 8
            cases.append(dict(kind=kind,fault=fault,header=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),**result))
    return dict(passed=True,source_only=True,Mesen=False,files_written=0,installed=False,
        actual_parent_SHA256=H(raw),fixture_SHA256=H(fixture),candidate_SHA256=H(image),
        actual_Load16_C1_entry_and_carry_returns=True,cold_success_cases=2,
        readback_fault_cases=14,Playing1_only_after_authenticated_success=True,
        failure_remains_stopped_Menu8=True,actual_stopped_NMI_rejects_unready_owner=True,
        bootstrap=bootstrap,cases=cases,placement=info)
