"""Check installed BGM cold streams without writing ROM or extracting audio."""
from pathlib import Path
import json
from analyze_music_prefetch_staging_1215 import V1, H, in_place

PIN = '0b1a9f9fba9962ea06b8e969d777c16fa64290d84fd373776d6e893ac14cdbcc'


def sunny(data, expected):
    # First decode with independent storage, then with overlapping input.
    for overlap in (False, True):
        out = bytearray(8192)
        start = 8192-len(data)
        out[start:] = data
        bits = pos = 0
        gap = 8192
        dictionary = bytes(out[start:start+16])
        def read(n):
            nonlocal bits
            value = 0
            for i in range(n):
                at = 16 + bits//8
                assert at < len(data)
                byte = out[start+at] if overlap else data[at]
                value |= ((byte >> (bits%8)) & 1) << i
                bits += 1
            return value
        while pos < 8192:
            if read(1):
                token = read(16)
                distance = (token & 255) + ((token >> 4) & 3840)
                count = ((token >> 8) & 15)+3
                assert 0 < distance <= pos
            else:
                value = dictionary[read(4)] if read(1) else read(8)
                distance, count = 0, 1
            for _ in range(count):
                gap = min(gap, start+16+(bits+7)//8-pos)
                assert gap > 0
                out[pos] = out[pos-distance] if distance else value
                pos += 1
        assert 16+(bits+7)//8 == len(data) and H(out) == expected
    return dict(encoded_bytes=len(data),minimum_unread_gap=gap,prefetched_bytes=0,
                output_SHA256=expected,checked_output_positions=pos)


def check(raw):
    assert H(raw) == PIN
    chr_data = raw[V1.CHR:]
    ext = chr_data[493*1024+512:494*1024]
    lower = ext[0xd2:0xea]
    meta = ext[467:491][::-1]
    starts = ext[500:510][::-1]
    rows = []
    for tag in range(1,16):
        if tag < 6:
            stream = V1.Stream(raw,linear={1:308,2:111}.get(tag,476)*1024)
            double = tag != 2
        else:
            entry = starts[tag-6]
            stream = V1.Stream(raw,lower,meta,entry & 127)
            double = bool(entry & 128)
        for bank in range(5,7 if double else 6):
            if bank == 6 and tag in (3,4,5):
                i = tag-3
                stream.linear = (256+ext[499-i])*1024+256*ext[496-i]+ext[493-i]
            before = len(stream.bytes)
            result = V1.decode(stream,bank)
            data = bytes(stream.bytes[before:])
            proof = in_place(data,result['SHA256'])
            rows.append(dict(tag=tag,bank=bank,encoded_SHA256=H(data),**proof))
    # The first five boot components precede bank 5. The relocated
    # initial run is wholly before the two ranges being inspected.
    offset = 743*1024+613+413+225+2077+100+255
    for bank,size,digest in (
        (5,3118,'cbba494123addfd241d15e1bec8a9913220961d563a9a5f53507ee1c063cfd87'),
        (6,3649,'5951cdbc27c395c66a4ccf81d682ddcb51d562f6606aa28ce8ce14cbd67f48c8')):
        data = chr_data[offset:offset+size]
        rows.append(dict(tag=0,bank=bank,encoded_SHA256=H(data),**sunny(data,digest)))
        offset += size
    assert len(rows)==28
    return sorted(rows,key=lambda r:(r['tag'],r['bank']))


if __name__ == '__main__':
    rows = check((Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes())
    print([(r['tag'],r['bank'],r['encoded_bytes'],r['minimum_unread_gap']) for r in rows])
    Path('docs/qa/bgm-bank-fit-1226.json').write_text(json.dumps(dict(
        nightly=PIN,scope='Data overlap only. No runtime allocation or delivery.',rows=rows),indent=2)+'\n')
