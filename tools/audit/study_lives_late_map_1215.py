"""Private timing probe only. Normal initial screens, no production install."""
import study_lives_map_init_1215 as Map
import study_lives_strides_1215 as Stride

F=Map.F
PORTRAIT=bytes.fromhex('ad0260c90690138d6a01a9d48d6c01a9b88d6d01a9ce205a0160c90390138d6a01a91c8d6c01a9ab8d6d01a9d2205a0160c902d0138d6a01a9908d6c01a9be8d6d01a9df205a0160c901d0208d6a01a9638d6c01a9a18d6d01a9c2205a0160')

def offset(addr):return 16+3*8192+addr-0xa000

def program(tail=False):
    # Nonzero owner enters with X=38. Preserve Y (also used by raw4).
    targets=bytes.fromhex('63901c1c1cd4 a1beabababb8 c2dfd2d2d2ce')
    table=0xb3de-len(targets)
    source='''lda $6002
 beq $b3eb
 sta $016a
 cmp #6
 bcc Index
 lda #6
Index:
 tax
 lda Low,x
 sta $016c
 lda High,x
 sta $016d
 lda Bank,x
 ldx #56
 cmp #1
 jsr $015a
 rts
MapClear:
 lda $6002
 beq Done
 lda #0
 tax
Loop:
 sta $6051,x
 sta $6151,x
 sta $6251,x
 sta $6351,x
 sta $6451,x
 sta $6551,x
 sta $6651,x
 sta $6751,x
 sta $6771,x
 inx
 bne Loop
Done:
 rts'''
    if tail:
        source=source.replace(' cmp #1\n jsr $015a\n rts',' sec\n jmp $015a').replace('Done:\n rts','Done:\n jmp $b688')
    code,lab=F.assemble(source,0xb37f,dict(Low=table-1,High=table+5,Bank=table+11))
    assert len(code)+len(targets)==len(PORTRAIT),(len(code),len(targets))
    return code+targets,lab

def changes():
    code,lab=program()
    old=F.OLD[0xb2bf-0xb298:]
    top,labels=F.assemble('''jsr MapClear
 jsr $b688
 jmp $b661
Setup:
 lda $0747
 pha
 lda $075b
 pha
 ldx $6002
 bne Skip
 stx $075b
Skip:
 nop''',0xb2bf,lab)
    assert len(top)==len(old) and labels['Setup']==0xb2c8
    return [(offset(0xb37f),PORTRAIT,code),
            (offset(0xb2bf),old,top),
            (F.TABLE,b'\xc7\xb2',b'\xc8\xb2'),
            (Map.AT,F.P.Clear.program(),Map.code()),Stride.blocks()[2]]

def transform(raw,reverse):
    data=bytearray(raw)
    for at,old,new in changes():
        assert len(old)==len(new)
        assert data[at:at+len(old)]==(new if reverse else old),hex(at)
        data[at:at+len(old)]=old if reverse else new
    return bytes(data)

def compose(raw):return transform(raw,False)
def inverse(image):return transform(image,True)

if __name__=='__main__':
    raw=Map.T.B.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    print(Map.T.H(image),program()[1])
