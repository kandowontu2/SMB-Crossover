"""Native-only shared draw prelude; preserve packed characters and allocation.

The existing24-entry shuffle retains the same order and final phase, including
all256 initial phase bytes. Actor indices are saved on the CPU stack; no
reached child reads or writes the intermediate shuffle byte. The final store
remains. Loop ordering funds the owner prefilter inside the same old span.
The Samus-only draw service keeps its complete owned backend and skips the
outer foreign-owner bank crossing. No actor/parser/update is omitted.
"""
from hashlib import sha256

H=lambda data:sha256(data).hexdigest()
PARENT='f7e26f1e35ff981c8450109d8c065d6fb08cd3480073c83d994c46c7e7017d9e'
CANDIDATE='0135e40f36fc1c61e9e296f821a1098eeed853f73c93f79ca6746c097809ce90'
START,END=0xa155,0xa203
OLD_EXIT,NEW_EXIT=0xa1c6,0xa1ba
POST_STORE=0xa1bd
OLD_EXIT_BYTES=bytes.fromhex('8de0062086a28d6a01')
NEW_EXIT_BYTES=bytes.fromhex('8de0062086a28d6a01')
OLD=bytes.fromhex(
'a917850bade006186913c9189002e9188de006a50e4aade006902c18690dc9189002e918f01aa8bee106f00de0fcb0098de00620f1a3ade006c60b10de4cc6a12061a2a900f0f238e90db0026918f01aa8bee106f00de0fcb0098de00620f1a3ade006c60b10e04cc6a12061a2a900f0f28de0062086a28d6a01a98e8d6c01a9be8d6d01a9cf205a0120d290a206bd0d01f0078a482070a668aaca10f1adde0648a900ae0b6cf003ad076c8dde06')
NEW=bytes.fromhex(
'a917850bade006186913c9189002e9188de006a50e4aade006b02c38e90db0026918f015a8bee106f009e0fcb0054820f1a368c60b10e4302c2061a2a900f0f32061a2a900f01a18690dc9189002e918f0eea8bee106f009e0fcb0054820f1a368c60b10e28de0062086a28d6a01ad0260c902d012a9a18d6c01a9be8d6d01a9cf205a014ce0a10828090020d290a206bd0d01f0078a482070a668aaca10f1adde0648ad0b6cf003ad076c8dde06')
assert len(OLD)==len(NEW)==END-START==174


def off(pc,bank=4):
    return 16+bank*8192+(pc&8191)


def edits():
    return ((off(START),OLD,NEW),
            (off(0xa08a),bytes.fromhex('4cc6a1'),bytes.fromhex('4cbaa1')))


def guards(raw):
    # The unchanged alternate shuffle already saves A on the stack. Its
    # renderer wrapper and both external ordinary-loop entries remain fixed.
    checks=((4,0xa094,'e0fcb00548209ea06860'),
            (4,0xa114,'4c55a1'),(4,0xa142,'4c55a1'),
            (4,0xa203,'a000bee106'),
            (79,0xbe8e,'0848ad0260c902f0086828ad0260c90260'),
            (79,0xbea1,'8d6a0108ad0260c902d007adee5fc901f015'))
    for bank,pc,text in checks:
        value=bytes.fromhex(text)
        assert raw[off(pc,bank):off(pc,bank)+len(value)]==value,(bank,hex(pc),'Shared draw dependency preimage')
    return checks


def transform(raw,reverse=False):
    image=bytearray(raw)
    for at,old,new in edits():
        before,after=(new,old) if reverse else(old,new)
        assert raw[at:at+len(before)]==before,(hex(at),'Shared draw preimage')
        image[at:at+len(after)]=after
    image=bytes(image)
    guards(image)
    return image


def compose(raw):
    guards(raw)
    image=transform(raw)
    if H(raw)==PARENT:assert H(image)==CANDIDATE
    return image


def inverse(image):
    return transform(image,reverse=True)


def observer_layout(raw):
    code=raw[off(START):off(END)]
    assert code in(OLD,NEW),'Unrecognized shared actor-loop layout'
    changed=code==NEW
    exit_pc=NEW_EXIT if changed else OLD_EXIT
    boundary=NEW_EXIT_BYTES if changed else OLD_EXIT_BYTES
    assert raw[off(exit_pc):off(exit_pc)+len(boundary)]==boundary
    return dict(physical_PRG=4,tag=132,actor_loop_entry=START,
                actor_loop_exit=exit_pc,exit_preimage=boundary.hex(),
                post_store_marker=POST_STORE if changed else OLD_EXIT+3,
                post_store_bytes=raw[off(POST_STORE if changed else OLD_EXIT+3):off(POST_STORE if changed else OLD_EXIT+3)+9].hex(),
                compact=changed,ROM_SHA256=H(raw))

