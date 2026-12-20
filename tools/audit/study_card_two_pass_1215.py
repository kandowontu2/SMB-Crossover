"""Private split-screen fill timing trial. Audit PPU latch before use."""
import study_lives_fill_1215 as f


def change(raw,reverse):
    edits=[
        (f.TABLE, 'c9b2c1b2','c6b2c0b2'),
        (f.AT-13,'2090b2a9208d0620a9008d0620' + f.program()[:41].hex() + 'a90020a3b34c61b6',
         'd002a9208d0620a9008d0620' + f.program()[:41].hex() + '20a3b34c61b6208db2')]
    data=bytearray(raw)
    for at,a,b in edits:
        a,b=bytes.fromhex(a),bytes.fromhex(b)
        if reverse:
            a,b=b,a
        assert len(a)==len(b) and data.startswith(a,at),hex(at)
        data[at:at+len(a)]=b
    return bytes(data)


def compose(raw):
    return change(raw,False)


def inverse(image):
    return change(image,True)
