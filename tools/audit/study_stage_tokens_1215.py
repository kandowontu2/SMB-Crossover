"""Spend available score bytes merging literal/match/literal runs."""
from unittest.mock import patch
import study_stage_refill_1215 as parent


def merge(stream, extra):
    tokens = []
    i = 0
    for bank in range(2):
        data = bytearray()
        while len(data) < 8192:
            start = i
            tag = stream[i]
            i += 1
            if tag < 128:
                data.extend(stream[i:i+tag+1])
                i += tag+1
            else:
                back = 4096-((tag & 15)*256+stream[i])
                i += 1
                n = 3+((tag>>4)&7)
                if n == 10:
                    n = stream[i]
                    i += 1
                assert 0 < back <= len(data)
                for _ in range(n):
                    data.append(data[-back])
            tokens.append(stream[start:i])
            if len(tokens) >= 3:
                a,b,c = tokens[-3:]
                if a and b and a[0]<128 and 128<=b[0]<240 and c[0]<128:
                    cost = (b[0]>>4)-8
                    size = len(a)+len(c)+cost+1
                    if cost<=extra and size<=128:
                        extra -= cost
                        tokens[-3:] = [bytes([size-1])+bytes(data[-size:])]
        assert len(data) == 8192
        tokens.append(b'')
    assert i == len(stream) and extra == 0
    return b''.join(tokens)


def apply(image, operation):
    with patch.object(parent.cache.refill, 'expand', merge), patch.multiple(parent.cache,
        BASE='15490b71727ffb715026c19e36e5393d965ee03c867e07f2a45507fb0e97b53a',
        CHILD='51ed13bdb625b4a43a799dfbdebe54e488adfe75a711305af72091dda678f1d9'):
        return operation(image)


def compose(raw):
    return apply(parent.queue.compose(raw), parent.cache.compose)


def inverse(image):
    return parent.queue.inverse(apply(image, parent.cache.inverse))
