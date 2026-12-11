"""Fund Mini / SMB1 Bowser native SMB audio in the existing A63 scheduler.

Reproduce the exact current 407-byte scheduler/context source span first.
Three bytes from factoring its two far rejects, three from a dead registered
input-A store, and eight from its private context implementation fund thirteen
bytes of native-family admission and one unused byte. P remains preserved.
No padding, new bank/RAM lease, identity rewrite, writer or ROM producer.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
import check_shared_empty_sfx_mix_1202 as T

H = lambda b: sha256(b).hexdigest()
PARENT = '6fd6e514e5c80e798c3cb1ecb634a57d95b84b2b5ed3f8d68d00391d04fb18bd'
CANDIDATE = 'bb5e8ec3e1ab55b08e412b96ef2e8c5af7841939b8ef973588372ccad6bd7fc5'
START, END, BANK = 0xb448, 0xb5df, 63
SOURCE = ROOT/'src/rogue_dawn_audio_scheduler_hooks_v5.s'
FALLBACK = ROOT/'tools/reference/sonic_shared_audio_1110.s'
ROM = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')


def load_parent():
    raw=ROM.read_bytes()
    if H(raw)!=PARENT:
        import compose_chip_music_standalone_1211 as Chip
        assert H(raw)==Chip.CANDIDATE and Chip.PARENT==PARENT
        raw=Chip.inverse(raw)
    assert H(raw)==PARENT
    return raw


def off(pc):
    return 16 + BANK*8192 + (pc & 8191)


def one(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after, 1)


def flatten(text, macros):
    """Expand exactly the three local ca65 macros and explicit long branches."""
    bodies = {name: macros.split('.macro '+name+'\n', 1)[1].split('.endmacro', 1)[0]
              for name in ('RdsSaveSmc', 'RdsRestoreSmc')}
    for name, body in bodies.items():
        text = re.sub(r'(?m)^ '+name+r'\s*$', lambda m: body.rstrip(), text)
    def far(match):
        no_a, target, bank, tail = match.groups()
        return (('' if no_a else ' sta SafecallA_SMC+1\n') + f' lda #<{target}\n sta FarcallJmpTarget_SMC+1\n'
                f' lda #>{target}\n sta FarcallJmpTarget_SMC+2\n lda #${128|int(bank):02x}\n'
                f' {"jmp" if tail else "jsr"} FarCallCommon')
    text = re.sub(r'(?m)^ RdsFar(NoA)? (\w+),(\d+)(,Tail)?[^\n]*$', far, text)
    text = re.sub(r'(?m)^\.proc (\w+)$', r'\1:', text)
    text = re.sub(r'(?m)^\.endproc$', '', text)
    opposites = dict(jeq='bne', jne='beq', jcc='bcs', jcs='bcc')
    count = [0]
    def long(match):
        op, dest = match.groups()
        name = f'LongSkip{count[0]}'
        count[0] += 1
        return f' {opposites[op]} {name}\n jmp {dest}\n{name}:'
    return re.sub(r'(?m)^ (jeq|jne|jcc|jcs) (\w+)[^\n]*$', long, text)


@lru_cache(None)
def program():
    b = T.W.Symbols.bundle()
    text = SOURCE.read_text(encoding='utf-8')
    macros = text[text.index('.macro RdsFar '):text.index('.segment "ROGUE_SCHEDULER_COMMON"')]
    gate = text[text.index('.proc RdsNmiGate'):text.index('.proc RdsBoot')]
    old_start = gate.index('Foreign:\n')
    old_end = gate.index('\n.endproc', old_start)
    fallback = FALLBACK.read_text(encoding='utf-8').split('SonicSharedAudio:\n', 1)[1]
    # The original private gate's Foreign entry has already consumed/restored
    # P and owns the saved bank/P pair used by this exact current fallback.
    gate = gate[:old_start] + 'Foreign:\n' + fallback + gate[old_end:]
    tokens = set(re.findall(r'\b[A-Za-z_][A-Za-z_0-9]*\b', macros + gate))
    constants = {}
    local = set(re.findall(r'(?m)^\s*(\w+):', gate))
    local.update(re.findall(r'(?m)^\.proc (\w+)$', gate))
    for name in sorted(tokens):
        if name in local or name not in b['syms']:
            continue
        constants[name] = T.W.address(b, name)
    # These public fixed destinations and the emitted old fallback bytes are
    # independently pinned by the existing Sonic route component.
    constants.update(FixedGuestRemainder=0xf06f, FixedVanillaRemainder=0xf0d8,
                     FmAlts=0x5fe5, IsActive=0xb433)
    prefix = '.setcpu "6502"\n.macpack longbranch\n'
    prefix += ''.join(f'{k}=${v:04x}\n' for k, v in constants.items())
    prefix += '.segment "AUDIO"\n'
    old_source = prefix + flatten(gate, macros)
    old = assemble(old_source, {'AUDIO': (START, END-START)})
    assert len(old['images']['AUDIO']) == END-START
    assert old['symbols']['RdsNmiGate'] == START
    assert old['symbols']['CommitContext'] == 0xb57c
    new_gate = one(gate,
        ' cmp #8\n jeq Foreign\n jsr IsActive\n jcc Foreign\n plp',
        ' cmp #8\n beq ForeignNear\n jsr IsActive\n bcs Ready\nForeignNear:jmp Foreign\nReady:plp')
    # Actual GuestAudioBegin begins with LDA SelectedCharacter: the input A
    # transport slot is dead at this one registered call. The outer SMC
    # backup/restore remains literal. No other far-call argument is omitted.
    new_gate = one(new_gate, ' RdsFar GuestAudioBegin,29', ' RdsFarNoA GuestAudioBegin,29')
    old_decision = ''' lda $0771
 beq Vanilla
 lda $6002
 beq Vanilla
 cmp #8
 beq Vanilla
 cmp #43
 beq Vanilla
 cmp #23
 beq Vanilla
 cmp #28
 beq Vanilla
 jmp $f06f
Vanilla:
 jmp $f0d8
'''
    new_decision = ''' lda $0771
 beq Vanilla
 lda $6002
 cmp #27
 bne Generic
 lda FmAlts
 and #8
 beq Guest
Vanilla:jmp $f0d8
Generic:
 cmp #23
 beq Vanilla
 cmp #28
 beq Vanilla
 cmp #41
 beq Vanilla
 cmp #43
 beq Vanilla
 and #$f7
 beq Vanilla
Guest:jmp $f06f
'''
    new_gate = one(new_gate, old_decision, new_decision)
    new_gate = one(new_gate,
        ' lda GamePauseStatus\n and #1\n beq Normal\n lda #5\n bne ModeReady\nNormal:lda #3\nModeReady:sta RdaZpState',
        ' php\n lda GamePauseStatus\n and #1\n asl a\n adc #3\n sta RdaZpState\n plp')
    new_gate = one(new_gate,
        ' ldx AreaType\n cpx #1\n bne OtherArea\n ldx WorldNumber\n lda WorldTheme,x\n jmp Compare\nOtherArea:lda AreaTheme,x',
        ' ldx AreaType\n lda AreaTheme,x\n cpx #1\n bne Compare\n ldx WorldNumber\n lda WorldTheme,x')
    new_gate = one(new_gate,
        ' ldx AreaMusicQueue\n txa\n and #15                  ; actual native normal ground/water/cave/castle\n beq ThemeDone\n lda RdsTheme',
        ' tay\n lda AreaMusicQueue\n and #15\n beq ThemeDone\n tya')
    new_source = prefix + flatten(new_gate, macros) + '\n.byte $ea ; one source-funded unused byte\n'
    new = assemble(new_source, {'AUDIO': (START, END-START)})
    assert len(new['images']['AUDIO']) == len(old['images']['AUDIO']) == END-START
    assert new['symbols']['RdsNmiGate'] == START
    assert new['symbols']['CommitContext'] == 0xb583
    assert old['symbols']['ThemeDone'] + 1 + 12 == END
    assert new['symbols']['ThemeDone'] + 1 + 12 + 1 == END
    return dict(old=old['images']['AUDIO'], new=new['images']['AUDIO'],
                old_symbols=old['symbols'], symbols=new['symbols'],
                old_source=old_source, source=new_source,
                funding=dict(far_rejects=3, dead_GuestBegin_input_A_store=3,
                             context_pause_preserving_P=3, context_area=3, context_queue=2,
                             native_admission_growth=13, funded_unused_tail=1, net_growth=0), constants=constants)


def extents(raw):
    raw = bytes(raw)
    assert H(raw) == PARENT
    p = program()
    b=T.W.Symbols.bundle();begin=T.W.location(b,'GuestAudioBegin')
    assert raw[begin:begin+3]==bytes.fromhex('ad0260'), 'Registered GuestBegin first LDA kills input A'
    at = off(START)
    assert raw[at:at+END-START] == p['old'], ('Actual A63 scheduler preimage',
        [(hex(START+i), a, b) for i,(a,b) in enumerate(zip(raw[at:at+END-START],p['old'])) if a != b][:10])
    return ((at, p['old'], p['new']),)


def compose(raw):
    image = bytearray(raw)
    for at, old, new in extents(raw):
        image[at:at+len(new)] = new
    image = bytes(image)
    if CANDIDATE is not None:
        assert H(image) == CANDIDATE
    return image


def inverse(image):
    image = bytes(image)
    p = program()
    at = off(START)
    assert image[at:at+END-START] == p['new']
    raw = image[:at] + p['old'] + image[at+END-START:]
    assert H(raw) == PARENT and compose(raw) == image
    return raw


if __name__ == '__main__':
    import json
    raw = load_parent()
    image = compose(raw)
    assert inverse(image) == raw
    print('MARIO_NATIVE_MUSIC_COMPONENT '+json.dumps(dict(parent_SHA256=PARENT,
          candidate_SHA256=H(image), bytes=END-START, funding=program()['funding'],
          source_only=True, ROM_files=0, qualified=False), separators=(',', ':')), flush=True)
