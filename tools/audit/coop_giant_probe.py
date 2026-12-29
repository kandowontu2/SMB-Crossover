"""Check both Giant bodies from the matching-controller Mesen probe."""
import coop_guest_marios as guest


def collect(image, tag='giantsrc'):
    guest.runs.collect(image, [guest.GIANT], tag)


def opening(digest, tag='giantsrc'):
    row = guest.read('runs-' + tag + '-mega-giant-mario')
    assert row['candidate_SHA256'] == digest and row['name'] == guest.GIANT
    assert row['checks']['readback'] == 6144 and row['checks']['cookie'] == 165
    # Restrict the P1 proximity filter to the empty, stationary opening.
    # Different OAM phases omit different parts of the giant body.
    samples = [s for s in row['checks']['motion'] if 30 <= s[0] < 40]
    assert len(samples) >= 3
    pages, cells, partner = set(), set(), set()
    largest = 0
    for update, p1, p2, vy, page, key in samples:
        assert p1 == p2 == vy == 0, (update, p1, p2, vy)
        left, right = key.split('|')
        parts = [tuple(map(int, item.split('/'))) for item in left.split(',')]
        largest = max(largest, len(parts))
        for bank, tile, attr, y, x in parts:
            assert attr == 0 and tile & 1 and y % 16 == x % 8 == 0
            pages.add(bank)
            cells.add((bank, tile))
        partner.add((page, tuple(map(int, right.split(',')))))
    assert pages == {168, 170} and largest > 15
    return dict(samples=len(samples), pages=sorted(pages), peak=largest,
                visible_pairs=len(cells), partner=sorted(partner))


def reproduce():
    result = opening(guest.CHILD)
    assert result['partner'] == [(18, (2, 0))]
    return result
