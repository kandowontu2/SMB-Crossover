"""Reorder complete compressed score pages inside the two original extents."""
import study_gimmick_lives_prewarm_1215 as P


def unpack(data, pos):
    start = pos
    result = bytearray()
    while len(result) < 256:
        token = data[pos]
        pos += 1
        if token < 128:
            result.extend(data[pos:pos+token+1])
            pos += token+1
        else:
            distance = data[pos]
            pos += 1
            assert 0 < distance <= len(result)
            for _ in range(token-125):
                result.append(result[-distance])
    assert len(result) == 256
    return bytes(result), bytes(data[start:pos])


def pages(data):
    return [unpack(data, data[0x3a47+i]+256*data[0x3a88+i]-0xa000) for i in range(65)]


def layout(data, order):
    original = pages(data)
    output = bytearray(data)
    cursors = [0x800, 0x2f00]
    ends = [0x2000, 0x3600]
    for start, end in zip(cursors, ends):
        output[start:end] = bytes(end-start)
    assert sorted(order) == list(range(65))
    for i in order:
        blob = original[i][1]
        bank = int(cursors[0]+len(blob) > ends[0])
        pos = cursors[bank]
        cursors[bank] += len(blob)
        if cursors[bank] > ends[bank]:
            return
        output[pos:cursors[bank]] = blob
        output[0x3a47+i] = pos & 255
        output[0x3a88+i] = 0xa0+(pos >> 8)
    assert pages(output) == original
    return bytes(output)


ORDER = [43,22,44,13,10,8,32,30,59,11,25,64,27,37,24,3,9,23,45,40,26,35,38,33,17,52,34,49,29,47,61,53,48,51,31,55,63,46,19,50,20,28,18,56,21,57,16,15,62,4,36,42,2,0,6,5,39,54,7,14,41,58,12,1,60]
BASE = '5217814e79b396feb2e1a0867e6d88045b594d4ec2a1273a56d9edaa6ff49099'


def compose(raw):
    assert P.H(raw) == BASE
    banks, _ = P.prototype(raw)
    data = b''.join(banks)
    # Prove that the original packing uses only the two declared extents.
    original = sorted(range(65), key=lambda i: (data[0x3a88+i],data[0x3a47+i]))
    assert layout(data, original) == data
    target = layout(data, ORDER)
    encoded = b''.join(P.G.F.encode(target[i:i+8192]) for i in (0,8192))
    assert len(encoded) == 10936
    source = object.__new__(P.G.Source)
    source.raw = raw
    source.page, source.start = 672, 960
    source.remaining = source.consumed = 0
    source.parts = []
    for _ in range(10933):
        source.fetch()
    assert not source.remaining and len(source.parts) == 58
    image = bytearray(raw)
    for page, start, old in source.parts:
        at = P.G.CHR + page*1024 + start
        size = 1020-start
        assert old == size or (page,start,old)==(786,960,57)
        image[at:at+2] = size.to_bytes(2,'little')
        image[at+4:at+4+size] = encoded[:size]
        encoded = encoded[size:]
    assert not encoded and len(image)==len(raw)
    return bytes(image)


if __name__ == '__main__':
    from unittest.mock import patch
    import qualify_gimmick_lives_prewarm_positive_1215 as Q
    raw = P.Binding.ROM.read_bytes()
    image = compose(raw)
    print(P.H(image), flush=True)
    observe, _ = Q.observer()
    expected = layout(b''.join(P.prototype(raw)[0]),ORDER)
    hashes = (P.H(expected[:8192]),P.H(expected[8192:]))
    with patch.object(P.Binding,'PIN',P.H(image)), patch.object(P.G,'OLD_BANKS',hashes):
        bus, report = observe(image)
    print([(r['page'],r['phase'],r['cycles']) for r in report['decode_calls']])
    print(report['extra_idle_Main_NMI_cycles'])
