"""Callable Zelda II buffered music component; in-memory CPU qualification.

component(bindings) returns one hypothetical 8 KiB A/C mirror, C000 code and
B000 score. Init takes an index into TRACKS; Tick advances one original call;
Stop submits status zero. The caller owns admission, lifecycle, cadence and
mapping. WRAM0 stays at $6000 throughout; private state uses RgAudioRam and
foreground scratch uses RgAudioCpuZp, as in the Goku overlay.

GuestNativeStatusSTA, GuestFrameCounterSTA and GuestDmcInitSTA00X callbacks
must preserve AXYP. The latter receives A=0, X=$10..$13 for authentic cold
register clears. Frame-counter and DMC lifecycle callbacks are mandatory
explicit bindings: this module does not select the current host's policy.
Ordinary channel writes update the bound 16-byte native image and dirty array.
No direct hardware APU/mapper store remains in the component.

split_component() returns five loader chunks for WRAM4 A and WRAM7 C. It
preserves WRAM4 B800..<BC00 and leaves 209 bytes at the WRAM7 tail. Two
adjacent RTS callbacks are exported for caller-owned cold hardware setup.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re

import check_zelda2_common_1213 as Common

ROOT = Common.ROOT
TRACKS, ROLES = Common.TRACKS, Common.ROLES
H = lambda value: sha256(value).hexdigest()
FIELDS = dict(RgAudioRam=0x6f3d, RgAudioCpuZp=0x71dd,
              GuestNativeApu=0x7282, GuestNativeDirty=0x72aa,
              GuestNativeStatusSTA=0xeceb)
LIFECYCLE = ('GuestFrameCounterSTA', 'GuestDmcInitSTA00X')
FIXTURE_CALLBACKS = dict(GuestFrameCounterSTA=0xf100,
                         GuestDmcInitSTA00X=0xf110)
SPLIT_CODE_ORIGIN = 0xd0b8
SPLIT_SCORE_CUT = 0xa5ce
SPLIT_PREFIX_ORIGIN, SPLIT_TAIL_ORIGIN = 0xa56b, 0xbc00
SPLIT_HELPER_ORIGIN = SPLIT_PREFIX_ORIGIN + SPLIT_SCORE_CUT - 0xa000
NOOP_LABELS = ('Z2CallbackNoop1', 'Z2CallbackNoop2')


def component(bindings=None):
    """Assemble without disk output; lifecycle callbacks require explicit binds."""
    fields = dict(FIELDS)
    if bindings:
        assert set(bindings) <= set(FIELDS) | set(LIFECYCLE)
        fields.update(bindings)
    assert all(name in fields for name in LIFECYCLE), 'Bind frame-counter and DMC-init lifecycle callbacks explicitly'
    assert len({fields[name] for name in ('GuestNativeStatusSTA',) + LIFECYCLE}) == 3
    for name, length in (('RgAudioRam', 57), ('RgAudioCpuZp', 16),
                         ('GuestNativeApu', 16), ('GuestNativeDirty', 16)):
        assert 0x6000 <= fields[name] <= 0x8000 - length, (name, fields[name])
    spans = [(fields[name], fields[name] + length) for name, length in
             (('RgAudioRam', 57), ('RgAudioCpuZp', 16),
              ('GuestNativeApu', 16), ('GuestNativeDirty', 16))]
    assert all(a >= d or c >= b for i, (a, b) in enumerate(spans)
               for c, d in spans[i + 1:]), 'Private and shared image bindings overlap'
    assert all(0x8000 <= fields[name] < 0x10000 and not 0xa000 <= fields[name] < 0xe000
               for name in ('GuestNativeStatusSTA',) + LIFECYCLE), 'Callbacks must survive the A/C mirror'
    _, _, payload = Common.sources()
    base = Common.relocate(payload)
    image = bytearray(base['image'])
    private = fields['RgAudioRam']; save = fields['RgAudioCpuZp']
    private_map = {at: private + index for index, at in enumerate(Common.STATE)}
    temp, request = private + len(Common.STATE), private + len(Common.STATE) + 1

    def remap(match):
        address = int(match[1], 16)
        if Common.PRIVATE <= address <= Common.REQUEST:
            address += private - Common.PRIVATE
        elif Common.SAVE <= address < Common.SAVE + 16:
            address += save - Common.SAVE
        return '$%04x' % address

    text = re.sub(r'\$([0-9a-fA-F]{4})\b', remap, base['helper_source'])
    text = text.replace(' lda #0\n ldx #56\nInitClear:',
                        ' tsx\n lda $0103,x\n cmp #%d\n bcc Z2InitValid\n jmp Return\n'
                        'Z2InitValid:\n lda #0\n ldx #56\nInitClear:' % len(TRACKS))
    text = text.replace(' sta $4017', ' jsr $%04x' % fields['GuestFrameCounterSTA'])
    text = text.replace(' sta $4015', ' jsr $%04x' % fields['GuestNativeStatusSTA'])
    text = text.replace(' sta $4000,x', ' jsr Z2InitStore')
    wrappers = []; targets = {}; writer_sites = []
    for pc, row in sorted(base['cfg'].items()):
        value, mode, op = row['value'], row['mode'], row['op']
        if mode in ('abs', 'abx', 'aby') and value in private_map:
            image[pc - Common.START + 1:pc - Common.START + 3] = private_map[value].to_bytes(2, 'little')
        if mode not in ('abs', 'abx', 'aby') or value is None or not 0x4000 <= value <= 0x4017:
            continue
        assert op in ('STA', 'STX', 'STY') and mode != 'aby', row
        key = (op, mode, value)
        if key not in targets:
            if value == 0x4015 and op == 'STA':
                targets[key] = fields['GuestNativeStatusSTA']
            else:
                label = 'Z2Store%s%02X%s' % (op, value - 0x4000, 'X' if mode == 'abx' else '')
                targets[key] = label
                wrappers.append(label + ':')
                if value == 0x4015:
                    assert op == 'STX' and mode == 'abs'
                    wrappers.extend([' php', ' pha', ' txa',
                                     ' jsr $%04x' % fields['GuestNativeStatusSTA'],
                                     ' pla', ' plp', ' rts'])
                elif value >= 0x4010:
                    assert op == 'STA' and mode == 'abs' and value <= 0x4013
                    wrappers.extend([' php', ' stx $%04x' % temp,
                                     ' ldx #%d' % (value - 0x4000),
                                     ' jsr $%04x' % fields['GuestDmcInitSTA00X'],
                                     ' ldx $%04x' % temp, ' plp', ' rts'])
                else:
                    suffix = ',x' if mode == 'abx' else ''
                    wrappers.extend([' %s $%04x%s' % (op.lower(), fields['GuestNativeApu'] + value - 0x4000, suffix),
                                     ' php', ' inc $%04x%s' % (fields['GuestNativeDirty'] + value - 0x4000, suffix),
                                     ' plp', ' rts'])
        writer_sites.append((pc, key))
    wrappers.extend(['Z2InitStore:', ' php', ' cpx #16', ' bcs Z2InitDmc', ' plp',
                     ' sta $%04x,x' % fields['GuestNativeApu'], ' php',
                     ' inc $%04x,x' % fields['GuestNativeDirty'], ' plp', ' rts',
                     'Z2InitDmc:', ' plp', ' jmp $%04x' % fields['GuestDmcInitSTA00X'],
                     'Z2MusicStop:', ' php', ' pha', ' lda #0',
                     ' jsr $%04x' % fields['GuestNativeStatusSTA'], ' pla', ' plp', ' rts',
                     'Z2MusicEnd:'])
    text += '\n'.join(wrappers) + '\n'
    helper = Common.assemble(text, {'HELPERS': (0xcda8, 600)})
    body = helper['images']['HELPERS']
    image[Common.CODE_END - Common.START:Common.CODE_END - Common.START + len(body)] = body
    for site in Common.HIGH_SITES:
        target = helper['symbols']['High%04X' % site]
        image[site - Common.START:site - Common.START + 3] = b'\x20' + target.to_bytes(2, 'little')
    for pc, key in writer_sites:
        target = targets[key]
        if isinstance(target, str):
            target = helper['symbols'][target]
        image[pc - Common.START:pc - Common.START + 3] = b'\x20' + target.to_bytes(2, 'little')
    exports = dict(Z2MusicInit=helper['symbols']['Init'],
                   Z2MusicTick=helper['symbols']['Tick'],
                   Z2MusicStop=helper['symbols']['Z2MusicStop'],
                   Z2MusicEnd=helper['symbols']['Z2MusicEnd'])
    return dict(image=bytes(image), bindings=fields, private_map=private_map,
                helper=helper, helper_source=text, exports=exports,
                request_indices={song: index for index, song in enumerate(TRACKS)},
                role_request_indices={role: TRACKS.index(song) for role, song in ROLES.items()},
                writer_sites=writer_sites, writer_targets=targets,
                state_bytes=57, foreground_zp_save_bytes=16,
                code_origin=0xc000, score_origin=0xb000, WRAM0_fixed_at_6000=True)


def split_component(bindings=None):
    """Return loader chunks for WRAM4 at A and WRAM7 at C, with WRAM0 fixed.

    Lifecycle bindings may name Z2CallbackNoop1/Z2CallbackNoop2. These are
    distinct RTS bytes, provided for a caller that owns cold APU setup itself.
    Chunks contain assembled bytes, physical_bank and CPU origin; no disk
    image or Sunny source is written. The caller owns loading and mapping.
    """
    requested = dict(bindings or {})
    assert set(requested) <= set(FIELDS) | set(LIFECYCLE)
    assert all(name in requested for name in LIFECYCLE), 'Choose lifecycle callback policy explicitly'
    base_bindings = dict(requested)
    for name in LIFECYCLE:
        target = requested[name]
        assert isinstance(target, int) or target in NOOP_LABELS
        base_bindings[name] = FIXTURE_CALLBACKS[name]
    base = component(base_bindings)
    fields = dict(base['bindings'])
    fields.update(requested)
    _, _, payload = Common.sources()

    def score_address(address):
        if address < SPLIT_SCORE_CUT:
            return SPLIT_PREFIX_ORIGIN + address - 0xa000
        return SPLIT_TAIL_ORIGIN + address - SPLIT_SCORE_CUT

    def helper_rebase(match):
        address = int(match[1], 16)
        if 0xc000 <= address < 0xcda8:
            address += SPLIT_CODE_ORIGIN - 0xc000
        elif 0xafff <= address < 0xbc10:
            address = score_address(address - 0x1000)
        return '$%04x' % address

    text = re.sub(r'\$([0-9a-fA-F]{4})\b', helper_rebase, base['helper_source'])
    old_pointer_fix = ' clc\n adc #$10\n'
    assert text.count(old_pointer_fix) == 4
    text = text.replace(old_pointer_fix, ' jsr Z2MapPointer\n')
    for name in LIFECYCLE:
        target = requested[name]
        replacement = target if isinstance(target, str) else '$%04x' % target
        text = text.replace('$%04x' % FIXTURE_CALLBACKS[name], replacement)
    for key, target in base['writer_targets'].items():
        if not isinstance(target, str):
            continue
        _, _, address = key
        segment = 'WRITERS' if address < 0x4010 else 'HELPERS'
        text = text.replace(target + ':', '.segment "%s"\n%s:' % (segment, target))
    text = text.replace('Z2InitStore:', '.segment "HELPERS"\nZ2InitStore:')
    text = text.replace('Z2MusicEnd:', 'Z2PreMapEnd:')
    private = fields['RgAudioRam']; temp = private + len(Common.STATE)
    first_delta = (SPLIT_PREFIX_ORIGIN - 0xa000) & 65535
    tail_delta = (SPLIT_TAIL_ORIGIN - SPLIT_SCORE_CUT) & 65535
    text += '''
Z2MapPointer:
 sta $%04x
 cmp #$%02x
 bcc Z2MapFirst
 bne Z2MapTail
 lda $e0
 cmp #$%02x
 bcc Z2MapFirst
Z2MapTail:
 clc
 lda $e0
 adc #$%02x
 sta $e0
 lda $%04x
 adc #$%02x
 rts
Z2MapFirst:
 clc
 lda $e0
 adc #$%02x
 sta $e0
 lda $%04x
 adc #$%02x
 rts
Z2CallbackNoop1:
 rts
Z2CallbackNoop2:
 rts
Z2MusicEnd:
''' % (temp, SPLIT_SCORE_CUT >> 8, SPLIT_SCORE_CUT & 255,
       tail_delta & 255, temp, tail_delta >> 8,
       first_delta & 255, temp, first_delta >> 8)
    code_bytes = Common.CODE_END - Common.START
    writer_origin = SPLIT_CODE_ORIGIN + code_bytes
    helper = Common.assemble(text, {'HELPERS': (SPLIT_HELPER_ORIGIN, 0xad17 - SPLIT_HELPER_ORIGIN),
                                    'WRITERS': (writer_origin, 0xdfce - writer_origin)})
    for name in LIFECYCLE:
        if isinstance(fields[name], str):
            fields[name] = helper['symbols'][fields[name]]
    assert len({fields[name] for name in ('GuestNativeStatusSTA',) + LIFECYCLE}) == 3
    code = bytearray(payload[0x1000:Common.CODE_END - 0x8000])
    writer_sites = dict(base['writer_sites'])
    targets = dict(base['writer_targets'])
    for pc, row in Common.cfg(payload).items():
        value, mode = row['value'], row['mode']
        if mode not in ('abs', 'abx', 'aby'):
            continue
        dest = None
        if pc in writer_sites:
            target = targets[writer_sites[pc]]
            dest = helper['symbols'][target] if isinstance(target, str) else fields['GuestNativeStatusSTA']
            code[pc - Common.START] = 0x20
        elif pc in Common.HIGH_SITES:
            dest = helper['symbols']['High%04X' % pc]
            code[pc - Common.START] = 0x20
        elif value in base['private_map']:
            dest = base['private_map'][value]
        elif Common.START <= value < Common.CODE_END:
            dest = SPLIT_CODE_ORIGIN + value - Common.START
        elif value == 0x9fff or 0xa000 <= value < Common.END:
            dest = score_address(value)
        elif value < 0x2000:
            raise AssertionError(('Unclassified split RAM', hex(pc), hex(value)))
        if dest is not None:
            code[pc - Common.START + 1:pc - Common.START + 3] = dest.to_bytes(2, 'little')
    prefix = payload[0x2000:SPLIT_SCORE_CUT - 0x8000]
    tail = payload[SPLIT_SCORE_CUT - 0x8000:Common.UNUSED_START - 0x8000]
    chunks = [dict(name='score_prefix', physical_bank=4, origin=SPLIT_PREFIX_ORIGIN, data=bytes(prefix)),
              dict(name='host_helpers', physical_bank=4, origin=SPLIT_HELPER_ORIGIN, data=helper['images']['HELPERS']),
              dict(name='score_tail', physical_bank=4, origin=SPLIT_TAIL_ORIGIN, data=bytes(tail)),
              dict(name='native_code', physical_bank=7, origin=SPLIT_CODE_ORIGIN, data=bytes(code)),
              dict(name='buffered_writers', physical_bank=7, origin=writer_origin, data=helper['images']['WRITERS'])]
    for chunk in chunks:
        chunk['physical_offset'] = chunk['origin'] & 0x1fff
        limit = 0xad17 if chunk['origin'] < 0xbc00 and chunk['physical_bank'] == 4 else 0xbff0 if chunk['physical_bank'] == 4 else 0xdfce
        assert chunk['origin'] + len(chunk['data']) <= limit
        assert not (chunk['physical_bank'] == 4 and chunk['origin'] < 0xbc00
                    and chunk['origin'] + len(chunk['data']) > 0xb800)
    for i, left in enumerate(chunks):
        for right in chunks[i + 1:]:
            if left['physical_bank'] == right['physical_bank']:
                assert left['origin'] + len(left['data']) <= right['origin'] or right['origin'] + len(right['data']) <= left['origin']
    exports = dict(Z2MusicInit=helper['symbols']['Init'],Z2MusicTick=helper['symbols']['Tick'],
                   Z2MusicStop=helper['symbols']['Z2MusicStop'],Z2MusicEnd=helper['symbols']['Z2MusicEnd'],
                   **{name: helper['symbols'][name] for name in NOOP_LABELS})
    return dict(base, image=b'', chunks=chunks, split_layout=True, bindings=fields,
                helper=helper, helper_source=text, exports=exports, writer_targets=targets,
                code_origin=SPLIT_CODE_ORIGIN, score_origin=SPLIT_PREFIX_ORIGIN,
                score_chunks=((0xa000,SPLIT_SCORE_CUT,SPLIT_PREFIX_ORIGIN),
                              (SPLIT_SCORE_CUT,Common.UNUSED_START,SPLIT_TAIL_ORIGIN)),
                WRAM4_B800_BC00_preserved=True,
                WRAM7_tail_free_bytes=0xe000-max(c['origin']+len(c['data']) for c in chunks if c['physical_bank']==7))


class Memory(Common.Bus):
    def __init__(self, nsf, rom, program):
        super().__init__(nsf, rom, program)
        self.program = program
        self.hardware_writes = 0
        for chunk in program.get('chunks', ()):
            list.__setitem__(self, slice(chunk['origin'],chunk['origin']+len(chunk['data'])), chunk['data'])

    def __getitem__(self, at):
        assert isinstance(at, int)
        if 0x800 <= at < 0x2000:
            raise AssertionError(('Unowned internal RAM alias read', hex(self.pc), hex(at)))
        if 0x6000 <= at < 0x8000:
            f = self.program['bindings']
            assert any(f[name] <= at < f[name] + length for name, length in
                       (('RgAudioRam', 57), ('RgAudioCpuZp', 16),
                        ('GuestNativeApu', 16), ('GuestNativeDirty', 16))), ('Unowned WRAM0 read',hex(self.pc),hex(at))
        self.reads.add(at)
        if at < 0x800:
            assert 0x100 <= at < 0x200 or 0xe0 <= at < 0xf0, ('Unowned candidate RAM read',hex(self.pc),hex(at))
        assert not 0x2000 <= at < 0x6000, ('Unexpected IO read',hex(self.pc),hex(at))
        if self.program.get('split_layout') and at >= 0x8000:
            assert any(c['origin']<=at<c['origin']+len(c['data']) for c in self.program['chunks']), ('Read outside split chunks',hex(self.pc),hex(at))
        elif not self.program.get('split_layout'):
            assert not (Common.UNUSED_START+0x1000<=at<Common.END+0x1000
                        or Common.UNUSED_START+0x3000<=at<Common.END+0x3000)
        return list.__getitem__(self, at)

    def record(self, address, value):
        assert 0x4000 <= address <= 0x4017
        self.events.append((address, value)); self.apu[address - 0x4000] = value
        if address == 0x4015:
            assert not value & 16, ('DMC enabled', hex(self.pc), value)

    def __setitem__(self, at, value):
        assert isinstance(at, int); value &= 255
        self.writes.add(at)
        assert not 0x2000 <= at < 0x6000 and at < 0x8000, ('Direct hardware/mapper store', hex(self.pc), hex(at))
        f = self.program['bindings']
        assert (0x100 <= at < 0x200 or 0xe0 <= at < 0xf0
                or f['RgAudioRam'] <= at < f['RgAudioRam'] + 57
                or f['RgAudioCpuZp'] <= at < f['RgAudioCpuZp'] + 16
                or f['GuestNativeApu'] <= at < f['GuestNativeApu'] + 16
                or f['GuestNativeDirty'] <= at < f['GuestNativeDirty'] + 16), ('Unowned buffered write', hex(self.pc), hex(at))
        if f['GuestNativeApu'] <= at < f['GuestNativeApu'] + 16:
            self.record(0x4000 + at - f['GuestNativeApu'], value)
        list.__setitem__(self, at, value)


def call(memory, entry, a=0, x=0x97, y=0x53, p=0xed, public=True):
    cpu = Common.NesMPU(memory=memory, pc=entry)
    cpu.a=a; cpu.x=x; cpu.y=y; cpu.p=p; cpu.sp=0xfd
    before_zp = bytes(list.__getitem__(memory, slice(0xe0, 0xf0)))
    list.__setitem__(memory, 0x1fe, 0xff); list.__setitem__(memory, 0x1ff, 0x7e)
    memory.events=[]; f=memory.program['bindings']
    for _ in range(100000):
        if cpu.pc == 0x7f00:
            break
        memory.pc=cpu.pc; memory.peak_stack=min(memory.peak_stack,cpu.sp)
        if cpu.pc == f['GuestNativeStatusSTA']:
            memory.record(0x4015, cpu.a)
        elif cpu.pc == f['GuestFrameCounterSTA']:
            memory.record(0x4017, cpu.a)
        elif cpu.pc == f['GuestDmcInitSTA00X']:
            assert cpu.a == 0 and 0x10 <= cpu.x <= 0x13, ('Non-initialization DMC request', cpu.a, cpu.x)
            memory.record(0x4000 + cpu.x, cpu.a)
        else:
            opcode=memory[cpu.pc]
            assert Common.MPU.disassemble[opcode][0] not in ('BRK','???'), ('Invalid instruction',hex(cpu.pc),opcode)
            cpu.step(); continue
        cpu.pc=cpu.stPopWord()+1; cpu.processorCycles+=6
    else:
        raise AssertionError(('CPU call bound',hex(cpu.pc)))
    assert cpu.sp == 0xff
    if public:
        assert (cpu.a,cpu.x,cpu.y,cpu.p&0xcf) == (a,x,y,p&0xcf), ('Buffered public AXYP',hex(entry))
        assert bytes(list.__getitem__(memory,slice(0xe0,0xf0))) == before_zp
    return tuple(memory.events),cpu.processorCycles


def projection(memory):
    result = bytearray(list.__getitem__(memory, memory.program['private_map'][at]) for at in Common.STATE)
    index=Common.STATE.index(0xe0); pointer=result[index]|result[index+1]<<8
    for source_start,source_end,dest in memory.program.get('score_chunks',((0xa000,Common.END,0xb000),)):
        if dest <= pointer < dest + source_end - source_start:
            result[index:index+2]=(pointer-dest+source_start).to_bytes(2,'little')
            break
    return bytes(result)


def qualify(program, tracks=TRACKS):
    nsf,rom,_=Common.sources(); rows=[]; ticks=0
    symbols=program['exports']; all_writes=set()
    for song in tracks:
        source=Common.Bus(nsf,rom); original=Common.Bus(nsf,rom,cartridge=True)
        port=Memory(nsf,rom,program)
        expected,_=Common.call(source,0x87f9,a=song-1)
        actual,_=call(port,symbols['Z2MusicInit'],a=TRACKS.index(song))
        assert expected==actual and Common.state(source)==projection(port), ('Buffered initialization',song)
        for at in Common.STATE:
            list.__setitem__(original,at,list.__getitem__(source,at))
        original.apu=list(source.apu); source.owner=original.owner=True
        seen={}; frames=[]; trace=sha256(); first=None; writes=0
        for tick in range(32769):
            key=Common.full_state(source)
            if key in seen:
                first=seen[key]; break
            seen[key]=tick
            a,_=Common.call(source,0x8803); b,_=Common.call(original,0x9010)
            c,_=call(port,symbols['Z2MusicTick'])
            assert a==b==c and Common.state(source)==Common.state(original)==projection(port), ('Buffered playback',song,tick)
            assert source.apu==original.apu==port.apu
            assert not any(Common.UNUSED_START<=at<Common.END for at in source.reads)
            assert not any(0x4010<=at<=0x4013 for at,value in a)
            frames.append(a); writes+=len(a); ticks+=1
            trace.update(bytes(v for pair in a for v in (pair[0]-0x4000,pair[1])))
        assert first is not None, ('Buffered recurrence bound',song)
        for offset,expected in enumerate(frames[first:]):
            a,_=Common.call(source,0x8803); b,_=Common.call(original,0x9010)
            c,_=call(port,symbols['Z2MusicTick'])
            assert a==b==c==expected and Common.state(source)==Common.state(original)==projection(port), ('Buffered second period',song,offset)
            assert source.apu==original.apu==port.apu
            ticks+=1
        assert Common.full_state(source)==key
        all_writes.update(port.writes)
        rows.append(dict(track=song,prefix_ticks=first,period_ticks=len(frames)-first,
                         ordered_APU_SHA256=trace.hexdigest(),first_period_ordered_stores=writes,
                         complete_second_period_verified=True,minimum_SP=port.peak_stack))
        print(json.dumps(dict(buffered_track=song,prefix=first,period=len(frames)-first,paired_ticks=ticks)),flush=True)
    if set(TRACKS) <= set(tracks):
        areas=[ROLES[role] for role in ('ground','water','underground','castle','sky_bonus')]
        assert len({row['ordered_APU_SHA256'] for row in rows if row['track'] in areas})==5
    # Exercise each source store shape with arbitrary registers and flags.
    abi=0
    for (op,mode,address),target in program['writer_targets'].items():
        if isinstance(target,str): target=program['helper']['symbols'][target]
        port=Memory(nsf,rom,program)
        a=0 if 0x4010<=address<=0x4013 else 9 if address==0x4015 else 0x39
        x=5 if address==0x4015 else 4
        expected=(address+(x if mode=='abx' else 0),dict(STA=a,STX=x,STY=0x53)[op])
        actual,_=call(port,target,a=a,x=x)
        assert actual==(expected,), ('Writer ABI',op,mode,address,actual,expected)
        abi+=1
    port=Memory(nsf,rom,program)
    call(port,symbols['Z2MusicInit'],a=0)
    before=bytes(list.__getitem__(port,slice(0,0x100))+list.__getitem__(port,slice(0x200,None)))
    for request in range(len(TRACKS),256):
        actual,_=call(port,symbols['Z2MusicInit'],a=request)
        assert not actual and bytes(list.__getitem__(port,slice(0,0x100))+list.__getitem__(port,slice(0x200,None)))==before, ('Invalid Init mutated state',request)
    before=projection(port)
    actual,_=call(port,symbols['Z2MusicStop'])
    assert actual==((0x4015,0),) and projection(port)==before
    return dict(passed=True,tracks=rows,paired_ticks=ticks,writer_ABI_shapes=abi,
                invalid_Init_requests_refused=256-len(TRACKS),stop_status_only=True,
                public_AXYP_SP_and_foreground_ZP_preserved=True,
                exact_NSF_USA_cartridge_buffered_state_and_ordered_APU=True,
                direct_APU_mapper_writes=0,DMC_runtime_requests=0,
                observed_RAM_write_min=min(at for at in all_writes if at>=0x6000),
                observed_RAM_write_max=max(at for at in all_writes if at>=0x6000))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(); output=args.output.resolve()
    assert output.is_relative_to((ROOT/'build').resolve())
    program=component(FIXTURE_CALLBACKS); result=qualify(program)
    moved=component(dict(RgAudioRam=0x7400,RgAudioCpuZp=0x7600,
                         GuestNativeApu=0x7700,GuestNativeDirty=0x7720,
                         GuestNativeStatusSTA=0xf200,GuestFrameCounterSTA=0xf210,
                         GuestDmcInitSTA00X=0xf220))
    relocation=qualify(moved,(14,24))
    split=split_component(dict(GuestFrameCounterSTA=NOOP_LABELS[0],GuestDmcInitSTA00X=NOOP_LABELS[1]))
    split_result=qualify(split)
    split_moved=split_component(dict(RgAudioRam=0x7400,RgAudioCpuZp=0x7600,
                                    GuestNativeApu=0x7700,GuestNativeDirty=0x7720,
                                    GuestNativeStatusSTA=0xf200,GuestFrameCounterSTA=NOOP_LABELS[0],
                                    GuestDmcInitSTA00X=NOOP_LABELS[1]))
    split_relocation=qualify(split_moved,(14,24))
    assert [r['ordered_APU_SHA256'] for r in result['tracks']]==[r['ordered_APU_SHA256'] for r in split_result['tracks']]
    for name in NOOP_LABELS:
        at=split['exports'][name]
        assert any(c['origin']<=at<c['origin']+len(c['data']) and c['data'][at-c['origin']]==0x60 for c in split['chunks'])
    assert split['WRAM7_tail_free_bytes']>=50
    split_receipt=dict(exports=split['exports'],bindings=split['bindings'],
                       chunks=[dict(name=c['name'],physical_bank=c['physical_bank'],origin=c['origin'],
                                    end_exclusive=c['origin']+len(c['data']),physical_offset=c['physical_offset'],
                                    bytes=len(c['data']),SHA256=H(c['data'])) for c in split['chunks']],
                       total_payload_bytes=sum(len(c['data']) for c in split['chunks']),
                       WRAM7_tail_free_bytes=split['WRAM7_tail_free_bytes'],
                       WRAM4_B800_BC00_preserved=True,two_adjacent_RTS_callbacks=True,
                       score_cut_source_address=SPLIT_SCORE_CUT,
                       split_pointer_low_and_high_rebased=True,
                       qualification=split_result,alternate_private_RAM_and_callback_binding=split_relocation)
    receipt=dict(status='PASS_CALLABLE_BUFFERED_ZELDA2_COMPONENT_CPU_ONLY',
                 source_NSF_SHA256=Common.NSF_SHA,source_USA_ROM_SHA256=Common.ROM_SHA,
                 image_extent_bytes=len(program['image']),image_SHA256=H(program['image']),
                 helper_bytes=len(program['helper']['images']['HELPERS']),helper_capacity=600,
                 bindings=program['bindings'],exports=program['exports'],
                 request_indices=program['request_indices'],role_request_indices=program['role_request_indices'],
                 private_state_bytes=57,foreground_ZP_save_bytes=16,
                 WRAM0_fixed_at_6000=True,underground_track=14,five_unique_area_traces=True,
                 omitted_GreatTemple_tail_bytes=Common.END-Common.UNUSED_START,
                 source_store_sites_patched=len(program['writer_sites']),qualification=result,
                 alternate_private_RAM_and_callback_binding=relocation,
                 split_WRAM4_A_WRAM7_C=split_receipt,
                 source_bindings={str(Path(__file__).relative_to(ROOT)):H(Path(__file__).read_bytes()),
                                  str(Path(Common.__file__).relative_to(ROOT)):H(Path(Common.__file__).read_bytes())},
                 remaining=['No physical PRG allocation, mapper or ROM modification.',
                            'Caller admits Zelda II alternate, retires previous audio/DMC owner and initializes every acquisition.',
                            'Bind lifecycle callbacks deliberately: frame counter and DMC initialization clears are not shared image registers.',
                            'Callback AXYP preservation is a required ABI; real host callback bodies remain unqualified.',
                            'WRAM bank0 stays mapped at6000; banks4..7 and Sunny archive/cookies remain untouched.',
                            'One Tick per actual audio cadence after Begin and before Finish; pause/Star/events and effects remain caller-owned.',
                            'No ISR, native buffered mixer, gameplay/MusicTest or delivery qualification.'])
    output.mkdir(parents=True,exist_ok=True)
    (output/'buffered-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(passed=True,bytes=len(program['image']),helper_bytes=receipt['helper_bytes'],
                          paired_ticks=result['paired_ticks'],relocation_ticks=relocation['paired_ticks'],
                          split_ticks=split_result['paired_ticks'],split_relocation_ticks=split_relocation['paired_ticks'],
                          split_WRAM7_tail_free=split['WRAM7_tail_free_bytes'])),flush=True)


if __name__=='__main__':
    main()
