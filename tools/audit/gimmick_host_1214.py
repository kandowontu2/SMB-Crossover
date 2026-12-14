"""Shared original Gimmick music package for the two leased music WRAM banks."""
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
import inspect
import json
import gimmick_music_component_1214 as C

S = C.S
OUT = S.ROOT/'build/gimmick-host-1214/proof.json'
SLOTS = (3, 2, 4, 0, 8, 11, 11, 12, 67, 8, 11, 67, 12, 3)
NAMES = ('overworld', 'underwater', 'underground', 'castle', 'sky', 'pipe-intro',
         'star', 'death', 'game-over', 'victory', 'castle-clear', 'alt-game-over', 'level-clear', 'time-low')
CUES = tuple(dict.fromkeys(SLOTS))
WORK = 0xa000
SOURCE_CUE = 0xde30
WRITE = 0xd700
BANK = 0xd800
CACHE_COUNT = 8
ARCHIVE1 = 0xa800
ADDON = 0xd600
RAW = 0xde60
TAGS, TOUCH, NEXT, CURPAGE, CACHESLOT = 0xde40, 0xde48, 0xde50, 0xde51, 0xde52
SAVE_X, SAVE_Y, VINDEX, RUNCOUNT = 0xde53, 0xde54, 0xde55, 0xde56
PAGESLOTS = 0xdeb0
ACTIVE, SLOT, ACC, VALID, ARMED, LASTAREA, CLIP = 0xde31,0xde32,0xde33,0xde35,0xde36,0xde37,0xde38


def encode(data):
    """Byte-aligned literal/back-reference stream; output length is external."""
    positions = defaultdict(list)
    output = bytearray()
    pending = bytearray()
    def flush():
        if pending:
            output.append(len(pending)-1)
            output.extend(pending)
            pending.clear()
    cursor = 0
    while cursor < len(data):
        key = data[cursor:cursor+3]
        best, distance = 0, 0
        for prior in reversed(positions[key]):
            if cursor-prior > 4095:
                break
            count = 0
            while count < 130 and cursor+count < len(data) and data[prior+count] == data[cursor+count]:
                count += 1
            if count > best:
                best, distance = count, cursor-prior
            if count == 130:
                break
        if best >= 4:
            flush()
            output.extend((128+best-3, distance & 255, distance >> 8))
            count = best
        else:
            pending.append(data[cursor])
            if len(pending) == 128:
                flush()
            count = 1
        for at in range(cursor, cursor+count):
            positions[data[at:at+3]].append(at)
        cursor += count
    flush()
    return bytes(output)


def encode_page(data):
    assert len(data) == 256
    matches = []
    for at in range(256):
        best, distance = 0, 0
        for old in range(at-1, -1, -1):
            count = 0
            while count < 130 and at+count < 256 and data[old+count] == data[at+count]:
                count += 1
            if count > best:
                best, distance = count, at-old
        matches.append((best, distance))
    cost = [0]*257
    choice = [None]*256
    for at in range(255, -1, -1):
        cost[at], choice[at] = min((1+n+cost[at+n], ('literal', n)) for n in range(1, min(128, 256-at)+1))
        for n in range(3, matches[at][0]+1):
            candidate = 2+cost[at+n]
            if candidate < cost[at]:
                cost[at], choice[at] = candidate, ('match', n)
    result = bytearray()
    at = 0
    while at < 256:
        kind, count = choice[at]
        if kind == 'literal':
            result.append(count-1)
            result.extend(data[at:at+count])
        else:
            result.extend((128+count-3, matches[at][1]))
        at += count
    return bytes(result)


def score(cue):
    row, native = C.profile(cue)
    prg = S.original()
    pages = defaultdict(list)
    for physical in native.data_reads:
        bank, offset = divmod(physical, 8192)
        if bank != 7:
            assert bank == row['score_bank']
            pages[0xa0+(offset >> 8)].append(offset)
    result = bytearray(64)
    spans = []
    for page, values in sorted(pages.items()):
        low, high = min(values), max(values)+1
        target = WORK+len(result)
        delta = (target-(0xa000+low)) & 65535
        result[page-0xa0], result[32+page-0xa0] = delta & 255, delta >> 8
        spans.append((0xa000+low, 0xa000+high, target))
        result.extend(prg[row['score_bank']*8192+low:row['score_bank']*8192+high])
    return bytes(result), spans


