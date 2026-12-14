"""Relocatable Dragon Power gameplay music host; CPU qualification only.

component(origin, bindings) assembles entirely in memory.  No placement grant,
mapper transaction, shared queue consumer, mixer replacement or ROM writer is
implied.  The caller owns acquisition/retirement and calls Frame once per real
NMI.  Frame takes A=SMB area mask, X=SMB event mask, Y=bit0 pause/bit1 Star.
Those are caller snapshots, never a read of Main's unfinished DpCues vector.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
from verify_native_relocation import NesMPU

H = lambda value: sha256(value).hexdigest()
SOURCE = Path('C:/NES/Dragon Power (USA).nes')
SOURCE_SHA = 'e52cc421c726181a35f0cc9e8969a8aad50abd17bdc7eea59dc065990a576147'
NATIVE = ROOT / 'src/dragon_power_audio_native.inc'
NATIVE_SHA = '9f231464ccfd7822b12178bf230f77a1caae8444388650193fa2b8aef38231ce'
CHECKPOINT = ROOT / 'docs/qa/checkpoints/2026-10-28/dragon-power-authentic-audio/component.bin'
FIELDS = dict(SelectedCharacter=0x6002, RgAudioRam=0x6f3d,
              RgAudioCpuZp=0x71dd, RgAudioCharacter=0x727d,
              GuestNativeApu=0x7282, GuestNativeDirty=0x72aa,
              GuestNativeStatusSTA=0xeceb, GuestNativeStoreSTA00Y=0xec14,
              GuestNativeStoreSTA01Y=0xec33, GuestNativeStoreSTA02Y=0xec49,
              GuestNativeStoreSTA03Y=0xec68)
NAMES = ('ground', 'water', 'underground', 'castle', 'sky_bonus', 'pipe_intro',
         'star', 'death', 'game_over', 'victory', 'castle_clear', 'hurry',
         'pause', 'silence', 'return_to_area')
GROUPS = ((4, 5, 6), (13, 14, 15), (24, 25, 26), (36, 37, 38),
          (7, 8), (0, 1, 2, 3), (0, 1, 2, 3), (29, 30, 31, 32),
          (29, 30, 31, 32), (9, 10, 11, 12), (9, 10, 11, 12),
          (100, 101), (97,), ())
AREA_MAP = (0, 1, 2, 3, 4, 5, 6, 13)
EVENT_MAP = (7, 8, 9, 10, 8, 10, 11, 13)

HOST = '''
GkArea=RgAudioRam+137
GkMode=RgAudioRam+138
GkPause=RgAudioRam+139
GkInputArea=RgAudioRam+140
GkInputEvent=RgAudioRam+141
GkInputFlags=RgAudioRam+142
GkGroup=RgAudioRam+143
GkCursor=RgAudioRam+144
GkEnd=RgAudioRam+145
GkRequest=RgAudioRam+146
GkLastCue=RgAudioRam+147
.segment "DRAGON_POWER_AUDIO"
DpAudioStore08:
 sta GuestNativeApu+8
 php
 inc GuestNativeDirty+8
 plp
 rts
GkBorrow:
 ldx #4
GkBorrowLoop:
 lda $12,x
 sta RgAudioCpuZp,x
 lda DpAudioState+132,x
 sta $12,x
 dex
 bpl GkBorrowLoop
 rts
GkRelease:
 ldx #4
GkReleaseLoop:
 lda $12,x
 sta DpAudioState+132,x
 lda RgAudioCpuZp,x
 sta $12,x
 dex
 bpl GkReleaseLoop
 rts
GkResetCore:
 lda #0
 ldx #131
GkResetLoop:
 sta DpAudioState,x
 dex
 cpx #$ff
 bne GkResetLoop
 lda #$ff
 sta DpAudioState
 sta DpAudioState+20
 sta DpAudioState+40
 sta DpAudioState+60
 sta DpAudioState+80
 sta DpAudioState+100
 lda #0
 jsr GuestNativeStatusSTA
 ldx #4
GkResetZp:
 sta $12,x
 dex
 bpl GkResetZp
 rts
GkApply:
 cmp #14
 bne GkApplyResolved
 lda GkArea
GkApplyResolved:
 sta GkGroup
 sta GkLastCue
 cmp #5
 bcs GkApplyNotArea
 sta GkArea
 lda #0
 sta GkMode
GkApplyNotArea:
 lda GkGroup
 cmp #11
 beq GkApplyOverlay
 jsr GkResetCore
 lda GkGroup
 cmp #6
 bne GkApplyNotStar
 lda #1
 sta GkMode
 bne GkApplyOverlay
GkApplyNotStar:
 cmp #5
 bcc GkApplyOverlay
 lda #2
 ldx GkGroup
 cpx #13
 bne GkApplySetMode
 lda #3
GkApplySetMode:
 sta GkMode
GkApplyOverlay:
 ldx GkGroup
 lda GkStarts,x
 sta GkCursor
 lda GkEnds,x
 sta GkEnd
GkApplyLoop:
 ldy GkCursor
 cpy GkEnd
 beq GkApplyDone
 lda GkRequests,y
 jsr DpAN98A8
 inc GkCursor
 bne GkApplyLoop
GkApplyDone:
 rts
GkLowestBit:
 ldy #0
GkLowestLoop:
 lsr a
 bcs GkLowestDone
 iny
 bne GkLowestLoop
GkLowestDone:
 rts
GkMusicInit:
 SAVE
 lda SelectedCharacter
 cmp #24
 bne GkInitDone
 lda #0
 ldx #147
GkInitClear:
 sta RgAudioRam,x
 dex
 cpx #$ff
 bne GkInitClear
 jsr GkBorrow
 lda #0
 jsr GkApply
 jsr GkRelease
 lda #24
 sta RgAudioCharacter
GkInitDone:
 jmp GkReturn
GkMusicCue:
 SAVE
 ADMIT
 tsx
 lda $0103,x
 cmp #15
 bcs GkCueDone
 sta GkRequest
 jsr GkBorrow
 lda GkRequest
 jsr GkApply
 jsr GkRelease
GkCueDone:
 jmp GkReturn
GkMusicEffect:
 SAVE
 ADMIT
 tsx
 lda $0103,x
 cmp #109
 bcs GkEffectDone
 cmp #33
 bcc GkEffectValid
 cmp #36
 bcc GkEffectDone
 cmp #39
 bcc GkEffectValid
 cmp #45
 bcc GkEffectDone
GkEffectValid:
 sta GkRequest
 jsr GkBorrow
 lda GkRequest
 jsr DpAN98A8
 jsr GkRelease
GkEffectDone:
 jmp GkReturn
GkMusicTick:
 SAVE
 ADMIT
 jsr GkBorrow
 jsr DpAN8F68
 jsr GkRelease
 jmp GkReturn
GkMusicFrame:
 SAVE
 ADMIT
 tsx
 lda $0103,x
 sta GkInputArea
 lda $0102,x
 sta GkInputEvent
 lda $0101,x
 sta GkInputFlags
 jsr GkBorrow
 lda GkInputFlags
 and #1
 beq GkFrameUnpaused
 lda GkPause
 bne GkFramePlay
 lda #12
 jsr GkApply
 lda #1
 sta GkPause
 jmp GkFramePlay
GkFrameUnpaused:
 lda GkPause
 beq GkFrameArea
 lda #0
 sta GkPause
 lda GkArea
 jsr GkApply
GkFrameArea:
 lda GkInputArea
 beq GkFrameStar
 jsr GkLowestBit
 lda GkAreaMap,y
 sta GkRequest
 cmp #5
 bcs GkFrameAreaQueued
 sta GkArea
GkFrameAreaQueued:
 lda GkInputEvent
 bne GkFrameStar
 lda GkRequest
 jsr GkApply
GkFrameStar:
 lda GkMode
 cmp #2
 bcs GkFrameEvent
 lda GkInputFlags
 and #2
 beq GkFrameNoStar
 lda GkMode
 cmp #1
 beq GkFrameEvent
 lda #6
 jsr GkApply
 jmp GkFrameEvent
GkFrameNoStar:
 lda GkMode
 cmp #1
 bne GkFrameEvent
 lda GkArea
 jsr GkApply
GkFrameEvent:
 lda GkInputEvent
 beq GkFramePlay
 jsr GkLowestBit
 lda GkEventMap,y
 jsr GkApply
GkFramePlay:
 jsr DpAN8F68
 jsr GkRelease
 jmp GkReturn
GkReturn:
 pla
 tay
 pla
 tax
 pla
 plp
 rts
'''


def component(origin=0xc800, bindings=None):
    """No disk output. Bind writer addresses from the current owner's symbols."""
    fields = dict(FIELDS)
    if bindings:
        assert set(bindings) <= set(fields)
        fields.update(bindings)
    raw = NATIVE.read_bytes()
    assert H(raw) == NATIVE_SHA
    core = '\n'.join(line for line in raw.decode().splitlines()
                     if not line.startswith(('.pushseg', '.popseg', '.export')))
    header = '\n'.join('%s=$%04x' % row for row in fields.items()) + '\nDpAudioState=RgAudioRam\n'
    save = ' php\n pha\n txa\n pha\n tya\n pha'
    admit = (' lda SelectedCharacter\n cmp #24\n bne GkForeign%d\n'
             ' lda RgAudioCharacter\n cmp #24\n beq GkAdmitted%d\n'
             'GkForeign%d:\n jmp GkReturn\nGkAdmitted%d:')
    host = HOST.replace(' SAVE', save)
    for index in range(host.count(' ADMIT')):
        host = host.replace(' ADMIT', admit % (index, index, index, index), 1)
    starts = []; ends = []; requests = []
    for group in GROUPS:
        starts.append(len(requests)); requests.extend(group); ends.append(len(requests))
    tables = '\n'.join(name + ':\n .byte ' + ','.join(map(str, values))
                       for name, values in [('GkStarts', starts), ('GkEnds', ends),
                                            ('GkRequests', requests), ('GkAreaMap', AREA_MAP),
                                            ('GkEventMap', EVENT_MAP)]) + '\n'
    source = header + core + '\n' + host + tables + 'GkMusicEnd:\n'
    for _ in range(32):
        try:
            result = assemble(source, {'DRAGON_POWER_AUDIO': (origin, 8192)})
            break
        except AssertionError as error:
            detail = error.args[0] if len(error.args) == 1 else None
            if not isinstance(detail, tuple) or len(detail) != 2 or not isinstance(detail[0], dict):
                raise
            row, delta = detail
            inverse = dict(BCC='bcs', BCS='bcc', BEQ='bne', BNE='beq', BMI='bpl', BPL='bmi', BVC='bvs', BVS='bvc')
            assert row.get('op') in inverse, detail
            lines = source.splitlines(); label = 'GkLong%d' % row['line']
            lines[row['line'] - 1] = '%s %s\n jmp %s\n%s:' % (inverse[row['op']], label, row['operand'], label)
            source = '\n'.join(lines) + '\n'
    else:
        raise AssertionError('Branch relaxation bound')
    result.update(origin=origin, bindings=fields, source=source,
                  state_bytes=148, cpu_zp_bytes=5, groups=dict(zip(NAMES, GROUPS)))
    return result


