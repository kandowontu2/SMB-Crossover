"""Restore the shared B2C7 palette entry and both public task vectors."""
import study_lives_fill_1215 as f


def change(image, reverse):
    data=bytearray(image)
    at=f.AT+41
    old=bytes.fromhex('a90020a3b34c61b6ad470748ad5b0748ae0260d0038e5b07')
    new=bytes.fromhex('20a3b34c61b6ad470748ad5b0748a900ae0260d0038d5b07')
    assert data.startswith(bytes.fromhex('ad0260'),f.AT+0xb3a3-0xb298)
    for bank,off in ((111,0x1f98),(121,0x1cc0)):
        assert data.startswith(bytes.fromhex('a9c78d6c01a9b28d6d01a983205a01'),16+bank*8192+off)
    for start,left,right in ((at,old,new),(f.TABLE,b'\xc9\xb2',b'\xc7\xb2')):
        if reverse:
            left,right=right,left
        assert len(left)==len(right) and data.startswith(left,start)
        data[start:start+len(right)]=right
    return bytes(data)


def compose(raw):
    return change(raw,False)


def inverse(image):
    return change(image,True)
