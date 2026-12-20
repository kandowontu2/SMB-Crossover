"""Private two-update guest initialization trial. Not qualified for delivery."""
import study_lives_early_roster_1215 as Base

AT = 16 + 126 * 8192 + 0x7d2
OLD = bytes.fromhex('a9008dff728d096c8d0a6c8d6a01a9d08d6c01a9b88d6d01a9df205a01')
# Fresh entry $87 -> $43. Second entry skips guest reset, E410 clears task.
# Title task zero falls through. Only valid for cold boot to first game.
NEW = bytes.fromhex('2c3f0770188d6a01a9ad') + OLD[16:] + bytes.fromhex('4e3f07900160')
assert len(NEW) == len(OLD)

# The other path at $B8BE already tail-calls the same FarCall. JSR
# there uses the original stack depth and returns to the relocated suffix.
SITE = 16 + 95 * 8192 + 0x189a
CALL = bytes.fromhex('8d6a01a98e8d6c01a9bb8d6d01a9d1205a01a9018dff5f207db7a9018d205c4c62b8')
SHARED = bytes.fromhex('20beb8') + CALL[18:] + OLD[:11] + bytes.fromhex('4cd0b8ea')
assert len(CALL) == len(SHARED) and SITE % 8192 - 16 + 19 == 0x18ad

def swap(raw, reverse):
    data = bytearray(raw)
    assert data[SITE+36:SITE+54] == CALL[:15] + bytes.fromhex('4c5a01')
    for at, old, new in ((AT, OLD, NEW), (SITE, CALL, SHARED)):
        if reverse:
            old, new = new, old
        assert data[at:at+len(old)] == old
        data[at:at+len(old)] = new
    return bytes(data)

def compose(raw):
    return swap(Base.compose(raw), False)

def inverse(image):
    return Base.inverse(swap(image, True))

if __name__ == '__main__':
    import sys
    from unittest.mock import patch
    import study_lives_map_init_1215 as audit
    hook = audit.HOOK.replace('  if base then', '''  if pc>=0xb3ae and pc<=0xb3c6 and (pc-0xb3ae)%3==0
    and emu.convertAddress(pc).address==3*8192+pc-0xa000 and r(pc-3)==0x9d then
   local addr=r(pc-2)+256*r(pc-1)+s['cpu.x']
   assert(not pending and a==((r(pc-1)<<8)|(addr&255)))
   pending={addr=addr,pc=pc}
   return
  end
  if base then''')
    assert hook != audit.HOOK
    names = sys.argv[1:]
    build = compose
    if names[0] == '--card-schedule':
        import study_card_schedule_1215 as schedule
        names = names[1:]
        build = schedule.compose
    if names[0] == '--stage-tokens':
        import study_stage_tokens_1215 as tokens
        names = names[1:]
        build = tokens.compose
    if names[0] == '--bowser-respawn':
        import study_bowser_respawn_1215 as bowser
        names = names[1:]
        build = bowser.compose
    if names[0] == '--split-five':
        import study_split_five_1215 as five
        names = names[1:]
        build = five.compose
    if names[0] == '--cf-short':
        import study_cf_short_gamma_1215 as cf_short
        names = names[1:]
        build = cf_short.compose
    if names[0] == '--cf-only':
        import compose_cf_direct_only_1215 as cf_only
        names = names[1:]
        build = cf_only.compose
    if names[0] == '--sunny-only':
        import compose_sunny_death_1215 as standalone
        names = names[1:]
        build = standalone.compose
    if names[0] == '--sunny':
        import study_sunny_respawn_1215 as sunny
        names = names[1:]
        build = sunny.compose
    if names[0] == '--installed-control':
        names = names[1:]
        build = lambda raw: raw
    if names[0] == '--cf-direct':
        import study_cf_direct_runs_1215 as direct
        names = names[1:]
        build = direct.compose
    if names[0] == '--mirror':
        import study_lives_mirror_palette_1215 as trial
        names = names[1:]
        def build(raw):
            image = trial.compose(raw)
            assert trial.inverse(image) == raw
            return image
    extend = audit.extended
    if '--jump' in names:
        names.remove('--jump')
        def route(lua, attack):
            text = extend(lua, attack)
            text = text.replace('frame<=2600','frame<=5600').replace('first_stage_frame>=1520','first_stage_frame>=4400')
            before = 'a=playing and attack and age%68>=25 and age%68<51'
            assert text.count(before) == 1
            text = text.replace(before, 'a=playing and age%68>=16 and age%68<62 and (256*r(0x5c)+r(0x75)<1000 or #runs>=3)')
            text = text.replace('b=playing and attack and age%12<6','b=playing and (#runs<3 or age%12<6)')
            return text.replace('   qm.maps.play=age', '''   qm.maps.play=age
   if age%120==0 then
    qm.maps.route=qm.maps.route or {}
    table.insert(qm.maps.route,{age,256*r(0x5c)+r(0x75),r(0xbd),r(0xdc),r(0x75f)})
   end''')
    else:
        route = extend
    with patch.object(audit, 'HOOK', hook), patch.object(audit, 'extended', route):
        audit.run(names, 'repeat', builder=build)
