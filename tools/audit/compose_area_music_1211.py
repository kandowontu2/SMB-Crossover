"""Use three existing song selectors to separate water from underground.

No new code, score data, mapper changes or runtime cycles in the selector.
The host layouts and all previous constructor hashes stay frozen.
"""
import run_ff_class_music_1211 as Prior

PARENT = Prior.PIN
ROOT, H, Joint, DW = Prior.C.ROOT, Prior.C.H, Prior.C.Joint, Prior.C.Parent
S2 = ('SMB2 MARIO','SMB2 LUIGI','SMB2 TOAD','SMB2 PEACH','IMAJIN','LINA','PAPA','MAMA')
DARKWING = 'DARKWING DUCK'
# (physical bank, CPU address, entire expected table, index to edit, new value)
# Context and explicit cue must agree, including Star expiration.
TABLES = (
    (74,0xbdec,bytes((4,1,4,8)),0,2),
    (74,0xbe48,bytes.fromhex('01040408200410800810040210200080'),1,2),
    (102,0xbad1,bytes((4,6,6,7,11,1,15,12,12,2,2,15)),2,9),
)


def apply_tables(raw, undo=False, dw_table=0xbad1):
    image=bytearray(raw)
    for bank,addr,before,i,value in TABLES:
        if bank==102:
            addr=dw_table
        at=16+8192*bank+(addr&8191)
        expected=bytearray(before)
        if undo:
            expected[i]=value
        assert image[at:at+len(before)]==expected,(bank,hex(addr))
        image[at+i]=before[i] if undo else value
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