class Memory(list):
    def __init__(self, program=None):
        super().__init__([0] * 65536)
        self.program = program; self.events = []; self.pc = 0
        if program:
            data = program['images']['DRAGON_POWER_AUDIO']; origin = program['origin']
            list.__setitem__(self, slice(origin, origin + len(data)), data)
            list.__setitem__(self, program['bindings']['SelectedCharacter'], 24)
            for at in range(0x12, 0x17):
                list.__setitem__(self, at, (at * 19 + 7) & 255)
        else:
            raw = SOURCE.read_bytes(); assert H(raw) == SOURCE_SHA
            list.__setitem__(self, slice(0x8000, 0x10000), raw[16 + 3 * 32768:16 + 4 * 32768])

    def __setitem__(self, at, value):
        assert isinstance(at, int)
        value &= 255
        if self.program:
            f = self.program['bindings']
            if at == f['GuestNativeApu'] + 8:
                self.events.append((0x4008, value))
            assert (0x100 <= at < 0x200 or 0x12 <= at < 0x17
                    or f['RgAudioRam'] <= at < f['RgAudioRam'] + 148
                    or f['RgAudioCpuZp'] <= at < f['RgAudioCpuZp'] + 5
                    or at == f['RgAudioCharacter']
                    or f['GuestNativeApu'] <= at < f['GuestNativeApu'] + 16
                    or f['GuestNativeDirty'] <= at < f['GuestNativeDirty'] + 16), ('Unowned write', hex(self.pc), hex(at))
        elif 0x4000 <= at <= 0x4017:
            self.events.append((at, value))
        else:
            assert 0x100 <= at < 0x200 or 0x12 <= at < 0x17 or 0x688 <= at < 0x700 or 0x3f0 <= at < 0x3fc, ('Unowned original write', hex(self.pc), hex(at))
        list.__setitem__(self, at, value)


