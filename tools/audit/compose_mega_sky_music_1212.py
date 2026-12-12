"""Sky bonus reuses the two looping MM2 Get Weapon channels in the mounted bank."""
import run_legacy_area_music_1211 as Legacy

ROOT,H,Joint,PARENT=Legacy.C.ROOT,Legacy.C.H,Legacy.C.Joint,Legacy.PIN
# The two wrappers have the same area selector. Change only the C12 copy.
AREA=bytes.fromhex('a0000ab020a0050ab01ba0090ab016a0010ab011a0040ab00ca0020ab007a0030ab002a0018ca36a8ca46a')
SONGS=bytes.fromhex('ff0000070b0d150f170a41')
OFFSET=103372
CHANGE=OFFSET+16
SKY=8
SELECT=(1,3,2,4,SKY)


def apply_tables(raw,undo=False):
    selector=bytearray(AREA)
    if undo:selector[16]=SKY
    assert (OFFSET-16)//8192==12 and raw[OFFSET:OFFSET+len(AREA)]==selector
    assert raw[104957:104957+len(SONGS)]==SONGS and SONGS[SKY]==23
    # Original bank9 track header: pulse pointers both null, triangle and noise active.
    at=0x12a60+2*SONGS[SKY]
    assert raw[at:at+2]==b'\x99\xb4'
    pos=16+9*8192+0x1499
    assert raw[pos+1:pos+5]==bytes(4) and all(raw[pos+j]==0xb4 for j in (6,8))
    return raw[:CHANGE]+bytes((1 if undo else SKY,))+raw[CHANGE+1:]


def compose(raw):
    assert H(raw)==PARENT
    return apply_tables(raw)


def inverse(image):
    raw=apply_tables(image,True)
    assert H(raw)==PARENT and compose(raw)==image
    return raw
