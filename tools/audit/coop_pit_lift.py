"""Independent powered flight for both Pit variants in the private co-op image."""
from coop_fleet import LAND, OFFSET, ENTRY, assemble, compact, at, H, call, entry
from coop_fleet_gate import FlightBus, menu, MPU
from coop_quick_isolation import CHILD as BASE
from coop_multibody_sources import repack_seven

START = ENTRY + 171


def apply(parent, *, fixture=False):
    assert H(parent) == BASE
    assert menu.PARTNERS['PIT'] == menu.PARTNERS['GB PIT'] == 9
    assert [v['offset'] for v in repack_seven(parent)['chunks'] if v['page']==1018] == [288]
    p = at(78, 0xca05)
    assert parent[p:p+36] == entry()
    dispatch = assemble("""
lda $0768
cmp #$09
beq @dispatch
cmp #$21
beq @dispatch
cmp #$23
beq @dispatch
jmp $c4b9
dispatch:
""" + call(12, START), 0xca05)
    land = assemble(compact()+'\njmp @feet', LAND)
    assert parent[at(78, LAND):at(78, LAND)+len(land)-3] == land[:-3]
    feet = int.from_bytes(land[-2:], 'little')
    # Odd guest IDs have no SMB X fraction. Use that byte for fuel only
    # while ID 9 owns the actor. Keep the common per-pixel ceiling sweep.
    seed = 'lda #$02\nsta $5daa' if fixture else ''
    lift = assemble(f"""
lda $0768
cmp #$09
beq @pit
jmp $b400
pit:
{seed}
jsr $c4b9
lda $0706
bne @done
lda $5d9f
bne @air
jsr ${feet:04x}
beq @air
lda #$3c
sta $5db8
bne @done
air:
lda $5daa
cmp #$02
bne @done
lda $dd
and #$84
cmp #$80
bne @done
lda $5db8
beq @done
; Let the initial jump run to its normal apex before using thrust.
lda $5d9f
bmi @rising
bpl @lift
rising:
cmp #$fe
bcc @done
lift:
dec $5db8
; Next phase 0 gets a gravity increment in the shared vertical path.
lda $5da3
and #$03
cmp #$03
beq @two
and #$01
clc
adc #$fe
bne @save
two:
lda #$fe
save:
sta $5d9f
done:
clc
rts
""", START)
    assert len(dispatch) <= 36 and len(lift) <= 117
    image = bytearray(parent)
    image[p:p+36] = dispatch.ljust(36, b'\xea')
    image[OFFSET+171:OFFSET+171+len(lift)] = lift
    return bytes(image)


def source_parent():
    """The local playtest image can already include this overlay."""
    from coop_fleet_gate import TARGET
    current = TARGET.read_bytes()
    if H(current) == BASE:
        return current
    from coop_expanded_checks import assemble as build
    from coop_quick_isolation import apply as isolate
    from coop_fleet import apply as ships
    *_, image, meta = build()
    original, _ = isolate(*ships(image, meta))
    assert H(original) == BASE
    return original


def verify(parent):
    return verify_image(apply(parent))


def verify_image(image):
    for variant in (0, 1):
        m = FlightBus(image)
        cpu = m.cpu = MPU(memory=m)
        m[15], m[0x768], m[0x76b] = 8, 9, variant
        m[0x5d9c:0x5da0] = [194, 120, 192, 0]
        m[0x3b0:0x3c0] = [0x54]*16
        m[0x5daa] = 2
        def tick(pad):
            m[0xdd] = pad
            cpu.pc, cpu.sp = 0xa880, 255
            draw = bytes(m[0xa880:0xab00]).index(bytes.fromhex("ad680729c5"))+0xa880
            for _ in range(3000):
                if cpu.pc == draw:
                    break
                cpu.step()
            else:
                raise AssertionError(hex(cpu.pc))
            assert m.maps == [254,171,206,255], m.maps
            m.reads.clear()
            m.writes.clear()
            return m[0x5d9e], m[0x5db8]
        assert tick(0) == (192,60), (m[0x5d9e],m[0x5db8])
        m[0x5d9e] = 160
        heights = [tick(128) for _ in range(60)]
        assert heights[-1] == (70,0), heights[-5:]
        assert [fuel for _,fuel in heights] == list(reversed(range(60)))
        for _ in range(90):
            tick(0)
        assert tick(0) == (192,60)
        for form,water,pad in ((0,0,128),(1,0,128),(2,1,128),(2,0,132),(2,0,0)):
            m[0x5daa],m[0x706],m[0x5d9e],m[0x5d9f] = form,water,160,1
            assert tick(pad)[1] == 60
        m[0x706],m[0x5d9e],m[0x5d9f] = 0,192,0
        m[0x370:0x380] = [0x54]*16
        assert tick(0) == (192,60)
        ceiling = [tick(128)[0] for _ in range(35)]
        assert min(ceiling) == 176, ceiling
    return H(image)


if __name__ == '__main__':
    from coop_fleet_gate import TARGET, motion_cases
    from coop_fleet import registry
    base = source_parent()
    print(verify(base))
    print(motion_cases(apply(base), dict(names=registry(True)), base))


def native(variant, *, fixture=False):
    """Route the existing controller tests through the qualified private parent."""
    from unittest.mock import patch
    import coop_fleet
    import coop_private_probe
    from coop_fleet_gate import TARGET, CHILD as previous
    assert variant in ('pit','gbpit')
    compose = coop_fleet.apply
    def extend(image, meta):
        older, info = compose(image, meta)
        assert H(older) == previous
        result = apply(source_parent(), fixture=fixture)
        return result, dict(info, parent=BASE, candidate_SHA256=H(result))
    with patch.object(coop_fleet, 'apply', extend):
        return coop_private_probe.run(expansion=True, fleet='lift', mega=variant)


def powered(variant):
    """Fixture only. Force P2 to tier two in the test ROM, then use pad 2."""
    from unittest.mock import patch
    import coop_mega_probe as test
    route = test.route
    def fixture(text, row, mode):
        text = route(text,row,mode)
        marker = "qm.stage_Main_costs[#qm.stage_Main_costs+1]=emu.getState()['cpu.cycleCount']-stageStart"
        assert marker in text and 'a=n>=80 and n<93' in text
        return text.replace('a=n>=80 and n<93','a=n>=80 and n<170').replace(marker, marker+"""
 local step=#qm.stage_Main_costs
 if step==74 then
  qm.pitFixture=true
 end
 if step>=75 and step<=165 then
  assert(r(0x5daa)==2 and r(0x756)==0,'Independent tiers')
  if step==75 or step==165 then
   qm['pit'..step]={r(0x5db8),r(0x5d9e)}
  end
  if step==165 then
   assert(qm.pit75[1]==60 and r(0x5db8)==0 and r(0x5d9e)<100,'Powered lift '..r(0x5db8)..' '..r(0x5d9e))
  end
 end
""")
    def check(result,mode,receipt):
        assert result['passed']
        for v in result['rows'].values():
            q=v['receipt']['qm']
            assert q['pitFixture'] and q['pit165'][0]==0
            print(mode,q['pit75'],q['pit165'])
    import qualify_deferred_music_native_1226 as runner
    run = runner.verify_game
    def separate(image, **kw):
        kw['receipt_name'] = 'coop-powered-fixture-'+variant+'.json'
        return run(image, **kw)
    with patch.object(test,'route',fixture), patch.object(test,'check',check), patch.object(runner,'verify_game',separate):
        return native(variant,fixture=True)
