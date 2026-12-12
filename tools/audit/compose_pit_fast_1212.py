"""Shorten the owner check used twice per Darkwing Duck frame."""
from functools import lru_cache
import compose_pit_area_1212 as Base

Core,Area,Prior,Joint=Base.Core,Base.Area,Base.Prior,Base.Joint
H,ROM,ROOT,off,PARENT=Base.H,Base.ROM,Base.ROOT,Base.off,Base.PARENT
NAMES,ROLES,TRACKS,one=Base.NAMES,Base.ROLES,Base.TRACKS,Base.one
TRIAL='f75f55a57e310c0fbb95f5190c5b858b48e57c2b1b75878426b5a52f90706b97'


@lru_cache(None)
def program():
    p=Base.program()
    a=p['sources']['a']
    a=one(a,'cmp RgAudioCharacter\nbne JNotOwner\njmp JOwnerFamily','cmp RgAudioCharacter\nbeq JOwnerFamily')
    a=one(a,'JOwnerFamily:\ncmp #13\nbeq JMenuKirby','JOwnerFamily:\ncmp #13\nbeq JMenuKirby\nbcc JMenuLow')
    a=one(a,'''JMenuOther:
cmp #22
beq JMenuFf
jmp JPaMenuOther
JMenuFf:
lda #$f4
bne JMenuTag''','''JMenuLow:
cmp #12
bne JMenuOther
jmp JDwMenuCheck
JMenuOther:
jmp JPaMenuOther''')
    a=one(a,'JPaMenuOther:\ncmp #6\nbeq JPiMenu\ncmp #12\nbeq JPaMenuDw','''JPaMenuOther:
cmp #22
beq JPaMenuFf
cmp #6
beq JPiMenu''')
    a=one(a,'JPaMenuDw:\njmp JDwMenuCheck','JPaMenuFf:\nlda #$f4\njmp JMenuTag')
    s=dict(p['symbols'])
    asm=Joint.Kirby.V1.assemble(Joint.declarations(s)+a,Prior.SLOTS)
    s.update(asm['symbols'])
    for key in ('JEntry','JPre','JUniversal','JStatus','JPaPre','JPiBridge','JPiReturn'):
        assert s[key]==p['symbols'][key]
    return dict(p,a=asm,symbols=s,sources=dict(p['sources'],a=a))


@lru_cache(None)
def overlay():
    rows=[]
    for k,blob in program()['a']['images'].items():
        pc,cap=Prior.SLOTS[k]
        prev=Base.program()['a']['images'][k]
        if prev==blob:continue
        assert len(blob)<=cap
        before=bytes(prev)
        if len(blob)>len(prev):
            before+=Joint.source_music(off(102,pc)+len(prev),len(blob)-len(prev))
        rows.append(dict(role=k,bank=102,PC=pc,offset=off(102,pc),before=before,after=bytes(blob).ljust(len(before),b'\xea')))
    return tuple(rows)


@lru_cache(None)
def compose(raw):
    orig=Base.compose(raw)
    assert H(orig)==TRIAL
    return Prior.apply(orig,overlay())


def inverse(image):
    orig=Prior.apply(image,overlay(),True)
    assert H(orig)==TRIAL
    raw=Base.inverse(orig)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


if __name__=='__main__':
    import run_pit_openings_1212 as Open
    raw=parent()
    image=compose(raw)
    assert inverse(image)==raw
    print(H(image),flush=True)
    Open.run(image,'candidate',ROOT/'build/pit-fast-openings-1212/receipt.json',('DARKWING DUCK',*NAMES,*[n for n in Open.Open.NAMES if n!='DARKWING DUCK']))
