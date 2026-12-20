"""Isolate the grouped reset from changes to scheduling and music."""
import study_lives_reset_parallel_1215 as reset

def replace(raw,reverse):
    data=bytearray(raw)
    for bank in (109,110,127):
        offset=16+8192*bank+0x410
        a=reset.Old.program() if bank==127 else reset.Old.OLD
        b=reset.program()
        if reverse:
            a,b=b,a
        assert len(a)==len(b)==45 and data[offset:offset+45]==a
        data[offset:offset+45]=b
    return bytes(data)

def compose(raw):
    return replace(raw,False)

def inverse(image):
    return replace(image,True)

if __name__=='__main__':
    raw=reset.Old.C.Lives.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    saved=[]
    for y in range(256):
        old,cost=reset.Old.test(reset.Old.OLD,y)
        current,base=reset.Old.test(reset.Old.program(),y)
        before,after=reset.test(y)
        assert old==current and base==before and after<base<cost
        saved.append((cost-after,base-after))
    print(reset.Old.C.H(image),min(saved),max(saved))
