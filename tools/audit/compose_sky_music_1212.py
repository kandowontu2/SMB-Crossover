"""Apply the three independent December 12 music selectors to the same nightly."""
import compose_mega_sky_music_1212 as Mega
import compose_proto_area_music_1212 as Proto
import compose_samus_sky_music_1212 as Samus

H,ROOT,Joint,PARENT=Mega.H,Mega.ROOT,Mega.Joint,Mega.PARENT
E_VIEWS=(43,109,110,119,120,125,127)
COMPONENTS=((Mega,(12,)),(Proto,(65,)),(Samus,E_VIEWS))


def span(bank):
    return slice(16+8192*bank,16+8192*(bank+1))


def compose(raw):
    assert H(raw)==PARENT
    image=bytearray(raw)
    used=set()
    for source,banks in COMPONENTS:
        single=source.compose(raw)
        assert len(single)==len(raw) and not used.intersection(banks)
        assert source.inverse(single)==raw
        check=bytearray(raw)
        for bank in banks:
            view=span(bank)
            assert raw[view]!=single[view]
            image[view]=check[view]=single[view]
        assert single==check
        used.update(banks)
    return bytes(image)


def inverse(image):
    # Reverse the two C patches so the strict Samus inverse sees its own input.
    temp=bytearray(Mega.apply_tables(image,True))
    for r in Proto.program()['rows']:
        at=Proto.off(r['PC'])
        assert len(r['before'])==len(r['after'])
        assert temp[at:at+len(r['after'])]==r['after']
        temp[at:at+len(r['before'])]=r['before']
    raw=Samus.inverse(bytes(temp))
    assert H(raw)==PARENT and compose(raw)==image
    return raw


def parent():
    raw=Joint.ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)
