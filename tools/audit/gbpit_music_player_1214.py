"""Compile independent GB Pit voice loops for the installed NES writer ABI."""
from pathlib import Path
import re
from collections import Counter
from py65.devices.mpu6502 import MPU
import compose_mini_music_1214 as M
import component_mini_audio_1214 as A
from component_direct_music_1214 import assemble

READER = '''
.segment "PLAYER"
Ptr=$00
Notes=$df00
Instruments=$df04
Parameters=$df08
CursorLo=$df40
CursorHi=$df44
WaitLo=$df48
WaitHi=$df4c
BaseLo=$df50
BaseHi=$df54
MarkLo=$df58
MarkHi=$df5c
Count0=$df60
Count1=$df64
Opcode=$df68
Argument=$df69
Tempo=$df6a
Play:
 txa
 asl a
 asl a
 tay
 ldx #0
Setup:
 lda HeaderLo,y
 sta CursorLo,x
 sta BaseLo,x
 sta MarkLo,x
 lda HeaderHi,y
 sta CursorHi,x
 sta BaseHi,x
 sta MarkHi,x
 lda HeaderTempo,y
 sta Tempo,x
 lda #0
 sta WaitLo,x
 sta WaitHi,x
 sta Count0,x
 sta Count1,x
 iny
 inx
 cpx #4
 bne Setup
 rts
Tick:
 ldx #0
Voice:
 lda #90
 sta Notes,x
 lda #0
 sta Instruments,x
 sta Parameters,x
 lda WaitLo,x
 ora WaitHi,x
 beq Read
 jsr Decrement
 jmp NextVoice
Read:
 lda CursorLo,x
 sta Ptr
 lda CursorHi,x
 sta Ptr+1
 ldy #0
 lda (Ptr),y
 sta Opcode
 iny
 lda (Ptr),y
 sta Argument
 lda Ptr
 clc
 adc #2
 sta CursorLo,x
 lda Ptr+1
 adc #0
 sta CursorHi,x
 lda Opcode
 cmp #$a0
 bcc Note
 cmp #$a7
 beq Duration
 cmp #$af
 bne NotTempo
 lda Argument
 and #15
 clc
 adc #1
 sta Tempo,x
 jmp Read
NotTempo:
 cmp #$c0
 bcc Loop
 cmp #$fd
 bne End
 lda CursorLo,x
 sta MarkLo,x
 lda CursorHi,x
 sta MarkHi,x
 jmp Read
End:
 lda Ptr
 sta CursorLo,x
 lda Ptr+1
 sta CursorHi,x
 lda #90
 sta Notes,x
 lda #14
 sta Instruments,x
 lda #$ff
 sta WaitLo,x
 sta WaitHi,x
 jmp NextVoice
Loop:
 and #15
 beq Jump
 pha
 lda Argument
 beq Counter0
 dec Count1,x
 beq NoRepeat
 bpl SetJump
 pla
 sta Count1,x
 jmp Jump
Counter0:
 dec Count0,x
 beq NoRepeat
 bpl SetJump
 pla
 sta Count0,x
 jmp Jump
NoRepeat:
 pla
 jmp Read
SetJump:
 pla
Jump:
 lda Argument
 bne Absolute
 lda MarkLo,x
 sta CursorLo,x
 lda MarkHi,x
 sta CursorHi,x
 jmp Read
Absolute:
 asl a
 sta Ptr
 lda #0
 rol a
 sta Ptr+1
 lda BaseLo,x
 clc
 adc Ptr
 sta CursorLo,x
 lda BaseHi,x
 adc Ptr+1
 sta CursorHi,x
 jmp Read
Note:
 cpx #3
 beq Noise
 and #15
 cmp #12
 bcs Rest
 lda Opcode
 lsr a
 lsr a
 lsr a
 lsr a
 tay
 lda Octaves,y
 clc
 adc Opcode
 sec
 sbc HighNibble,y
 sta Notes,x
 jmp Duration
Noise:
 lda Opcode
 cmp #31
 beq Rest
 and #15
 sta Notes,x
 jmp Duration
Rest:
 lda #90
 sta Notes,x
 lda #14
 sta Instruments,x
Duration:
 lda #0
 sta WaitLo,x
 sta WaitHi,x
 ldy Tempo,x
 lda Argument
 bne Multiply
 tya
 sta WaitHi,x
 jmp Counted
Multiply:
 lda WaitLo,x
 clc
 adc Argument
 sta WaitLo,x
 lda WaitHi,x
 adc #0
 sta WaitHi,x
 dey
 bne Multiply
Counted:
 jsr Decrement
NextVoice:
 inx
 cpx #4
 bne Voice
 sec
 rts
Decrement:
 lda WaitLo,x
 bne Low
 dec WaitHi,x
Low:
 dec WaitLo,x
 rts
Octaves: .byte 0,12,24,36,48,60,72,84,96,108
HighNibble: .byte 0,16,32,48,64,80,96,112,128,144
'''


