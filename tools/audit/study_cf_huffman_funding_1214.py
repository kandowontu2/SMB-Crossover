"""Measure a CF-owned carrier compression option; no native decoder or grant.

Current4KiB LZ matches plus canonical Huffman literal codes. Three decoded
banks remain byte exact. The FF BSS prefix is omitted from its stream and
restored exactly in memory. Only a size/roundtrip study, not a ROM recipe.
"""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import argparse
import heapq
import json

H = lambda b: sha256(b).hexdigest()


def matches(data):
    positions = defaultdict(list); result = []
    for i in range(len(data)):
        key = data[i:i + 3]; limit = min(255, len(data) - i); best = (0, 0)
        for at in reversed(positions[key]):
            if i - at > 4096: break
            n = max(3, best[0] + 1)
            if n > 3 and data[at:at + n] != data[i:i + n]: continue
            while n < limit and data[i + n] == data[at + n]: n += 1
            if n > best[0]: best = n, i - at
            if n == limit: break
        positions[key].append(i); result.append(best)
    return result


def lengths(freq):
    heap = [(max(1, freq[i]), i, i) for i in range(256)]; heapq.heapify(heap)
    serial = 256
    while len(heap) > 1:
        a, _, x = heapq.heappop(heap); b, _, y = heapq.heappop(heap)
        heapq.heappush(heap, (a + b, serial, (x, y))); serial += 1
    result = [0] * 256
    def visit(node, depth):
        if isinstance(node, int): result[node] = depth
        else:
            for child in node: visit(child, depth + 1)
    visit(heap[0][2], 0); assert max(result) <= 15
    return result


def parse(data, found, lens):
    cost = [0] * (len(data) + 1); step = [1] * len(data)
    for i in range(len(data) - 1, -1, -1):
        best = 1 + lens[data[i]] + cost[i + 1]; choice = 1
        for n in range(3, found[i][0] + 1):
            value = 16 + (8 if n >= 10 else 0) + cost[i + n]
            if value <= best: best, choice = value, n
        cost[i], step[i] = best, choice
    freq = Counter(); i = 0
    while i < len(data):
        if step[i] == 1: freq[data[i]] += 1
        i += step[i]
    return cost[0], step, freq


def codes(lens):
    result = {}; value = 0; previous = 0
    for width, symbol in sorted((n, i) for i, n in enumerate(lens)):
        value <<= width - previous; result[symbol] = value, width
        value += 1; previous = width
    return result


def pack(data, found, step, code):
    bits = []
    def emit(v, n): bits.extend((v >> i) & 1 for i in range(n - 1, -1, -1))
    i = 0
    while i < len(data):
        n = step[i]
        if n == 1:
            emit(0, 1); emit(*code[data[i]])
        else:
            emit(1, 1); emit(found[i][1] - 1, 12)
            emit(min(7, n - 3), 3)
            if n >= 10: emit(n, 8)
        i += n
    return bytes(sum(bits[j + k] << (7 - k) for k in range(min(8, len(bits) - j)))
                 for j in range(0, len(bits), 8)), len(bits)


def unpack(blob, length, code):
    rev = {(value, width): symbol for symbol, (value, width) in code.items()}
    pos = 0; out = bytearray()
    def read(n):
        nonlocal pos
        v = 0
        for _ in range(n):
            v = (v << 1) | ((blob[pos // 8] >> (7 - pos % 8)) & 1); pos += 1
        return v
    while len(out) < length:
        if not read(1):
            value = 0
            for width in range(1, 16):
                value = (value << 1) | read(1)
                if (value, width) in rev:
                    out.append(rev[value, width]); break
            else: raise AssertionError('Huffman code bound')
        else:
            distance = read(12) + 1; n = read(3)
            n = read(8) if n == 7 else n + 3
            assert distance <= len(out)
            for _ in range(n): out.append(out[-distance])
    assert len(out) == length
    return bytes(out)


def study(raw):
    packet = raw[1048592 + 935 * 1024:1048592 + 959 * 1024]
    banks = [packet[i:i + 8192] for i in range(0, 24576, 8192)]
    assert banks[1][:1280] == b'\xff' * 1280
    segments = [banks[0], banks[1][1280:], banks[2]]
    found = [matches(b) for b in segments]; freq = Counter(b for p in segments for b in p)
    iterations = []
    for _ in range(8):
        lens = lengths(freq); parsed = [parse(b, f, lens) for b, f in zip(segments, found)]
        total = sum((p[0] + 7) // 8 for p in parsed) + 128 + 8
        iterations.append(total); freq = sum((p[2] for p in parsed), Counter())
    code = codes(lens); packed = [pack(b, f, p[1], code) for b, f, p in zip(segments, found, parsed)]
    decoded = [unpack(blob, len(b), code) for (blob, bits), b in zip(packed, segments)]
    reconstructed = decoded[0] + b'\xff' * 1280 + decoded[1] + decoded[2]
    assert reconstructed == packet
    return dict(passed=True, current_CF_carrier_pages=[935, 959], packet_SHA256=H(packet),
                packed_bank_bytes=[len(p[0]) for p in packed], metadata_bytes=136,
                total_bytes=total, total_pages=(total + 1023) // 1024,
                iterations=iterations, max_literal_code_bits=max(lens),
                final24KiB_exact=True, decoded_hashes=list(map(H, banks)),
                staged_private_BSS=dict(bank=2, CPU=[0xC000, 0xC500], final_fill=255),
                native_decoder_implemented=False, allocated_pages=0, ROM_written=False,
                scope='Compression sizing and pure-Python exact24KiB roundtrip only. New cold decoder/staged-worker ownership, hardware readback, IRQ/NMI/publication and native control qualification are still required.')


def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result = dict(image_SHA256=H(raw), source_SHA256=H(Path(__file__).read_bytes()), **study(raw))
    path = args.output / 'receipt.json'; aggregate = json.loads(path.read_bytes())
    aggregate['CF_huffman_funding_1214'] = result; path.write_text(json.dumps(aggregate, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__': main()