def call(memory, entry, a=0, x=0xa7, y=0x59, p=0xed, public=False):
    cpu = NesMPU(memory=memory, pc=entry)
    cpu.a=a; cpu.x=x; cpu.y=y; cpu.p=p; cpu.sp=0xfd
    before_zp = bytes(memory[0x12:0x17])
    list.__setitem__(memory, 0x1fe, 0xff); list.__setitem__(memory, 0x1ff, 0x7e)
    memory.events = []
    callbacks = {}
    if memory.program:
        f = memory.program['bindings']
        callbacks = {f['GuestNativeStatusSTA']: (0x4015, False)}
        callbacks.update({f['GuestNativeStoreSTA%02dY' % i]: (0x4000 + i, True) for i in range(4)})
    for _ in range(40000):
        if cpu.pc == 0x7f00:
            break
        memory.pc = cpu.pc
        if cpu.pc in callbacks:
            address, indexed = callbacks[cpu.pc]
            memory.events.append((address + (cpu.y if indexed else 0), cpu.a))
            cpu.pc = cpu.stPopWord() + 1
            cpu.processorCycles += 6
        else:
            assert memory[cpu.pc] != 0, ('BRK', hex(cpu.pc))
            cpu.step()
    else:
        raise AssertionError(('CPU call bound', hex(cpu.pc)))
    assert cpu.sp == 0xff
    if public:
        assert (cpu.a, cpu.x, cpu.y, cpu.p & 0xcf) == (a, x, y, p & 0xcf), ('Public AXYP', hex(entry), cpu.a, cpu.x, cpu.y, cpu.p)
        assert bytes(memory[0x12:0x17]) == before_zp
    return cpu.processorCycles, tuple(memory.events)