def note(encoded, kind):
    if encoded == -1:
        return 90
    if kind == 3:
        # Noise is adapted to the installed NES noise-index convention.
        return encoded & 15
    value = (encoded >> 4) * 12 + (encoded & 15)
    assert value < 90
    return value


def compact(c, raw):
    first = c['pointer'] - 0x4000
    limit = (max(c['reads']) + 1 - c['pointer']) // 2
    keep = []
    for i in range(2, limit):
        op, arg = raw[first + 2 * i:first + 2 * i + 2]
        if op < 0xa0 or op in (0xa7, 0xaf) or 0xb0 <= op < 0xc0 or op in (0xfd, 0xff):
            keep.append((i, op, arg))
    assert keep
    indexes = [i for i, _, _ in keep]
    # Keep index zero reserved so a real branch to the first retained
    # command remains distinct from the source's zero-argument mark jump.
    result = bytearray((0xfd, 0))
    for _, op, arg in keep:
        if 0xb0 <= op < 0xc0 and arg:
            dest = 1 + next(n for n, i in enumerate(indexes) if i >= arg)
            assert 0 < dest <= 255, ('Unsupported zero index jump', c['id'], op, arg)
            arg = dest
        result.extend((op, arg))
    return bytes(result)


def adapter(tables):
    src = A.PLAYER.replace('$bf', '$df').replace('sta $4000,y', 'jsr $ec14')
    src = src.replace('sta $4003,y', 'jsr $a590').replace('sta $4002,y', 'jsr $a596')
    src = src.replace('sta $4015', 'jsr $a59c')
    helpers = '''.segment "WRITE"
 sta $7285,y
 jmp Mark3
 sta $7284,y
 jmp Mark2
Status:
 sta $72e5
 sta $72e6
 sta $4015
 rts
Mark3:
 lda #1
 sta $72ad,y
 rts
Mark2:
 lda #1
 sta $72ac,y
 rts
'''
    for suffix in sorted(set(re.findall(r'sta \$40([0-9a-f]{2})', src))):
        helpers += f'W{suffix}:\n sta ${0x7282 + int(suffix, 16):04x}\n inc ${0x72aa + int(suffix, 16):04x}\n rts\n'
    obj = assemble(helpers, {'WRITE': (0xa590, 128)})
    for label, address in obj['symbols'].items():
        if re.fullmatch('W[0-9a-f]{2}', label):
            src = src.replace('sta $40' + label[1:], f'jsr ${address:04x}')
    assert 'sta $40' not in src
    src = src[:src.index(' lda Instruments,x\n and #$f0')] + src[src.index('Set:\n lda Step,x'):]
    return src + A.instrument_tables(tables), bytes(obj['images']['WRITE'])


def compile_tracks(tracks, cues=None):
    cues = list(range(14)) if cues is None else cues
    assert len(cues) == 14 and all(0 <= c < len(tracks) for c in cues)
    fields = {k: [] for k in ('PulseGain', 'PulseLength', 'PulseDuty', 'PulseMod', 'WaveLength')}
    headers, data, tempos = [], [], []
    source = READER
    for index, t in enumerate(tracks):
        controls = [v[3] for c in t['channels'] if c['kind'] < 2 for v in c['events'] if v[1] != -1]
        gains = [v[0] & 15 for v in controls if v[0] & 15]
        duties = [(v[2] & 3) * 64 for v in controls]
        fields['PulseGain'].append(Counter(gains).most_common(1)[0][0] if gains else 12)
        fields['PulseLength'].append(4)
        fields['PulseDuty'].append(Counter(duties).most_common(1)[0][0] if duties else 128)
        fields['PulseMod'].append(0)
        fields['WaveLength'].append(0)
        channels = {c['kind']: c for c in t['channels']}
        for kind in range(4):
            label = f'T{index}V{kind}'
            headers.append(label)
            if kind not in channels:
                payload = bytes((255, 0))
                tempos.append(1)
            else:
                import gbpit_music_1214 as G
                payload = compact(channels[kind], G.bank())
                tempos.append(channels[kind]['initial_tempo'])
            data.append((label, payload))
    source += 'HeaderLo: .byte ' + ','.join('<' + p for p in headers) + '\n'
    source += 'HeaderHi: .byte ' + ','.join('>' + p for p in headers) + '\n'
    source += 'HeaderTempo: .byte ' + ','.join(map(str, tempos)) + '\n'
    for label, payload in data:
        source += label + ':\n'
        source += ' .byte ' + ','.join(map(str, payload)) + '\n'
    extension, helpers = adapter(fields)
    source += extension
    opposite = dict(BCC='BCS', BCS='BCC', BEQ='BNE', BNE='BEQ', BMI='BPL', BPL='BMI', BVC='BVS', BVS='BVC')
    for serial in range(32):
        try:
            obj = assemble(source, {'PLAYER': (0xc003, 0x1efd)})
            break
        except AssertionError as error:
            row = error.args[0]
            if not (isinstance(row, tuple) and isinstance(row[0], dict) and row[0].get('op') in opposite):
                raise
            branch = row[0]
            lines = source.splitlines()
            lines[branch['line'] - 1] = f' {opposite[branch["op"]].lower()} Relax{serial}\n jmp {branch["operand"]}\nRelax{serial}:'
            source = '\n'.join(lines) + '\n'
    else:
        raise AssertionError('Branch relaxation bound')
    code = bytes(obj['images']['PLAYER'])
    head = ''.join(f'{k}=${obj["symbols"][k]:04x}\n' for k in ('Init', 'Frame', 'Silence'))
    host = M.HOST[M.HOST.index(' lda $0777'):].split('Tracks:')[0]
    host = host.replace('lda #41', 'lda #6').replace('$6f37', '$df2b')
    host = head + '.segment "HOST"\n' + host + 'Tracks: .byte ' + ','.join(map(str, cues)) + '\n'
    entry = 0xc003 + len(code)
    add = assemble(host, {'HOST': (entry, 0xdf00 - entry)})
    image = (b'\x4c' + entry.to_bytes(2, 'little') + code + bytes(add['images']['HOST'])).ljust(8192, b'\0')
    assert len(image) == 8192
    return image, entry, helpers, obj


