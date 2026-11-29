"""Apply the completed-climb cap correction using the private-first cold loader."""

import compose_prince_climb_cap_1129 as Cap
import prince_private_first_1129 as Loader
import compose_prince_pipe_face_1126 as Contact

PARENT = Loader.PARENT
H = Loader.H
CANDIDATE = 'cd16f44a0105c307661693b38c4defaa170c75d33aae941159f4c8664e8ef980'


def compose(parent):
    assert H(parent) == PARENT
    contact = Contact.compose(parent)
    parts, _ = Cap.components(contact)
    _, rows, _, _ = Loader.extract(contact)
    candidate = Loader.repack(contact, parts, rows)
    assert H(candidate) == CANDIDATE
    assert inverse(candidate) == parent
    return candidate


def inverse(candidate):
    parts, _ = Cap.components(candidate, reverse=True)
    _, rows, _, _ = Loader.extract(candidate)
    contact = Loader.repack(candidate, parts, rows, reverse=True)
    parent = Contact.inverse(contact)
    assert H(parent) == PARENT
    return parent
