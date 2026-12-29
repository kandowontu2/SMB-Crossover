"""Separate the two permanently small P2 bodies from their power tier."""
from coop_fleet import LAND, at, H, assemble, compact
from coop_fleet_gate import TARGET, FlightBus, MPU
import coop_pit_lift

PARENT = '42ea7295ca31824081f0277239e7ca964871dbaf03c4542459b3b3d503f535ab'


def apply(parent):
    assert H(parent) == PARENT
    image = bytearray(parent)
    def replace(bank, pc, before, after):
        start = at(bank, pc)
        assert len(before) == len(after)
        assert image[start:start+len(before)] == before, (bank, hex(pc))
        image[start:start+len(before)] = after

    # Reuse LAND's one-pixel collision sweep for classic guests. This
    # keeps both public entries (including the fleet's double call) fixed.
    guest = assemble("""
lda $dd
and #$03
beq @vertical
lsr a
bne @left
sta $5da2
lda #$01
bne @move
left:
lda #$40
sta $5da2
lda #$ff
move:
jsr $c9b6
vertical:
clc
rts
""", 0xc4db)
    # The last byte of the active partner is draw scratch. Refresh it
    # before every movement, even after a skipped or interrupted draw.
    size = 0xc4db+len(guest)
    body = assemble("""
ldy $5daa
lda $0768
cmp #$12
beq @small
cmp #$14
bne @ready
small:
ldy #$00
ready:
sty $5dbc
rts
""", size)
    s = compact()
    for key,pc in (('classicGuest',0xc4db),('native',0xc510),('moveDelta',0xc9b6)):
        assert assemble(s+'\njmp @'+key,LAND)[-2:] == pc.to_bytes(2,'little')
    old = assemble(s, LAND)[0xc4db-LAND:0xc510-LAND]
    replace(78,0xc4db,old,(guest+body).ljust(len(old),b'\xea'))
    replace(78,0xca05,bytes.fromhex('ad6807'),assemble(f'jsr ${size:04x}',0xca05))
    for bank,pc in ((78,0xc7b5),(43,0xa9e1),(43,0xaae2)):
        replace(bank,pc,bytes.fromhex('acaa5d'),bytes.fromhex('acbc5d'))
    return bytes(image)


def check(image=None):
    if image is None:
        image = apply(coop_pit_lift.apply(coop_pit_lift.source_parent()))
    m = FlightBus(image)
    cpu = m.cpu = MPU(memory=m)
    def call(pc):
        cpu.pc,cpu.sp,cpu.p = pc,244,0x24
        cpu.stPushWord(0x7fff)
        for _ in range(2200):
            if cpu.pc == 0x8000:
                break
            cpu.step()
        assert (cpu.pc,cpu.sp) == (0x8000,244),hex(cpu.pc)
        assert m.maps == [254,171,206,255]
        m.reads.clear()
        m.writes.clear()
        return cpu.a
    cases = 0
    for ident in (0,8,10,12,14,16,18,20,9,33,35):
        for tier in (0,1,2):
            for wet in (0,1):
                m[0x768],m[0x706],m[0x76b] = ident,wet,0
                m[0x5d9c:0x5dbd] = bytes(33)
                m[0x5d9e],m[0x5daa],m[0x5dbc] = 160,tier,0xff
                call(0xca05)
                assert m[0x5daa] == tier
                expected = m[0x5d9e] - (16 if tier and ident not in (18,20) else 0)
                assert call(0xc7b2) == call(0xa9de) == expected,(ident,tier,wet)
                cases += 1
    return H(image),cases


def interactions(image=None):
    if image is None:
        image = apply(coop_pit_lift.apply(coop_pit_lift.source_parent()))
    # Walk through a one-tile-high tunnel and touch enemies at both heights.
    def test(ident,tier,enemy_y):
        m = FlightBus(image)
        cpu = m.cpu = MPU(memory=m)
        m[15],m[0x768],m[0x5daa] = 8,ident,tier
        m[0x5d9c:0x5da0] = [194,80,192,0]
        m[0x3b0:0x3c0] = [0x54]*16
        if enemy_y:
            m[0x10],m[0x17],m[0xa5],m[0x76],m[0xbe] = 1,6,1,80,enemy_y
        else:
            m[0x396],m[0xdd] = 0x54,1
        draw = bytes(m[0xa880:0xab00]).index(bytes.fromhex('ad680729c5'))+0xa880
        for _ in range(1 if enemy_y else 40):
            m[0x5dbc] = 0xff
            cpu.pc,cpu.sp = 0xa880,244
            for _ in range(3500):
                if cpu.pc == draw and not enemy_y or cpu.pc == 0xa9b8 and enemy_y:
                    break
                cpu.step()
            else:
                raise AssertionError((hex(cpu.pc),ident,tier,enemy_y))
            assert m[0x5d9e] == 192
        large = tier and ident not in (18,20)
        if enemy_y:
            hit = bool(large or enemy_y == 192)
            assert m[0x5daa] == (tier-int(hit))%256,(ident,tier,enemy_y,m[0x5daa])
        else:
            assert (m[0x5d9d]>96) == (not large),(ident,tier,m[0x5d9d])
    for ident in (0,8,18,20):
        for tier in range(3):
            for enemy in (0,172,192):
                test(ident,tier,enemy)
    return 36


def native(alt):
    from unittest.mock import patch
    import coop_fleet
    import coop_private_probe
    from coop_quick_isolation import apply as isolate
    compose = coop_fleet.apply
    def extend(image, meta):
        ship, info = compose(image, meta)
        base, info = isolate(ship,info)
        result = apply(coop_pit_lift.apply(base))
        return result, dict(info, parent=PARENT, candidate_SHA256=H(result))
    assert alt in ('celeste','madeline')
    with patch.object(coop_fleet, 'apply', extend):
        return coop_private_probe.run(expansion=True, fleet='height', alt=alt, stage=True)


def qualify():
    import json
    from pathlib import Path
    import coop_stage
    from coop_fleet_gate import compact as reduce_report, motion_cases
    from coop_fleet import registry
    child, sizes = check()
    assert child == 'a138d1ce7e279e1317cfe6f8a53b6bb1888710b91046ff47a802b2304d9e670e'
    parent = coop_pit_lift.apply(coop_pit_lift.source_parent())
    print(child,sizes,interactions(),motion_cases(apply(parent),dict(names=registry(True)),parent))
    for alt in ('celeste','madeline'):
        name = 'coop-fleet-stage-'+alt+'.json'
        data = reduce_report(json.loads(Path('docs/qa',name).read_text()))
        assert data['candidate_SHA256']==child and data['passed']
        assert set(data['rows'])=={'MARIO','LUIGI'}
        for v in data['rows'].values():
            r = v['receipt']
            assert r['ROM_SHA256']==child and r['controller_only'] and r['passed']
            assert not r['script_RAM_writes'] and not r['qm'].get('restarts')
        coop_stage.check(data,False,name,partner=alt)


if __name__=='__main__':
    qualify()
