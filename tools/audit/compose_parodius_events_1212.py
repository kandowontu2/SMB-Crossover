"""Extend only Parodius lifecycle cues using its installed complete native score.

Source-owned dead ingress filter stores the longer cue table. Every other
entry PC, core byte, score byte, mapper bridge and host family stays literal.
"""
from functools import lru_cache
import compose_ff_transport_1212 as Current

ROOT,H,ROM,off=Current.ROOT,Current.H,Current.ROM,Current.off
PARENT='07a763da6d487780ecdfbe081d57ec534e84dde1c3a547a7d2c0f9c0818b065b'
NAMES=('OCTOPUS','TWINBEE','PENTAROU')
# Intro uses the original Power Meter Select. Star uses the Bonus Area theme;
# SMB-specific win/hurry contexts reuse source material as documented choices.
OTHERS=bytes((0x5e,0x72,0x6a,0x7a,0x4a,0x7a,0x92,0x96,0x9a,0x9a,0x7e))
ROLES=('ground','water','underground','castle','bonus','intro','star','die','game_over','win','win_castle','hurry')
TRACKS=tuple((v,*OTHERS)for v in(0x52,0x56,0x5a))


@lru_cache(None)
def program():return Current.Base.Fast.program()


def records(raw,p=None):
    p=p or program();s=p['symbols'];instructions=p['a']['instructions']
    code=[r for r in instructions if s['JPaPre']<=r['pc']<s['JPaContinue']]
    heads=[r for r in code if r['op']=='LDA'and r.get('operand')==s['EventMusicQueue']]
    assert len(heads)==1
    start=heads[0]['pc'];end=s['JPaContinue']
    assert end-start>=3+len(OTHERS)
    for r in instructions:
        if r['op']not in('JMP','JSR','BEQ','BNE','BCC','BCS','BPL','BMI','BVC','BVS'):continue
        if start<=r['pc']<end:continue
        assert not start<r.get('operand',0)<end,('Incoming edge into retired filter',r)
    operand=[r for r in instructions if r['op']=='LDA'and r.get('operand')==s['JPaOthers']-1]
    assert len(operand)==1 and operand[0]['mode']=='abx'
    rows=[]
    def add(pc,data,role):
        at=off(102,pc);rows.append(dict(bank=102,PC=pc,offset=at,before=bytes(raw[at:at+len(data)]),after=bytes(data),role=role))
    # No fall-through into the new data: this JMP is after the valid variant
    # and gameplay checks and before all original event/area filtering.
    blob=b'\x4c'+s['JPre'].to_bytes(2,'little')+OTHERS
    add(start,blob,'All twelve Parodius cues and source-owned table')
    add(operand[0]['pc']+1,(start+2).to_bytes(2,'little'),'Expanded indexed cue table')
    for row in rows:
        pc=row['PC'];n=len(row['before'])
        matching=[(blob,Current.Base.Host.SLOTS[k][0])for k,blob in p['a']['images'].items()
            if Current.Base.Host.SLOTS[k][0]<=pc and pc+n<=Current.Base.Host.SLOTS[k][0]+len(blob)]
        assert len(matching)==1
        blob,base=matching[0];assert row['before']==bytes(blob[pc-base:pc-base+n])
        # The source instruction/operand being changed must be in the actual
        # current bank, never an opportunistically similar byte pattern.
        if pc==start:assert row['before'][:3]==b'\xad'+s['EventMusicQueue'].to_bytes(2,'little')
        else:assert row['before']==(s['JPaOthers']-1).to_bytes(2,'little')
    return tuple(rows)


def apply(raw,rows,reverse=False):return Current.apply(raw,rows,reverse)


def compose(raw):
    assert H(raw)==PARENT
    return apply(raw,records(raw))


def inverse(image):
    # Reconstruct the two source preimages directly from the assembled host.
    p=program();original=bytearray(image)
    for row in records_from_source(p):
        at=row['offset'];assert image[at:at+len(row['after'])]==row['after']
        original[at:at+len(row['before'])]=row['before']
    assert H(original)==PARENT and compose(original)==image
    return bytes(original)


def records_from_source(p):
    raw=bytearray(2097168)
    for name,blob in p['a']['images'].items():
        start=Current.Base.Host.SLOTS[name][0]
        raw[off(102,start):off(102,start)+len(blob)]=blob
    return records(raw,p)


def parent():
    raw=ROM.read_bytes();return raw if H(raw)==PARENT else inverse(raw)