def source_reset(memory):
    for at in tuple(range(0x688, 0x700)) + tuple(range(0x3f0, 0x3fc)) + tuple(range(0x12, 0x17)):
        list.__setitem__(memory, at, 0)
    for index in range(6):
        list.__setitem__(memory, 0x688 + 20 * index, 255)


def projection(memory):
    if not memory.program:
        return bytes(memory[0x688:0x700] + memory[0x3f0:0x3fc] + memory[0x12:0x17])
    base = memory.program['bindings']['RgAudioRam']
    state = bytearray(memory[base:base + 137])
    pairs = [2 + 20 * i for i in range(6)] + [132, 134]
    for at in pairs:
        target = state[at] | state[at + 1] << 8
        if memory.program['origin'] <= target < memory.program['origin'] + 0xf22:
            target = target - memory.program['origin'] + 0x8040
            state[at:at + 2] = target.to_bytes(2, 'little')
    return bytes(state)


def qualify(program, ticks=16384):
    symbols = program['symbols']; base = program['bindings']['RgAudioRam']
    rows = []; total_ticks = 0
    for cue, group in enumerate(GROUPS):
        if cue == 11:
            continue  # Hurry is verified as an overlay below.
        source, port = Memory(), Memory(program)
        source_reset(source)
        call(port, symbols['GkMusicInit'], public=True)
        call(port, symbols['GkMusicCue'], a=cue, public=True)
        for request in group:
            call(source, 0x98a8, a=request)
        # Request pointer arithmetic matches even before the first tick.
        assert projection(source)[:132] == projection(port)[:132], ('Request state', cue)
        seen = {}; digest = sha256(); stores = 0; pitches = set(); cycle = None; end = None
        for frame in range(ticks):
            _, original = call(source, 0x8f68)
            _, adapted = call(port, symbols['GkMusicTick'], public=True)
            assert original == adapted, ('Ordered APU requests', cue, frame)
            assert projection(source) == projection(port), ('Source state', cue, frame)
            digest.update(bytes(value for pair in adapted for value in ((pair[0] - 0x4000), pair[1])))
            stores += len(adapted)
            pitches.update((address, value) for address, value in adapted if address in (0x4002, 0x4006, 0x400a, 0x400e))
            state = projection(source)
            if all(state[20 * i] == 255 for i in range(6)):
                end = frame + 1; break
            if state in seen:
                cycle = [seen[state], frame + 1 - seen[state]]; break
            seen[state] = frame + 1
        total_ticks += frame + 1
        if group:
            assert stores and pitches, ('No pitched playback', NAMES[cue], stores, pitches)
        rows.append(dict(cue=NAMES[cue], requests=list(group), ticks=frame + 1,
                         ordered_stores=stores, pitch_pairs=len(pitches),
                         ordered_SHA256=digest.hexdigest(), completed_at=end, exact_state_cycle=cycle))
    # The low-health/time warning augments live area state, without a reset.
    source, port = Memory(), Memory(program); source_reset(source)
    call(port, symbols['GkMusicInit'], public=True)
    for request in GROUPS[0]: call(source, 0x98a8, a=request)
    for frame in range(256):
        if frame == 64:
            for request in GROUPS[11]: call(source, 0x98a8, a=request)
            call(port, symbols['GkMusicCue'], a=11, public=True)
        _, expected = call(source, 0x8f68)
        _, actual = call(port, symbols['GkMusicTick'], public=True)
        assert expected == actual and projection(source) == projection(port), ('Hurry overlay', frame)
    # Queue priorities, Star return, original pause cue and explicit silence.
    call(port, symbols['GkMusicFrame'], a=2, x=0, y=0, public=True)
    assert port[base + 137] == 1 and port[base + 147] == 1
    call(port, symbols['GkMusicFrame'], a=0, x=0, y=2, public=True)
    assert port[base + 138] == 1 and port[base + 147] == 6
    call(port, symbols['GkMusicFrame'], a=0, x=0, y=0, public=True)
    assert port[base + 138] == 0 and port[base + 147] == 1
    call(port, symbols['GkMusicFrame'], a=0, x=0, y=1, public=True)
    assert port[base + 139] == 1 and port[base + 147] == 12
    call(port, symbols['GkMusicFrame'], a=0, x=0, y=0, public=True)
    assert port[base + 139] == 0 and port[base + 147] == 1
    call(port, symbols['GkMusicFrame'], a=8, x=1, y=0, public=True)
    assert port[base + 137] == 3 and port[base + 147] == 7
    call(port, symbols['GkMusicFrame'], a=0, x=128, y=0, public=True)
    assert port[base + 138] == 3
    call(port, symbols['GkMusicCue'], a=14, public=True)
    assert port[base + 147] == 3
    for mask in (1 << i for i in range(8)):
        call(port, symbols['GkMusicFrame'], a=mask, x=0, y=2 if mask == 64 else 0, public=True)
        assert port[base + 147] == AREA_MAP[mask.bit_length() - 1]
    for mask in (1 << i for i in range(8)):
        call(port, symbols['GkMusicFrame'], a=0, x=mask, y=0, public=True)
        assert port[base + 147] == EVENT_MAP[mask.bit_length() - 1]
    invalid = [i for i in range(256) if i >= 109 or 33 <= i < 36 or 39 <= i < 45]
    for request in invalid:
        before = bytes(port[base:base + 148])
        call(port, symbols['GkMusicEffect'], a=request, public=True)
        assert bytes(port[base:base + 148]) == before and not port.events
    # The real movement component produces descriptors, not SMB effect bits.
    # Cover the complete admitted API, including valid hexadecimal effect33.
    valid_ticks = 0
    for request in range(109):
        if request in invalid:
            continue
        source, effect_port = Memory(), Memory(program); source_reset(source)
        call(effect_port, symbols['GkMusicInit'], public=True)
        for member in GROUPS[0]: call(source, 0x98a8, a=member)
        call(source, 0x98a8, a=request)
        call(effect_port, symbols['GkMusicEffect'], a=request, public=True)
        for frame in range(64):
            _, expected = call(source, 0x8f68)
            _, actual = call(effect_port, symbols['GkMusicTick'], public=True)
            assert expected == actual and projection(source) == projection(effect_port), ('Valid effect', request, frame)
            valid_ticks += 1
    # Foreign admission must happen before any private-owner access or writes.
    list.__setitem__(port, program['bindings']['SelectedCharacter'], 0)
    before = bytes(port)
    for name in ('GkMusicInit', 'GkMusicCue', 'GkMusicEffect', 'GkMusicTick', 'GkMusicFrame'):
        call(port, symbols[name], a=255, public=True)
        assert bytes(port[:0x100] + port[0x200:]) == before[:0x100] + before[0x200:]
        assert not port.events
    return dict(passed=True, playback=rows, paired_ticks=total_ticks + 256 + valid_ticks,
                exact_original_ordered_APU_and_137B_state=True,
                public_AXYP_SP_and_foreground_ZP_preserved=True,
                hurry_overlay_256_ticks=True, queue_lifecycle_checks=True,
                valid_effect_requests=100, valid_effect_paired_ticks=valid_ticks,
                invalid_effect_requests_refused=len(invalid), foreign_entry_checks=5)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--ticks', type=int, default=16384)
    args = parser.parse_args(); assert 64 <= args.ticks <= 16384
    output = args.output.resolve(); assert output.is_relative_to((ROOT / 'build').resolve())
    output.mkdir(parents=True, exist_ok=True)
    p = component(); historical = component(0xa980)
    frozen = CHECKPOINT.read_bytes()
    assert H(frozen) == 'db62010cff2f70ab534ec1fbdb484192bd7b80f90f001eb6dbe6db791258543b'
    assert historical['images']['DRAGON_POWER_AUDIO'][:5152] == frozen[:5152]
    result = qualify(p, args.ticks)
    moved = component(0xa000, dict(RgAudioRam=0x7400, RgAudioCpuZp=0x7600, RgAudioCharacter=0x7610,
                                 GuestNativeStatusSTA=0xef00, GuestNativeStoreSTA00Y=0xef10,
                                 GuestNativeStoreSTA01Y=0xef20, GuestNativeStoreSTA02Y=0xef30,
                                 GuestNativeStoreSTA03Y=0xef40))
    relocation = qualify(moved, 64)
    image = p['images']['DRAGON_POWER_AUDIO']
    receipt = dict(status='PASS_RELOCATABLE_CPU_ONLY_GOKU_GAMEPLAY_MUSIC_HOST',
                   source_SHA256=SOURCE_SHA, native_source_SHA256=NATIVE_SHA,
                   complete_5152B_native_prefix_matches_checkpoint=True,
                   bytes=len(image), SHA256=H(image), logical_origin=p['origin'],
                   state_bytes=148, existing_driver_state_bytes=137, host_tail_bytes=11,
                   exclusive_existing_cpu_zp_bytes=5,
                   exports={k: v for k, v in p['symbols'].items() if k.startswith('GkMusic')},
                   source_bindings=p['bindings'], qualification=result,
                   alternate_origin_and_RAM_relocation=relocation,
                   constraints=['No current ROM placement grant or native qualification.',
                                'Previous music/DMC owner release and shared images remain caller-owned.',
                                'Explicit Init on every acquisition; GuestAudioCharacter commit last.',
                                'Preserve real A/C mapper hardware and shadow state around caller farcall.',
                                'Frame once per real outer NMI, after Begin and before Finish; no recursive Music Test tick.',
                                'Pass committed area/event snapshots; never read unfinished DpCues from NMI.',
                                'SMB world effects and owner transitions need composed/native qualification.',
                                'Star reuses startup; water/castle/sky/clear/hurry roles are documented adaptations.',
                                'No Mesen, Downloads install, Drive update, source push or release.'])
    (output / 'component.bin').write_bytes(image)
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(dict(passed=True, bytes=len(image), paired_ticks=result['paired_ticks'],
                          relocation_paired_ticks=relocation['paired_ticks'], output=str(output))))


if __name__ == '__main__':
    main()
