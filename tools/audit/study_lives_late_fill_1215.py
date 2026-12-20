"""Private paired fill and late map trial, portrait tail call not qualified."""
import study_lives_late_parallel_1215 as Pair
L=Pair.Late
F=L.F

def transform(raw,reverse):
    code,labels=L.program(True)
    top=F.program()
    site=0xb2c3-0xb298
    assert top[site:site+3]==bytes.fromhex('2088b6')
    top=top[:site+1]+labels['MapClear'].to_bytes(2,'little')+top[site+3:]
    data=bytearray(raw)
    for at,a,b in [(L.offset(0xb37f),L.PORTRAIT,code),
                   (F.TABLE,bytes.fromhex('c7b2bfb2'),bytes.fromhex('c9b2c1b2')),
                   (F.AT,F.OLD,top),*L.changes()[-2:]]:
        assert data[at:at+len(a)]==(b if reverse else a)
        data[at:at+len(a)]=a if reverse else b
    return bytes(data)

def compose(raw):return transform(Pair.Reset.compose(raw),False)
def inverse(image):return Pair.Reset.inverse(transform(image,True))
