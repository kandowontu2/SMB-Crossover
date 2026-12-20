"""Search and independently verify lossless Mr Gimmick page orders in memory."""
import subprocess
import study_gimmick_lives_prewarm_1215 as warm


def page(data, start):
    out = bytearray()
    i = start
    while len(out) < 256:
        token = data[i]
        i += 1
        if token < 128:
            out.extend(data[i:i+token+1])
            i += token+1
        else:
            assert 0 < data[i] <= len(out)
            for _ in range(token-125):
                out.append(out[-data[i]])
            i += 1
    assert len(out) == 256
    return data[start:i], bytes(out)


def offsets(data):
    return [data[0x3a47+i]+256*data[0x3a88+i]-0xa000 for i in range(65)]


def search():
    banks, info = warm.prototype(warm.Binding.ROM.read_bytes())
    data = b''.join(banks)
    starts = offsets(data)
    order = sorted(range(65), key=starts.__getitem__)
    pages = [page(data, p) for p in starts]
    assert min(p for p in starts if p>=8192)==0x2f00
    words = list(data)
    clean = bytearray(data)
    for i,p in enumerate(starts):
        n = len(pages[i][0])
        words.extend((p,n,order[i]))
        clean[p:p+n] = bytes(n)
    result = subprocess.check_output(['build/gimmick-order-1215/search.exe'],
                                     input=' '.join(map(str,words)), text=True)
    first,best,*winner = map(int,result.split())
    assert first == sum(info['new_encoded_bytes']), first
    assert sorted(winner)==list(range(65))
    pos = 2048
    for i in winner:
        blob = pages[i][0]
        if pos<=8192 and pos+len(blob)>8192:
            pos = 0x2f00
        assert pos+len(blob)<=0x3600 and not any(clean[pos:pos+len(blob)])
        clean[pos:pos+len(blob)] = blob
        clean[0x3a47+i] = pos%256
        clean[0x3a88+i] = 0xa0+pos//256
        pos += len(blob)
    assert [page(clean,p) for p in offsets(clean)] == pages
    assert sum(len(warm.G.F.encode(bytes(clean[i:i+8192]))) for i in (0,8192)) == best
    print(first,best,winner)


if __name__ == '__main__':
    search()
