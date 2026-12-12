"""Different cave, castle and sky selections in the existing Zelda and CV1 wrappers."""
import run_area_music_1211 as Prior

ROOT,H,Joint=Prior.C.ROOT,Prior.C.H,Prior.C.Joint
PARENT=Prior.PIN
LINKS=('LINK','ZELDA II LINK')
CV=('SIMON BELMONT','GRANT','SYPHA','ALUCARD')
HEROES=LINKS+CV
# C26 and C28 at $DD13. Keep pipe intro, Star and all event codes.
# The sky role on Zelda uses the existing ending sequence ($10), which
# also accompanies death. All five area selections are looping requests.
TABLES=(
    (26,bytes.fromhex('0180202001080410400404400400'),bytes.fromhex('0180402010080410400404400400')),
    (28,bytes.fromhex('2a30333c3027424e514b4851483f'),bytes.fromhex('2a30333c3627424e514b4851483f')),
)


def apply_tables(raw,undo=False):
    image=bytearray(raw)
    for bank,old,new in TABLES:
        at=16+bank*8192+0x1d13
        assert len(set(new[:5]))==5 and new[5:]==old[5:]
        if undo:old,new=new,old
        assert raw[at:at+len(old)]==old and raw.count(old)==1
        image[at:at+len(old)]=new
    assert sum(a!=b for a,b in zip(image,raw))==3
    return bytes(image)


def compose(raw):
    assert H(raw)==PARENT
    return apply_tables(raw)


def inverse(image):
    raw=apply_tables(image,True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=Joint.ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)
