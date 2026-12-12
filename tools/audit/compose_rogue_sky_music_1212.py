"""Trial a fifth Rogue Dawn area using existing world songs, entirely in A63."""
from functools import lru_cache
import compose_mario_native_music_1211 as Old

ROOT,H,ROM=Old.ROOT,Old.H,Old.ROM
PARENT='f1574e42292dad7bd9d22ac365419ddb1b649a1965d2c21c2152ac619973a630'
WORLDS=(1,0,3,1,0,3,1,0,3)


@lru_cache(None)
def program():
    p=Old.program()
    cloud=Old.T.W.address(Old.T.W.Symbols.bundle(),'CloudTypeOverride')
    source=p['source']
    # LDA #$82 sets N and clears Z. The following STA cannot change either.
    source=Old.one(source,' lda #$82\n sta GuestAudioCharacter\n jmp Stable',
                   ' lda #$82\n sta GuestAudioCharacter\n bne Stable')
    # On the fall-through of BNE after AND #1, A/N/Z already represent zero.
    source=Old.one(source,' and #1\n bne Done\n lda #0\n sta RdsCommit',
                   ' and #1\n bne Done\n sta RdsCommit')
    # ColdBusy writes A=0 to the three ports, preserving Z throughout.
    source=Old.one(source,' sta $4011\n jmp Done',' sta $4011\n beq Done')
    # Area 1 alone uses the world table. The level header stores 0 for
    # ordinary scenery or 3 for clouds. Two shifts zero the accumulator
    # and leave cloud bit 1 in carry. World eight uses an explicit ninth entry.
    source=Old.one(source,''' sta RdaZpState
 plp
 ldx AreaType
 lda AreaTheme,x
 cpx #1
 bne Compare
 ldx WorldNumber
 lda WorldTheme,x
Compare:''',''' sta RdaZpState
 ldx AreaType
 lda AreaTheme,x
 bpl RestoreStatus
 lda $%04x
 lsr a
 lsr a
 adc WorldNumber
 tax
 lda WorldTheme,x
RestoreStatus:
 plp
Compare:'''%cloud)
    source=Old.one(source,'AreaTheme:.byte 4,0,2,5','AreaTheme:.byte 4,$80,2,5')
    source=Old.one(source,'WorldTheme:.byte 1,0,3,1,0,3,1,0','WorldTheme:.byte 1,0,3,1,0,3,1,0,3')
    source=Old.one(source,'.byte $ea ; one source-funded unused byte','')
    asm=Old.assemble(source,{'AUDIO':(Old.START,Old.END-Old.START)})
    new=asm['images']['AUDIO']
    assert len(new)==len(p['new'])==407 and new[-9:]==bytes(WORLDS)
    assert asm['symbols']['RdsNmiGate']==Old.START
    assert asm['symbols']['CommitContext']==p['symbols']['CommitContext']-4
    return dict(old=p['new'],new=new,source=source,cloud=cloud,symbols=asm['symbols'],
                old_symbols=p['symbols'],constants=p['constants'])


def apply(raw,reverse=False):
    p=program()
    lo=Old.off(Old.START);hi=Old.off(Old.END)
    a,b=p['old'],p['new']
    if reverse:a,b=b,a
    assert raw[lo:hi]==a
    return raw[:lo]+b+raw[hi:]


def compose(raw):
    assert H(raw)==PARENT
    return apply(raw)


def inverse(image):
    raw=apply(image,True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw
