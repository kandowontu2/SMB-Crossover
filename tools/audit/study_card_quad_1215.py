"""Four writes per nametable iteration. Keep the map helper's JSR in place."""
import study_lives_fill_1215 as fill

OLD=bytes.fromhex('a202a0e0a9248d07208d072088d0f7ca300dd0f28a8dae048daf04a020d0e7e88d42078d43074c8b80a900')


def code():
    result,labels=fill.assemble('''ldx #240
 lda #36
Loop:
 sta $2007
 sta $2007
 sta $2007
 sta $2007
 dex
 bne Loop
 tay
 beq Done
 txa
 sta $04ae
 sta $04af
 ldx #16
 bne Loop
Done:
 sta $0742
 sta $0743
 jmp $808b
Top:
 nop''',0xb298)
    assert len(result)==len(OLD) and labels['Top']==0xb2c2
    return bytes(result)


def change(raw,reverse):
    data=bytearray(raw)
    # Task 2 used to load zero immediately before MapClear. Its first
    # instruction reads the owner, including the native zero-owner path.
    assert raw.startswith(bytes.fromhex('20a3b34c61b6'),fill.AT+len(OLD))
    assert raw.startswith(bytes.fromhex('ad0260'),fill.AT+0xb3a3-0xb298)
    for at,a,b in ((fill.AT,OLD,code()),(fill.TABLE+2,b'\xc1\xb2',b'\xc2\xb2')):
        if reverse:
            a,b=b,a
        assert data.startswith(a,at),(hex(at),data[at:at+len(a)].hex())
        data[at:at+len(a)]=b
    return bytes(data)


def compose(raw):
    return change(raw,False)


def inverse(image):
    return change(image,True)


if __name__=='__main__':
    from capture_lives_native_1214 import T
    raw=T.B.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    for task,end in ((0xb279,0xb260),(1,0xb2db),(2,0xb688)):
        for owner in (0,1,4,16,255):
            a,x=fill.test(raw,task,end,owner)
            b,y=fill.test(image,task,end,owner)
            assert a==b,(task,a[:5],b[:5])
            if task==0xb279:
                assert [v for i,v in a[-1] if i==0x2007]==([36]*960+[0]*64)*2
                print(x,y,x-y)