def qualify_reader(tracks, obj):
    memory = [0] * 65536
    data = obj['images']['PLAYER']
    memory[0xc003:0xc003 + len(data)] = data
    cpu = MPU(memory=memory)
    def call(name):
        cpu.pc = obj['symbols'][name]
        cpu.sp = 255
        cpu.stPushWord(0x5fff)
        start = cpu.processorCycles
        while cpu.pc != 0x6000:
            assert 0xc003 <= cpu.pc < 0xdf00 and cpu.processorCycles - start < 3000
            cpu.step()
        assert cpu.sp == 255
        return cpu.processorCycles - start
    result = []
    for i, t in enumerate(tracks):
        cpu.x = i
        call('Play')
        channels = {c['kind']: c for c in t['channels']}
        expected = {}
        length = max(c['end'] + (c['loop'][1] if c['loop'] else 256) for c in t['channels'])
        for kind in range(4):
            c = channels.get(kind)
            if c is None:
                expected[0, kind] = (90, 14)
                continue
            for time, pitch, _, _ in c['events']:
                value = note(pitch, kind)
                expected[time, kind] = (value, 14 if value == 90 else 0)
                if c['loop'] and time >= c['loop'][0]:
                    while time + c['loop'][1] < length:
                        time += c['loop'][1]
                        expected[time, kind] = (value, 14 if value == 90 else 0)
        peak = events = 0
        for frame in range(length):
            peak = max(peak, call('Tick'))
            for kind in range(4):
                want = expected.get((frame, kind), (90, 0))
                got = memory[0xdf00 + kind], memory[0xdf04 + kind]
                assert got == want, ('Reader note/timing', i, frame, kind, want, got)
                events += got != (90, 0)
        result.append(dict(track=i, frames=length, events=events, peak_cycles=peak))
        print('reader', i, length, events, peak, flush=True)
    return result


def qualify_host(image, entry, helpers, frames=768):
    """Exercise all cue selections through the installed helper interfaces."""
    from hashlib import sha256
    raw = M.ROM.read_bytes()
    assert raw[M.off(14, 0xa590):M.off(14, 0xa590) + len(helpers)] == helpers
    memory = [0] * 65536
    memory[0xc000:0xe000] = image
    for base, number in ((0xa000, 14), (0xe000, 110)):
        at = M.off(number, base)
        memory[base:base + 8192] = raw[at:at + 8192]
    cpu = MPU(memory=memory)
    def call():
        cpu.pc = entry
        cpu.sp = 0xd5
        before = cpu.processorCycles
        game = [17, 128, 255]
        memory[:3] = game
        while cpu.pc != 0x9a0c:
            assert cpu.processorCycles - before < 10000 and memory[cpu.pc], hex(cpu.pc)
            cpu.step()
        assert cpu.sp == 0xd5 and memory[:3] == game and cpu.a == 0xa6
        return cpu.processorCycles - before
    result = []
    for song in range(14):
        memory[0x101 + song // 7] = 1 << (song % 7)
        digest = sha256()
        pitches = set()
        peak = 0
        for frame in range(frames):
            peak = max(peak, call())
            digest.update(bytes(memory[0x7282:0x7292]))
            pitches.add(tuple(memory[0x7284:0x728f:4]))
            assert memory[0x727d] == 6 and memory[0xdf12] == song
        snapshot = memory[0xdf00:0xdf6e]
        memory[0x777] = 1
        call()
        assert snapshot == memory[0xdf00:0xdf6e]
        memory[0x777] = 0
        memory[0x102] = 128
        call()
        assert not any(memory[a] for a in (0x4015, 0x72e5, 0x72e6, 0xdf2b))
        result.append(dict(track=song, frames=frames, peak_cycles=peak,
                           pitch_tuples=len(pitches), shadow_hash=digest.hexdigest()))
    return dict(parent=sha256(raw).hexdigest(), rows=result, pause_and_stop=True,
                scope='6502 hosted original-note score with actual installed A14/E110 writer helpers. No native mapper or emulator playback.')
