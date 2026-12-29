"""Relocatable source-only CHR -> proposed MMC5 WRAM12 mount.

No installer, ROM allocation, header edit or artifact writer is supplied.
The six pages are hypothetical source inputs until separately granted.
The staged version requires its worker prefix in page990's first256B.
"""
from hashlib import sha256
from pathlib import Path

from component_compact_music_menu_1213 import assemble

ROOT = Path(__file__).resolve().parents[2]
PAGES = (990,993,1015,1016,1017,1018)
H = lambda data: sha256(data).hexdigest()


def body_source(window):
    destination = 0xa0 if window == 'A' else 0xc0
    return f'''
.segment "BODY"
MountBody:
 lda #0
 sta $06
Pass:
 lda #${destination:02x}
 sta $04
 lda #0
 sta $03
 sta $05
Page:
 lda #3
 sta $5130
 ldx $05
 lda PageLow,x
 sta $5127
 sta $512b
 bit $2002
 lda #$1c
 sta $2006
 lda #0
 sta $2006
 lda $2007
 ldy #0
Byte:
 lda $2007
 ldx $06
 bne Compare
 sta ($03),y
 jmp Next
Compare:
 cmp ($03),y
 bne Invalid
Next:
 iny
 bne Byte
 inc $04
 lda $04
 and #3
 bne Byte
 inc $05
 lda $05
 cmp #6
 bcc Page
 lda $06
 bne Verified
 inc $06
 jmp Pass
Verified:
 lda #0
 rts
Invalid:
 lda #3
 rts
PageLow:
 .byte {','.join(str(p & 255) for p in PAGES)}
'''