def kernel(callbacks=None):
    profiles = [C.profile(cue) for cue in CUES]
    native = S.Bus()
    native.heads = set.union(*(memory.heads for row, memory in profiles))
    native.dispatches = set.union(*(memory.dispatches for row, memory in profiles))
    native.data_reads = {a for row, memory in profiles for a in memory.data_reads if a//8192 == 7}
    native.data_by_pc = defaultdict(set)
    for row, memory in profiles:
        for pc, values in memory.data_by_pc.items():
            native.data_by_pc[pc].update(a for a in values if a//8192 == 7)
    source = inspect.getsource(C.component)
    old = "if q['op'] == 'LDA' and q['mode'] in ('abs', 'abx', 'aby') and q['value'] >= 0x8000:"
    assert source.count(old) == 1
    source = source.replace(old, "if q['op'] == 'LDA' and q['mode'] in ('abs', 'abx', 'aby') and 0x8000 <= q['value'] < 0xa000:")
    old = "f' lda #{cue}', ' jsr GmP8006'"
    assert source.count(old) == 1
    source = source.replace(old, "f' lda ${SOURCE_CUE:04x}', ' jsr GmP8006'")
    old = """            low, high = direct_addresses[pc]
            lo, hi, name, blob = next(s for s in spans if s[0] <= low < high <= s[1])
            suffix = ',x' if mode == 'abx' else ',y' if mode == 'aby' else ''
            text = f'lda {name}+({value}-{lo}){suffix}'"""
    assert source.count(old) == 1
    source = source.replace(old, """            if value >= 0xa000:
                reads.add((value, mode))
                text = f'jsr GmRead{value:04X}{mode}'
            else:
                low, high = direct_addresses[pc]
                lo, hi, name, blob = next(s for s in spans if s[0] <= low < high <= s[1])
                suffix = ',x' if mode == 'abx' else ',y' if mode == 'aby' else ''
                text = f'lda {name}+({value}-{lo}){suffix}'""")
    old = "lines += ['GmReadMap:', f' stx ${tmpx:04x}'"
    assert source.count(old) == 1
    source = source.replace(old, "lines += ['GmReadMap:', f' lda ${virthi:04x}', ' cmp #$a0', ' bcc GmCommonRead', ' jmp $d600', 'GmCommonRead:', f' stx ${tmpx:04x}'")
    scope = dict(C.__dict__, SOURCE_CUE=SOURCE_CUE,
                 profile=lambda _: (dict(score_bank=-1), native))
    exec(compile(source, __file__+'<shared-kernel>', 'exec'), scope)
    return scope['component'](0, fields=callbacks or {'write_callback': WRITE, 'bank_callback': BANK})


def pages():
    prg = S.original()
    result = {}
    for cue in CUES:
        row, memory = C.profile(cue)
        for physical in memory.data_reads:
            if physical//8192 != 7:
                page, offset = divmod(physical, 256)
                result.setdefault(page, bytearray(256))[offset] = prg[physical]
    return dict(sorted((page, bytes(blob)) for page, blob in result.items()))


def addon_source(core, source_pages, address, archive2):
    z = core['symbols']
    pageids = {page:i for i,page in enumerate(source_pages)}
    banks = sorted(set(page//32 for page in source_pages))
    bankbase = [224]*32
    table = []
    for bank in banks:
        bankbase[bank] = len(table)
        table.extend(pageids.get(bank*32+i, 255) for i in range(32))
    assert len(source_pages) <= 80 and len(table) <= 256
    values = dict(VLo=0xde21, VHi=0xde22, ScoreBank=core['scorebank'], DmcBank=core['dmcbank'],
                  Tags=TAGS,Touch=TOUCH,Next=NEXT,Page=CURPAGE,CacheSlot=CACHESLOT,SaveX=SAVE_X,SaveY=SAVE_Y,
                  VIndex=VINDEX,Run=RUNCOUNT,PageSlots=PAGESLOTS,Raw=RAW,SourceCue=SOURCE_CUE,
                  Active=ACTIVE,Slot=SLOT,Acc=ACC,Valid=VALID,Armed=ARMED,LastArea=LASTAREA,Clip=CLIP,
                  NLo=0xde80,NHi=0xde81,NTop=0xde82,P0=0xde83,P1=0xde84,P2=0xde85,
                  FactorLo=0xde86,FactorHi=0xde87,MathX=0xde88,Temp=0xde89)
    src='\n'.join(f'{k}=${v:04x}' for k,v in values.items())+'\n.segment "ADDON"\n'
    src+=f"""
SourceRead:
 stx SaveX
 sty SaveY
 lda VHi
 sec
 sbc #$a0
 sta VIndex
 ldx ScoreBank
 lda BankBase,x
 clc
 adc VIndex
 tax
 lda PageTable,x
 sta Page
 tax
 lda PageSlots,x
 bmi CacheMiss
 tax
CacheHit:
 lda #1
 sta Touch,x
 lda VLo
 sta CachedRead+1
 txa
 clc
 adc #$a0
 sta CachedRead+2
 ldx SaveX
 ldy SaveY
 plp
CachedRead:
 lda $a000
 rts
CacheMiss:
 ldx Next
ClockVictim:
 lda Touch,x
 beq UseVictim
 lda #0
 sta Touch,x
 inx
 txa
 and #7
 tax
 jmp ClockVictim
UseVictim:
 stx CacheSlot
 lda Tags,x
 cmp #255
 beq Vacant
 tay
 lda #255
 sta PageSlots,y
Vacant:
 lda Page
 sta Tags,x
 tay
 txa
 sta PageSlots,y
 inx
 txa
 and #7
 sta Next
 jsr DecodePage
 ldx CacheSlot
 jmp CacheHit
DecodePage:
 ldx Page
 lda StreamLo,x
 sta StreamRead+1
 lda StreamHi,x
 sta StreamRead+2
 lda #0
 sta OutByte+1
 sta MatchOut+1
 sta MatchRead+1
 lda CacheSlot
 clc
 adc #$a0
 sta OutByte+2
 sta MatchOut+2
 sta MatchRead+2
 ldy #0
Token:
 jsr Fetch
 bmi CopyToken
 clc
 adc #1
 sta Run
 lda StreamRead+1
 sta LiteralRead+1
 lda StreamRead+2
 sta LiteralRead+2
 ldx #0
Literal:
LiteralRead:
 lda $ffff,x
OutByte:
 sta $a000,y
 inx
 iny
 beq Decoded
 cpx Run
 bne Literal
 txa
 clc
 adc StreamRead+1
 sta StreamRead+1
 lda StreamRead+2
 adc #0
 sta StreamRead+2
 jmp Token
CopyToken:
 and #127
 clc
 adc #3
 sta Run
 jsr Fetch
 sta Temp
 tya
 sec
 sbc Temp
 tax
Copy:
MatchRead:
 lda $a000,x
MatchOut:
 sta $a000,y
 inx
 iny
 beq Decoded
 dec Run
 bne Copy
 jmp Token
Decoded:
 rts
Fetch:
StreamRead:
 lda $ffff
 pha
 inc StreamRead+1
 bne Fetched
 inc StreamRead+2
 lda StreamRead+2
 cmp #$c0
 bne Fetched
 lda #<{archive2}
 sta StreamRead+1
 lda #>{archive2}
 sta StreamRead+2
Fetched:
 pla
 rts
Writer:
 sta Raw,y
 cpy #16
 bcs DmcWrite
 jmp $ec14
DmcWrite:
 php
 pha
 txa
 pha
 cpy #21
 bne WriteDone
 lda Raw+21
 and #16
 beq Status
 lda Valid
 beq Disarm
 lda Armed
 beq Status
 jsr KitSetup
 lda #0
 sta Armed
 jmp Status
Disarm:
 lda Raw+21
 and #15
 jmp CommitStatus
Status:
 lda Raw+21
CommitStatus:
 sta $72e5
 sta Temp
 lda $72de
 and #8
 ora Temp
 sta $72e6
 sta $4015
WriteDone:
 pla
 tax
 pla
 plp
 rts
Bank:
 cpy #11
 bne BankDone
 pha
 lda #1
 sta Armed
 sta Valid
 pla
BankDone:
 rts
KitSetup:
 lda DmcBank
 and #3
 asl a
 asl a
 asl a
 asl a
 sta Temp
 lda Raw+18
 lsr a
 lsr a
 lsr a
 lsr a
 ora Temp
 tax
 lda KitMap,x
 tax
 lda Raw+16
 and #15
 sta $4010
 lda Raw+17
 sta $4011
 lda KitStart,x
 sta $4012
 lda KitLength,x
 sta $4013
 rts
Select:
 stx Slot
 cpx #5
 bcs KeepArea
 stx LastArea
KeepArea:
 cpx #13
 bne Pick
 ldx LastArea
Pick:
 lda Tracks,x
 sta SourceCue
 lda #0
 sta Acc
 sta Acc+1
 sta Clip
 sta Valid
 sta Armed
 lda #1
 sta Active
 lda #26
 sta $727d
 lda #$b1
 sta $6f37
 lda #1
 jsr {z['GmMusic']}
 rts
Frame:
 lda Active
 beq FrameDone
 lda #0
 jsr {z['GmMusic']}
 jsr ClipTick
 lda Active
 beq Pitch
 ldx #0
 lda Slot
 cmp #6
 beq Faster
 cmp #13
 bne Speed
Faster:
 inx
Speed:
 lda Acc
 clc
 adc StepLo,x
 sta Acc
 lda Acc+1
 adc StepHi,x
 sta Acc+1
 bcc Pitch
 lda #0
 jsr {z['GmMusic']}
 jsr ClipTick
Pitch:
 jsr ConvertPitch
FrameDone:
 rts
ClipTick:
 lda Slot
 cmp #7
 bne ClipDone
 inc Clip
 lda Clip
 cmp #96
 bcc ClipDone
 jsr Stop
ClipDone:
 rts
Stop:
 lda #0
 sta Active
 sta Valid
 sta Armed
 sta $6f37
 sta $72e5
 sta $72e6
 sta $4015
 rts
ConvertPitch:
 ldx #0
PitchChannel:
 lda $72ac,x
 ora $72ad,x
 beq PitchNext
 stx MathX
 lda Raw+2,x
 sta NLo
 lda Raw+3,x
 and #7
 sta NHi
 inc NLo
 bne HaveN
 inc NHi
HaveN:
 lda #0
 sta NTop
 sta P0
 sta P1
 sta P2
 lda #$39
 sta FactorLo
 lda #1
 sta FactorHi
 ldy #9
Multiply:
 lsr FactorHi
 ror FactorLo
 bcc Shift
 lda P0
 clc
 adc NLo
 sta P0
 lda P1
 adc NHi
 sta P1
 lda P2
 adc NTop
 sta P2
Shift:
 asl NLo
 rol NHi
 rol NTop
 dey
 bne Multiply
 lda P1
 clc
 adc #8
 sta P1
 lda P2
 adc #0
 sta P2
 lda P1
 lsr a
 lsr a
 lsr a
 lsr a
 sta Temp
 lda P2
 asl a
 asl a
 asl a
 asl a
 ora Temp
 ldx MathX
 clc
 adc Raw+2,x
 sta $7284,x
 lda Raw+3,x
 and #7
 adc #0
 cmp #8
 bcc PeriodFits
 lda #255
 sta $7284,x
 lda #7
PeriodFits:
 sta Temp
 lda Raw+3,x
 and #$f8
 ora Temp
 cmp $7285,x
 beq SameHigh
 pha
 lda #1
 sta $72ad,x
 pla
SameHigh:
 sta $7285,x
PitchNext:
 inx
 inx
 inx
 inx
 cpx #12
 bne PitchChannel
 rts
Tracks: .byte {','.join(map(str,SLOTS))}
StepLo: .byte <2628,<19669
StepHi: .byte >2628,>19669
KitStart: .byte $e5,$e6,$ea,$eb,$ef,$f0
KitLength: .byte 1,15,2,14,1,4
KitMap: .byte 1,3,1,3,5,3,1,3,1,3,1,3,1,3,1,3
 .byte 3,1,3,1,5,1,3,1,3,1,3,1,3,1,3,1
 .byte 1,3,1,5,3,1,3,1,3,1,3,1,3,1,3,1
 .byte 0,4,5,0,4,5,0,4,0,4,0,4,0,4,0,4
BankBase: .byte {','.join(map(str,bankbase))}
PageTable: .byte {','.join(map(str,table))}
StreamLo: .byte {','.join(str(address[page]&255) for page in source_pages)}
StreamHi: .byte {','.join(str(address[page]>>8) for page in source_pages)}
"""
    host=f"""
.segment "HOST"
 lda #5
 sta $5115
 lda #6
 sta $5116
 lda $0777
 and #1
 bne HostReturn
 lda $0101
 ora $0102
 bmi HostStop
 lda $0102
 bne HostEvent
 lda $0101
 beq HostFrame
 ldx #0
 beq HostFind
HostEvent:
 ldx #7
HostFind:
 lsr a
 bcs HostFound
 inx
 bne HostFind
HostFound:
 jsr Select
HostFrame:
 jsr Frame
 jmp HostDone
HostStop:
 jsr Stop
HostDone:
 lda #0
 sta $0101
 sta $0102
 sta $0103
 sta $0104
 sta $0105
HostReturn:
 lda #$a6
 jmp $9a0c
"""
    return src+host


def assemble(source, layout):
    inverse = dict(BCC='BCS',BCS='BCC',BEQ='BNE',BNE='BEQ',BMI='BPL',BPL='BMI',BVC='BVS',BVS='BVC')
    for n in range(128):
        try:
            return C.assemble(source, layout)
        except AssertionError as error:
            info = error.args[0]
            if not (isinstance(info, tuple) and isinstance(info[0], dict) and info[0].get('op') in inverse):
                raise
            q = info[0]
            lines = source.splitlines()
            lines[q['line']-1] = f' {inverse[q["op"]].lower()} HostSkip{n}\n jmp {q["operand"]}\nHostSkip{n}:'
            source='\n'.join(lines)+'\n'
    raise AssertionError('Branch convergence')


def package():
    source_pages = pages()
    packed = {page:encode_page(blob) for page,blob in source_pages.items()}
    core = kernel()
    core_end = 0xc000+len(core['images']['GIMMICK'])
    archive2 = (core_end+255)&~255
    capacity = 0xc000-ARCHIVE1+ADDON-archive2
    archive_bytes=sum(map(len,packed.values()))
    assert archive_bytes <= capacity, ('Archive capacity', archive_bytes, capacity)
    # Place whole page streams in one extent. This admits indexed literal
    # copies without crossing the kernel gap. A subset sum fills the first
    # extent closely; no duplicate score payload or second output tree.
    first=0xc000-ARCHIVE1
    items=list(packed.items())
    previous=[None]*(first+1);previous[0]=(-1,-1)
    for index,(page,blob) in enumerate(items):
        for total in range(first-len(blob),-1,-1):
            if previous[total] is not None and previous[total+len(blob)] is None:
                previous[total+len(blob)]=(total,index)
    best=max(i for i,v in enumerate(previous) if v is not None)
    selected=set();cursor=best
    while cursor:
        cursor,index=previous[cursor];selected.add(index)
    assert archive_bytes-best <= ADDON-archive2,('Whole-page stream extents',archive_bytes,best,capacity)
    address = {}
    chunks=[]
    for chosen,start in [(True,ARCHIVE1),(False,archive2)]:
        cursor=start
        for index,(page,blob) in enumerate(items):
            if (index in selected)==chosen:
                address[page]=cursor;chunks.append((cursor,blob));cursor+=len(blob)
    layout={'ADDON':(ADDON,0xdc00-ADDON),'HOST':(0xdf00,0xf0)}
    addon = assemble(addon_source(core,source_pages,address,archive2),layout)
    core = kernel({'write_callback':addon['symbols']['Writer'],'bank_callback':addon['symbols']['Bank']})
    addon2 = assemble(addon_source(core,source_pages,address,archive2),layout)
    assert addon2['images']==addon['images']
    banks=bytearray(16384)
    for name,blob in core['images'].items():
        start=core['layout'][name][0]-0xa000
        banks[start:start+len(blob)]=blob
    for name,blob in addon['images'].items():
        start=layout[name][0]-0xa000
        banks[start:start+len(blob)]=blob
    for cursor,blob in chunks:
        banks[cursor-0xa000:cursor-0xa000+len(blob)]=blob
    banks[TAGS-0xa000:TAGS-0xa000+CACHE_COUNT]=bytes([255])*CACHE_COUNT
    banks[PAGESLOTS-0xa000:PAGESLOTS-0xa000+len(source_pages)]=bytes([255])*len(source_pages)
    return dict(core=core,addon=addon,banks=(bytes(banks[:8192]),bytes(banks[8192:])),
                pages=source_pages,packed=packed,archive_bytes=archive_bytes,archive_capacity=capacity,
                archive2=archive2,entry=0xdf00,symbols=core['symbols']|addon['symbols'])


class Memory(list):
    def __init__(self, package):
        super().__init__([0]*65536)
        self.package=package
        list.__setitem__(self,slice(0xa000,0xe000),b''.join(package['banks']))
        raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
        list.__setitem__(self,slice(0xe000,0x10000),raw[16+110*8192:16+111*8192])
        assert bytes(self[0xec14:0xec21])==bytes.fromhex('9982720848a90199aa72682860')
        import component_cf_music_1214 as CF
        kit=CF.samples(CF.original())[0]
        assert bytes(self[0xf940:0xf940+len(kit)])==kit,'Resident E110 CF kit differs'
        self.source=S.Bus()
        self.oracle=C.NesMPU(memory=self.source)
        self.actual=[];self.expected=[];self.ay=[];self.expected_ay=[];self.banks=[];self.expected_banks=[]
        self.hardware=[];self.ticks=0;self.misses=0;self.writes=set()
        self.events=[]
        self.decode=set()
        self.smc={package['symbols'][name]+i for name in ('GmReadOp','CachedRead','StreamRead','LiteralRead','MatchRead','OutByte','MatchOut') for i in (1,2)}

    def __setitem__(self,address,value):
        assert isinstance(address,int)
        allowed=(0x100<=address<0x200 or 0xa000<=address<0xa800 or 0xdc00<=address<0xdf00 or
                 address in self.smc or address in (0x5115,0x5116,0x6f37,0x727d,0x72e5,0x72e6) or
                 0x7282<=address<0x7292 or 0x72aa<=address<0x72ba or 0x4000<=address<=0x4017)
        assert allowed,('Unowned package store',hex(address),value)
        if 0x4000<=address<=0x4017:
            self.hardware.append((address,value))
            if address==0x4015 and value&16:
                assert self[VALID] and 0xe5<=self[0x4012]<=0xf0
                assert self[0x4013] in (1,2,4,14,15)
                start=0xc000+self[0x4012]*64
                count=self[0x4013]*16+1
                assert 0xf940<=start<start+count<=0xfc41
        if address==self.package['core']['ayvalue']:
            self.ay.append((self[self.package['core']['ay']],value))
        self.writes.add(address)
        list.__setitem__(self,address,value)


def invoke(cpu, name='HOST', slot=None, *, oracle=True):
    m=cpu.memory;p=m.package;z=p['symbols']
    cpu.pc=p['entry'] if name=='HOST' else z[name]
    cpu.sp=0xd5;cpu.a=0xa6;cpu.x=0 if slot is None else slot;cpu.y=0x73;cpu.p=0x24
    stop=0x9a0c if name=='HOST' else 0x7f00
    if name!='HOST':cpu.stPushWord(stop-1)
    initial_sp=0xd5
    zp=bytes(m[:256]);m.actual.clear();m.expected.clear();m.ay.clear();m.expected_ay.clear();m.banks.clear();m.expected_banks.clear();m.hardware.clear()
    before=cpu.processorCycles
    for _ in range(150000):
        if cpu.pc==stop:break
        if cpu.pc==z['DecodePage']:
            m.misses+=1;m.decode.add(m[CURPAGE])
        if cpu.pc==z['Writer']:
            m.actual.append((0x4000+cpu.y,cpu.a))
        if cpu.pc==z['Bank']:
            m.banks.append((cpu.y,cpu.a))
        if oracle and cpu.pc in (z['GmP8000'],z['GmP8006'],z['GmP8009']):
            source_pc={z['GmP8000']:0x8000,z['GmP8006']:0x8006,z['GmP8009']:0x8009}[cpu.pc]
            if source_pc==0x8000:
                m.source=S.Bus();m.oracle=C.NesMPU(memory=m.source)
            if source_pc==0x8009:m.ticks+=1
            S.call(m.oracle,source_pc,cpu.a)
            m.expected.extend(m.source.events);m.expected_ay.extend(m.source.expansion);m.expected_banks.extend(m.source.bank_events)
        assert m[cpu.pc],('BRK',name,hex(cpu.pc))
        cpu.step()
    else:raise AssertionError(('Host call bound',name,hex(cpu.pc)))
    assert cpu.sp==initial_sp and bytes(m[:256])==zp,('Host SP/ZP',name)
    if oracle:
        assert m.actual==m.expected,('Source ordered APU',name,m.actual,m.expected)
        assert m.ay==m.expected_ay,('Source ordered AY',name)
        assert m.banks==m.expected_banks,('Source ordered banks',name,m.banks,m.expected_banks)
        for a,b in p['core']['projection'].items():
            assert m.source[a]==m[b],('Shared source state',name,hex(a),m.source[a],m[b])
    return cpu.processorCycles-before


def qualify(p, full=False):
    m=Memory(p);cpu=C.NesMPU(memory=m)
    # Every encoded page is decoded by the assembled 6502 routine, with all
    # cache destinations and archive-gap boundaries covered in one arena.
    for index,(page,expected) in enumerate(p['pages'].items()):
        list.__setitem__(m,CURPAGE,index);list.__setitem__(m,CACHESLOT,index%8)
        invoke(cpu,'DecodePage',oracle=False)
        assert bytes(m[0xa000+(index%8)*256:0xa100+(index%8)*256])==expected,('Decoded page',page)
    rows=[];all_kit=set();periods=set();audible_clamps=0
    for slot,cue in enumerate(SLOTS):
        m=Memory(p);cpu=C.NesMPU(memory=m)
        list.__setitem__(m,0x72de,8)
        for a in range(256):list.__setitem__(m,a,(a*73+slot)&255)
        list.__setitem__(m,0x101+(slot>=7),1<<(slot%7))
        tick0=m.ticks
        cold=invoke(cpu)
        expected_cue=3 if slot==13 else cue
        assert m[SOURCE_CUE]==expected_cue and m[0x727d]==26
        horizon=(C.profile(expected_cue)[0]['ticks']+32 if full else 384)
        if slot==7:horizon=128
        peak=0;cost=0;warm_misses=0;digest=sha256();writes=0
        for frame in range(horizon):
            for a in range(0x72aa,0x72ba):list.__setitem__(m,a,0)
            was=m.misses
            cycles=invoke(cpu)
            if frame>=32:
                peak=max(peak,cycles);cost+=cycles;warm_misses+=m.misses-was
            for a,v in m.actual:digest.update(bytes((a&255,v)));writes+=1
            digest.update(b'\xff')
            if m[VALID]:all_kit.add((m[0x4012],m[0x4013]))
            for ch in (0,4,8):
                if m[0x72ac+ch] or m[0x72ad+ch]:
                    source=m[RAW+2+ch]+256*(m[RAW+3+ch]&7)
                    expect=min(2047,source+(((source+1)*313+2048)>>12))
                    actual=m[0x7284+ch]+256*(m[0x7285+ch]&7)
                    assert actual==expect,('Converted pitch',slot,frame,ch,source,actual,expect)
                    periods.add(source)
                    if source+(((source+1)*313+2048)>>12)>2047:
                        enabled=m[RAW+21] & (1<<(ch//4))
                        gain=m[RAW+ch]&15 if ch!=8 else m[RAW+8]&127
                        audible_clamps+=bool(enabled and gain)
        step=19669 if slot in (6,13) else 2628
        expected_ticks=min(96,(horizon+1)+((horizon+1)*step>>16)) if slot==7 else (horizon+1)+((horizon+1)*step>>16)
        assert m.ticks-tick0==expected_ticks,('Cadence',slot,m.ticks-tick0,expected_ticks)
        # A paused request remains pending and no source/private audio state
        # changes; resume consumes it, then negative-area stop retires sound.
        list.__setitem__(m,0x777,1)
        list.__setitem__(m,0x101,1)
        state=bytes(m[0xdc00:0xdf00]);ticks=m.ticks
        invoke(cpu)
        assert bytes(m[0xdc00:0xdf00])==state and m.ticks==ticks and m[0x101]==1 and not m.hardware
        list.__setitem__(m,0x777,0);invoke(cpu)
        list.__setitem__(m,0x101,128);invoke(cpu)
        assert not m[ACTIVE] and not m[0x4015] and not m[0x72e5] and not m[0x72e6]
        row=dict(slot=slot,name=NAMES[slot],cue=expected_cue,frames=horizon,
                 cold_host_cycles=cold,warm_peak_cycles=peak,warm_mean_cycles=round(cost/max(1,horizon-32),2),
                 warm_cache_misses=warm_misses,source_ticks=m.ticks-tick0,
                 ordered_source_APU_writes=writes,source_APU_SHA256=digest.hexdigest())
        rows.append(row);print(json.dumps(row),flush=True)
    # Keep the real cache across all family transitions. Hurry must retain the
    # selected area instead of unconditionally selecting the ground theme.
    m=Memory(p);cpu=C.NesMPU(memory=m)
    for area in range(5):
        list.__setitem__(m,0x101,1<<area);invoke(cpu)
        for _ in range(16):invoke(cpu)
        list.__setitem__(m,0x102,64);invoke(cpu)
        assert m[SOURCE_CUE]==SLOTS[area] and m[SLOT]==13
        for _ in range(64):invoke(cpu)
    return dict(passed=True,rows=rows,decoded_pages=len(p['pages']),kit_attacks=sorted(all_kit),
                sampled_source_period_range=[min(periods),max(periods)],
                audible_pitch_clamp_writes=audible_clamps,all5_hurry_area_return_and_warm_crosscue_transitions=True,
                source_ordered_APU_AY_banks_and_all_projected_state_exact=True,
                actual_resident_E110_writer_and_kit_bound=True,
                pause_resume_stop_SP_and_entire_ZP_passed=True)


def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--full',action='store_true');args=ap.parse_args()
    p=package()
    print('Shared package',p['archive_bytes'],p['archive_capacity'],p['addon']['used'],flush=True)
    result=dict(passed=True,source_ROM_SHA256=S.SHA,source_recipe_SHA256=sha256(Path(__file__).read_bytes()).hexdigest(),
                package_bytes=16384,banks_SHA256=[sha256(b).hexdigest() for b in p['banks']],
                entry=p['entry'],slots=SLOTS,unique_music_cues=CUES,
                archive_bytes=p['archive_bytes'],archive_capacity=p['archive_capacity'],
                decoded_cache_pages=CACHE_COUNT,source_score_pages=len(p['pages']),
                source_only_no_ROM_or_shared_file_writes=True,
                qualification=qualify(p,args.full),native_integration_qualified=False)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
