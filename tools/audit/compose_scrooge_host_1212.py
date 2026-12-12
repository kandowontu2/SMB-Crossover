"""Route Scrooge area cues to the new MMC5 player and preserve event cues.

The previous Amazon capture had seven intro and seven loop roots. They
serve no other registered family. Redirect those legacy defaults to the
already shared hurry pair before allocating any part of the old captures.
The new player handles all seven Scrooge requests, including intro and Star.
"""
from functools import lru_cache
from pathlib import Path
from collections import Counter
import json
import compose_pit_fast_1212 as Pit
import study_scrooge_native_1212 as Source
from verify_native_relocation import NesMPU

ROOT,H,ROM,off,Joint,one=Pit.ROOT,Pit.H,Pit.ROM,Pit.off,Pit.Joint,Pit.one
PARENT='87fc96a965f63c8fa6df511476916fa3cf354eb1c9970e527a1c2d2401cd7bf0'
NAME='SCROOGE MCDUCK'
ROLES=Pit.ROLES+('intro','star')
SONGS=('The Amazon','Transylvania','African Mines','The Himalayas','The Moon')
TRACKS=(0,3,2,1,4,0,4)
OUT=ROOT/'build/scrooge-host-1212/receipt.json'
# The core and its entry points are validated again by the final composer.
INIT,PLAY=0xc797,0xc7c4
BRIDGE=0xf6ce
SLOTS=Pit.Prior.SLOTS
MUSIC=ROOT/'docs/qa/pit-space-1212.json'


def source_order():
    raw=Source.SOURCE.read_bytes()
    assert H(raw)==Source.EXPECTED
    data=raw[16:]
    # Original stage labels use tile zero for both O and zero.
    def tiles(name):
        return bytes(0x24 if c==' 'else 0 if c=='O'else ord(c)-55 for c in name.upper())
    header=bytes(v for name in SONGS for v in [len(name.ljust(11))-1,*tiles(name.ljust(11))])
    pos=data.index(header)
    assert data.count(header)==1
    # Five-stage wrap, preserved stage index passed to the music request
    # routine and the queue drained in the fixed-bank sound tick.
    for pc,code in ((0xd738,'a5f61879a6d8c90590041879a7d885f6'),
                    (0xd9ca,'a5f6482052f768a8'),(0xe382,'a5f62052f7'),
                    (0xf752,'85c58600a6c68501b5c8c988d00aa50195c8'),
                    (0xc124,'2003804c10c1200080')):
        a=pc+0x10000
        assert data[a:a+len(bytes.fromhex(code))]==bytes.fromhex(code),hex(pc)
    assert data[0x1d8a6:0x1d8aa]==bytes((255,5,1,251))
    return dict(source=Source.EXPECTED,label_table=pos+16,order=list(SONGS),
                stage_index=0xf6,queue=0xf752,calls=[0xd9cd,0xe384],drain=0xc124)


def change(bank,pc,prior,new,role):
    assert len(prior)==len(new)
    return dict(bank=bank,PC=pc,offset=off(bank,pc),before=bytes(prior),after=bytes(new),role=role)


def gate():
    # Use six of seven NOPs after the unconditional event-setup jump.
    # Other entries return through the exact previous lower-bank gate.
    old=Pit.Base.Gate.NEW
    # Branch over JMP old ($99fe), then map A102 and land at BE60.
    new=bytes.fromhex('ad0260c906f00bc90cf007c912f0034cfe99a9e64cf1c8')
    return (change(38,0xdfe8,old,new,'Three early families'),
            change(38,0xc8f1,b'\xea'*6,bytes.fromhex('8d15514c60be'),'Direct A102 relay'))


@lru_cache(None)
def retirement():
    q=Joint.authority()
    places={r['id']:r for r in q['packing']['placements']}
    used={r['id']:r['uses']for r in q['records']}
    rows=[]
    for table,(old,new) in enumerate(((29,0),(47,38))):
        assert used[old]==[dict(family=12,role=i,table=table)for i in range(7)]
        assert dict(family=12,role=6,table=table+2)in used[new]
        rows.append(change(38,0xc000+63*table+42,bytes([old])*7,bytes([new])*7,'Retire private area selectors'))
        # Retire descriptor pointers too, so a stale ID is still safe.
        def meta(record):
            bank,pc=places[record]['new_root']
            return (bank,pc&255,pc>>8)
        for i,(x,y)in enumerate(zip(meta(old),meta(new))):
            if x!=y:rows.append(change(38,0xc0fc+66*i+old,[x],[y],'Retire stale descriptor'))
    return tuple(rows)


# Call while E43 is pinned. The C49 player restores A102 before returning.
E_SOURCE='''
.segment "SC_BRIDGE"
JScCall:
lda CurrentBankC
pha
lda #$b1
sta $5116
lda JMode
cmp #12
bne JScTick
lda JParam
jsr ScNativeInitTrack
jmp JScReturn
JScTick:
jsr ScNativePlay
JScReturn:
pla
sta $5116
rts
'''