def build(origin=0xa000, *, window='C', staged=True):
    """Return relocatable bytes/labels; no ROM bytes are accepted or edited.

    Entry: A=known saved PPU v high0..3F, X=v low, Y preserved.
    Exit: A=0 success,1 refusal,2 alias/probe failure,3 readback failure,
    4 probe-restore failure. C=success0/failure1; X/Y and V/D/I preserved.
    ZP03..09 is saved/restored on the genuine hardware stack.
    """
    assert window in ('A','C')
    destination = 0xa000 if window == 'A' else 0xc000
    mapper = 0x5115 if window == 'A' else 0x5116
    shadow = 0x0145 if window == 'A' else 0x7da1
    worker_address = destination+0x1800
    assert 0x8000 <= origin < 0x10000
    assert origin >> 13 != destination >> 13, 'Bootstrap must survive mapping its destination'
    body = assemble(body_source(window),{'BODY':(worker_address if staged else 0x9000,256)})
    if staged:
        assert len(body['images']['BODY']) <= 256
        execute = f'''
 jsr FirstPage
 ldx #0
WorkerCopy:
 lda $2007
 sta ${worker_address:04x},x
 inx
 bne WorkerCopy
 jsr FirstPage
 ldx #0
WorkerCheck:
 lda $2007
 cmp ${worker_address:04x},x
 bne WorkerInvalid
 inx
 bne WorkerCheck
 jsr ${worker_address:04x}
 jmp Outcome
WorkerInvalid:
 lda #3
 jmp Outcome
'''
        first = f'''
FirstPage:
 lda #3
 sta $5130
 lda #{PAGES[0]&255}
 sta $5127
 sta $512b
 bit $2002
 lda #$1c
 sta $2006
 lda #0
 sta $2006
 lda $2007
 rts
'''
    else:
        execute = ' jsr MountBody\n jmp Outcome\n'
        first = ''
    source = f'''
.segment "BOOT"
Mount:
 php
 sei
 pha
 cmp #$40
 bcc SaveRegisters
 pla
 plp
 lda #1
 sec
 rts
SaveRegisters:
 txa
 pha
 tya
 pha
 lda $077a
 and #$18
 beq CheckNmi
 jmp Denied
CheckNmi:
 lda $0779
 bpl Admitted
 jmp Denied
Admitted:
 ldx #6
SaveZ:
 lda $03,x
 pha
 dex
 bpl SaveZ
 lda ${shadow:04x}
 pha
 lda $0146
 pha
 lda #4
 jsr Map
 lda ${destination+0x1ff0:04x}
 sta $07
 cmp ${destination+0x1ff0:04x}
 beq Read12
 jmp ProbeAbort
Read12:
 lda #12
 jsr Map
 lda ${destination+0x1ff0:04x}
 sta $08
 cmp ${destination+0x1ff0:04x}
 beq Probe
 jmp ProbeAbort
Probe:
 eor #$ff
 sta ${destination+0x1ff0:04x}
 cmp ${destination+0x1ff0:04x}
 bne ProbeRestore
 lda #4
 jsr Map
 lda ${destination+0x1ff0:04x}
 cmp $07
 bne ProbeRestore
 lda #12
 jsr Map
 lda $08
 sta ${destination+0x1ff0:04x}
 cmp ${destination+0x1ff0:04x}
 bne ProbeRestore
 lda $0779
 and #$fb
 sta $2000
{execute}
ProbeRestore:
 lda #12
 jsr Map
 lda $08
 sta ${destination+0x1ff0:04x}
 sta ${destination+0x1ff0:04x}
 lda #4
 jsr Map
 lda $07
 sta ${destination+0x1ff0:04x}
 sta ${destination+0x1ff0:04x}
 cmp ${destination+0x1ff0:04x}
 beq ProbeAbort
 lda #4
 bne Outcome
ProbeAbort:
 lda #2
Outcome:
 sta $09
 tsx
 lda $0102,x
 jsr Map
 ; Current fixed publisher restores the coherent12-slot CHR map and upper0.
 jsr $809a
 bit $2002
 tsx
 lda $010c,x
 sta $2006
 lda $010b,x
 sta $2006
 lda $0779
 sta $2000
 lda $073f
 sta $2005
 lda $0740
 sta $2005
 lda $09
 tsx
 sta $010c,x
 pla
 sta $0146
 pla
 ldx #0
RestoreZ:
 pla
 sta $03,x
 inx
 cpx #7
 bne RestoreZ
 pla
 tay
 pla
 tax
 pla
 plp
 clc
 ora #0
 beq Return
 sec
Return:
 rts
Denied:
 pla
 tay
 pla
 tax
 pla
 plp
 lda #1
 sec
 rts
Map:
 sta ${shadow:04x}
 sta ${mapper:04x}
 rts
{first}
'''
    if not staged:
        source += body_source(window).replace('.segment "BODY"','.segment "BOOT"')
    obj = assemble(source,{'BOOT':(origin,0x2000-(origin&8191))})
    code = obj['images']['BOOT']
    assert (origin & 8191)+len(code) <= 8192
    # Relocation cannot replace the very retained code/table it calls. A/C
    # physical-container binding is deliberately left to integration.
    protected = ((0x809a,0x80af),(0x8122,0x8128),(0xee36,0xef36))
    assert all(origin+len(code) <= lo or origin >= hi for lo,hi in protected), 'Container overlaps retained publisher dependency'
    return dict(origin=origin, window=window, staged=staged, source=source,
        bootstrap=code, symbols=obj['symbols'], instructions=obj['instructions'],
        worker=(body['images']['BODY'].ljust(256,b'\xea') if staged else b''),
        worker_symbols=body['symbols'] if staged else {},
        worker_address=worker_address if staged else None,
        destination_half_open=[destination,destination+6144],
        probe_address=destination+0x1ff0,
        bootstrap_bytes=len(code), worker_used_bytes=len(body['images']['BODY']) if staged else 0,
        hypothetical_source_pages=list(PAGES), additional_allocated_bytes=0,
        requirements=[
            'Unallocated source module only. A real ROM bootstrap container, six CHR source pages and exclusive WRAM12 owner must be separately granted.',
            'The granted physical ROM container must preserve every bound publisher/CHR-map dependency, including physical62 A03D code even if the container uses another A-window bank.',
            'MMC5 mode3 PRG/1KiB CHR, low bank0, writable PRG RAM, and coherent current A/C software shadows are entry invariants.',
            'Enter on genuine forced blank with NMI already disabled and no pending NMI; no producer may concurrently own music bank4 or mapper/PPU state.',
            'The genuine caller stack must have room for the measured nested frame (at least24 bytes) above all live stack/code/publication state; the module is not an arbitrary-SP entry.',
            'Entry hardware CHR must equal canonical X5PublishChr shadows: upper5130=0, last register set512B. Fixed126 must remain mapped at8000.',
            'Caller supplies known PPU v in A/X; t/fineX/write-toggle must be the canonical Mirror_PPUCTRL/HorizontalScroll/VerticalScroll state with toggle0. PPUDATA read buffer is dead at this seam.',
            'The bank12/4 check distinguishes normal128KiB banking from64KiB12->4 mirroring. It does not authorize arbitrary faulty/nonuniform mapper behavior.',
            'The reversible alias probe borrows one live bank4 music-tag byte while all readers are excluded; no bulk payload write occurs before independence passes.',
            'Staged form needs its exact104-byte worker prefix in CHR990. It copies/verifies the entire first256 bytes before execution, outside the final6KiB payload; source bytes104..255 may contain other payload data.',
            'ReturnA0/C0 alone admits execution. Every failure leaves RAM12 uncommitted and must block all new kernel entry/publication.',
            'ReturnA4 identifies a failed probe restoration, outside ordinary reliable RAM behavior; it must be treated as fatal rather than resuming a music consumer.',
            'No runtime cryptographic source authentication is claimed; independent readback covers unequal copy/readback values, not a repeatable identical source fault.',
        ])


def describe(program):
    return {key:value for key,value in program.items()
            if key not in ('bootstrap','worker','source','instructions')}
