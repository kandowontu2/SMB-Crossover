"""Stage private Prince code before decoding metadata that shares its scratch RAM."""
import struct

import compose_prince_active_pipe_fall_1126 as Previous

Pipe, H, PARENT = Previous.Pipe, Previous.H, Previous.CANDIDATE

ORDER = (0, 3, 1, 2)


def carrier(raw):
    extra = Pipe.Packet.CHR + Pipe.PAGE * 1024
    data = Pipe.Cold._backing(raw) + raw[extra:extra + 1024]
    if extended_table(data):
        at = Pipe.Packet.CHR + Pipe.EXTRA_PAGE * 1024
        data += raw[at:at + 1024]
    return data


def extended_table(data):
    return data[Pipe.HIGH_PAGE_READ:Pipe.HIGH_PAGE_READ + 3] == bytes.fromhex('bd6ec2')


def resize_table(header, extend):
    old, new = (16, 17) if extend else (17, 16)
    previous = (*Pipe.PAGES, Pipe.EXTRA_PAGE) if old == 17 else Pipe.PAGES
    following = (*Pipe.PAGES, Pipe.EXTRA_PAGE) if new == 17 else Pipe.PAGES
    def table(pages, count):
        return bytes(p & 255 for p in pages[-count:]) + bytes(p >> 8 for p in pages[-count:])
    assert header[Pipe.TABLE:] == table(previous, old)
    header[Pipe.TABLE:] = table(following, new)
    header[Pipe.HIGH_PAGE_READ + 1] += new - old
    header[Pipe.TABLE - 34] += 2 * (new - old)
    assert Pipe.Cold.WORKER_START + len(header) - Pipe.Packet.LOADER - Pipe.Cold.BOOT_BYTES <= Pipe.Cold.WRAP


def cold_order(header, reverse=False):
    """Move the complete bank1 decoder call before metadata's decode."""
    at = Pipe.Packet.LOADER + Pipe.Cold.BOOT_BYTES + 8
    before = bytes.fromhex('a0082030c12000c0a0182030c18c6c01a9c08d6d01a901205a01')
    after = before[8:] + before[:8]
    old, new = (after, before) if reverse else (before, after)
    assert bytes(header[at:at + len(old)]) == old
    header[at:at + len(new)] = new


def extract(raw):
    return Pipe.extract(raw)


def repack(raw, chunks, rows, *, reverse=False):
    backing = carrier(raw)
    was_extended = extended_table(backing)
    header = bytearray(backing[:Pipe.HEAD + (4 if was_extended else 2)])
    already_new = header[Pipe.Packet.LOADER + Pipe.Cold.BOOT_BYTES + 8] == 0xA0 and header[Pipe.Packet.LOADER + Pipe.Cold.BOOT_BYTES + 9] == 24
    packed = [Pipe.Packet.encode(chunk) for chunk in chunks]
    config = list(rows)
    config[0] = rows[0][:2] + (len(packed[0]), len(chunks[0]))
    config[1] = (0xE100 - len(packed[1]), rows[1][1], len(packed[1]), len(chunks[1]))
    config[2] = rows[2][:2] + (len(packed[2]), len(chunks[2]))
    config[3] = rows[3][:2] + (len(packed[3]), len(chunks[3]))
    assert config[0][2] <= 0xDC00 - Pipe.Cold.WRAP
    # Private code is staged and decoded before metadata is staged. The two
    # packed inputs use this RAM successively. The loader wraps at $DC00.
    private_limit = 0xC800 if reverse else 0xDC00
    assert config[3][0] + config[3][2] <= private_limit
    if reverse or not already_new:
        cold_order(header, reverse=reverse)
    struct.pack_into('<16H', header, Pipe.TABLE - 32, *(v for row in config for v in row))
    output_order = Pipe.Cold.STREAM_ORDER if reverse else ORDER
    needs_extended = Pipe.HEAD + 2 + sum(map(len, packed)) > len(Pipe.PAGES) * 1024
    if needs_extended != was_extended:
        at = Pipe.Packet.CHR + Pipe.EXTRA_PAGE * 1024
        if needs_extended:
            assert Pipe.EXTRA_PAGE not in Pipe.PAGES and raw[at:at + 1024] == bytes([255]) * 1024
        resize_table(header, needs_extended)
    pages = (*Pipe.PAGES, Pipe.EXTRA_PAGE) if needs_extended else Pipe.PAGES
    payload = bytes(header) + b''.join(packed[i] for i in output_order)
    assert len(payload) <= len(pages) * 1024, ('Carrier size', len(payload))
    image = bytearray(raw)
    cookie = Pipe.Packet.cookie(chunks, payload)
    image[Pipe.Packet.COOKIE:Pipe.Packet.COOKIE + 16] = cookie
    for i, page in enumerate(pages):
        at = Pipe.Packet.CHR + page * 1024
        image[at:at + 1024] = payload[i * 1024:(i + 1) * 1024].ljust(1024, b'\xff')
    if was_extended and not needs_extended:
        extra = Pipe.Packet.CHR + Pipe.EXTRA_PAGE * 1024
        image[extra:extra+1024] = bytes([255])*1024
    image = bytes(image)
    assert extract(image) == (chunks, tuple(config), cookie, len(payload))
    return image