HOST='''
JScPre:
lda DarkwingVariant
beq JScCheck
jmp JPre
JScCheck:
lda OperMode
cmp #1
bne JScFallback
lda EventMusicQueue
bne JScFallback
lda AreaMusicQueue
bmi JScFallback
bne JScStart
lda XgAudioCharacter
cmp #12
beq JScLegacy
JScStart:
jmp JPre
JScFallback:
lda XgAudioCharacter
cmp #$f7
bne JScLegacy
jmp JPaRelease
JScLegacy:
jmp JPaOldCall

JInitSc:
ldx JParam
lda JScTracks,x
sta JParam
lda #12
sta JMode
jsr JScCall
jmp JInitDone
JScPlay:
lda #13
sta JMode
jsr JScCall
jmp JPlayReturn
JScTracks:
'''


@lru_cache(None)
def program():
    base=Pit.program()
    s=dict(base['symbols'],ScNativeInitTrack=INIT,ScNativePlay=PLAY)
    asm=Joint.Kirby.V1.assemble
    e=asm(Joint.declarations(s)+E_SOURCE,{'SC_BRIDGE':(BRIDGE,0xf700-BRIDGE)})
    s.update(e['symbols'])
    a=base['sources']['a']
    a=one(a,'lda DarkwingVariant\nbeq JDwNotType','lda DarkwingVariant\nbeq JScType')
    a=one(a,'JDwNotType:\n','JScType:\nlda #$f7\nsec\nrts\nJDwNotType:\n')
    a=one(a,'JPaOriginalE:\nlda #$ed','''JPaOriginalE:
cmp #12
bne JOlderE
lda DarkwingVariant
bne JOlderE
lda #$ab
bne JPaCommitBank
JOlderE:
lda #$ed''')
    a=one(a,'JInitDw:\nlda #0','JInitDw:\nlda DarkwingVariant\nbne JDwStart\njmp JInitSc\nJDwStart:\nlda #0')
    a=one(a,'beq JPiPlay\nlda #7','beq JPiPlay\nlda DarkwingVariant\nbeq JScPlay\nlda #7')
    a=one(a,'beq JDwMenuReject\nlda #$f5','beq JScMenu\nlda #$f5')
    a=one(a,'JDwMenuReject:\njmp JNotOwner','JScMenu:\nlda #$f7\njmp JMenuTag')
    a=one(a,'JDwTracks:',HOST+Pit.Core.emit(TRACKS)+'JDwTracks:')
    a=one(a,'beq JPiPre\nlda VvVariant','beq JPiPre\ncmp #12\nbne JPaCheck\njmp JScPre\nJPaCheck:\nlda VvVariant')
    a=one(a,'JPaLegacy:\nlda SelectedCharacter\ncmp #6\nbeq JPaOther','JPaLegacy:\nlda SelectedCharacter\ncmp #18\nbne JPaOther')
    compiled=asm(Joint.declarations(s)+a,SLOTS)
    s.update(compiled['symbols'])
    for k in ('JEntry','JPre','JStatus','JUniversal','JPaPre'):
        assert s[k]==base['symbols'][k]
    return dict(base,a=compiled,symbols=s,sources=dict(base['sources'],a=a,sc_bridge=E_SOURCE),sc_bridge=e)


@lru_cache(None)
def host_rows():
    rows=[]
    for k,blob in program()['a']['images'].items():
        pc,cap=SLOTS[k]
        prev=Pit.program()['a']['images'][k]
        if prev==blob:continue
        assert len(blob)<=cap
        before=bytes(prev)
        if len(blob)>len(prev):
            before+=Joint.source_music(off(102,pc)+len(prev),len(blob)-len(prev))
        rows.append(change(102,pc,before,bytes(blob).ljust(len(before),b'\xea'),k))
    bridge=program()['sc_bridge']['images']['SC_BRIDGE']
    before=Pit.Area.Core.preimage(43,BRIDGE,len(bridge))
    rows.append(change(43,BRIDGE,before,bridge,'Scrooge E43 bridge'))
    return tuple(rows)


def plan(raw):
    assert H(raw)==PARENT
    rows=tuple(sorted((*host_rows(),*retirement(),*gate()),key=lambda r:r['offset']))
    assert all(r['offset']+len(r['after'])<=t['offset']for r,t in zip(rows,rows[1:]))
    assert raw[off(38,0xc8ee):off(38,0xc8f8)]==bytes.fromhex('4cf8c8')+b'\xea'*7
    for r in rows:
        at=r['offset'];before=r['before']
        assert raw[at:at+len(before)]==before,(r['role'],hex(r['PC']),next(i for i,v in enumerate(before)if raw[at+i]!=v))
    return rows


if __name__=='__main__':
    print(source_order(),flush=True)
    p=program()
    print({k:len(b)for k,b in p['a']['images'].items()},len(p['sc_bridge']['images']['SC_BRIDGE']),flush=True)
    print([(r['role'],hex(r['PC']),len(r['after'])) for r in plan(ROM.read_bytes())])
