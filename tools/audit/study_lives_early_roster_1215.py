"""Private scheduling trial only. Monitor the menu-to-reset RAM lifetime."""
import study_lives_late_fill_1215 as Base
import study_lives_inventory_1215 as Inventory

def blocks():
    # 205 iterations over six spans. Endpoints $7DA0 and $6F36 inclusive.
    first,_=Base.F.assemble('''lda #0
 ldy #51
Loop:
 sta $7c03,y
 sta $7ca1,y
 sta $6bd3,y
 sta $6ca0,y
 sta $6d6d,y
 sta $6e37,y
 iny
 bne Loop
 sec
 ror $073f
''',0xa200)
    second,_=Base.F.assemble('''lda #0
 tay
 bit $073f
 bmi Ready
Loop:
 sta $6c06,y
 sta $6d06,y
 sta $6e06,y
 sta $6e37,y
 iny
 bne Loop
Ready:
 ldx #111
 stx $04
 ldx #55
 stx $03
 sec''',0xb4af)
    at,_,old=Base.L.Stride.blocks()[2]
    assert len(first)<=31 and len(second)<=32
    return [(Inventory.AT,Inventory.OLD,first.ljust(31,b'\xea')),
            (at,old,second.ljust(32,b'\xea'))]

def transform(image,reverse):
    data=bytearray(image)
    for at,a,b in blocks():
        assert data[at:at+len(a)]==(b if reverse else a)
        data[at:at+len(a)]=a if reverse else b
    return bytes(data)

def compose(raw):return transform(Base.compose(raw),False)
def inverse(image):return Base.inverse(transform(image,True))
