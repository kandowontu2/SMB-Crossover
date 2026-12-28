"""Keep the original portrait grid and restore the tile under the old cursor."""
from hashlib import sha256
from pathlib import Path
import json
import compose_dk_roster_spacing_1225 as layout
from coop_mario_kernel import assemble

AT=16+124*8192+0xc6e
PARENT='0293b56c55700e0ae3627921847c9475acbc3deae64cdbdc04ea0e28336dbb39'
FIXED='4eab0d8393ca9ccc43f1454e3aaab0e39b9ac7efc59534f51962ec18d1b53bbe'
OLD=bytes.fromhex('ad0873290ff02da92420a5acae0973ad08732908f0042080a060ad08732904f0042086a060ad08732902f0042000a0602012a060a9ff60')
# The clear packet still goes through ACA5. It returns Y=old slot and
# carry clear for valid queue offsets. Preserve Up/Down/Left/Right priority.
NEW=assemble("""
lda $7308
and #$0f
beq @idle
pha
ldy $7309
lda #$24
cpy #$1c
bne @clear
lda #$e4
clear:
jsr $aca5
tya
tax
pla
cmp #$08
bcc @down
clc
jmp $a080
down:
cmp #$04
bcc @left
clc
jmp $a086
left:
cmp #$02
bcc @right
clc
jmp $a000
right:
jmp $a012
.org aca2
idle:
lda #$ff
rts
""",0xac6e)
assert len(OLD)==len(NEW)

def transform(raw,undo=False):
    source,target=(NEW,OLD) if undo else (OLD,NEW)
    assert raw[AT:AT+len(source)]==source
    result=raw[:AT]+target+raw[AT+len(source):]
    return layout.compose(result) if undo else layout.inverse(result)

def source_parent(raw):
    import compose_deferred_music_1226 as music
    if sha256(raw).hexdigest()==FIXED:
        raw=transform(raw,True)
    assert sha256(raw).hexdigest()==PARENT
    return music.source_parent(raw)

def check(raw):
    from qualify_dk_roster_spacing_1225 import Bus,call,registers
    new=transform(raw)
    assert transform(new,True)==raw
    grid=layout.decode(layout.BEFORE)[0]
    cells=layout.cursor_rows(new,grid)
    assert [(c['slot'],c['address'],c['tile']) for c in cells if c['tile']!=36]==[(28,'222F',228)]
    oldbus,bus=Bus(raw,124),Bus(new,124)
    count=0
    for cell in cells[:32]:
        slot=cell['slot']
        for pad in range(16):
            for flags in (0x30,0x31,0x70,0x71):
                for offset in (0,60):
                    results=[]
                    for m in (oldbus,bus):
                        m[0x7309],m[0x7308],m[0x4ae]=slot,pad|0xf0,offset
                        results.append(registers(call(m,0xac6e,p=flags)))
                    assert results[0]==results[1],(slot,pad,results)
                    assert bus[0x4ae]==offset+4*bool(pad)
                    if pad:
                        i=0x4af+offset
                        packet=bytes.fromhex(cell['address'])+bytes([1,cell['tile'],0])
                        assert bytes(bus[i:i+5])==packet
                    count+=1
    print('Verified',count,'cursor cases',sha256(new).hexdigest())
    return new

def native(image,installed=False):
    from unittest.mock import patch
    import probe_dk_roster_lifecycle_1225 as probe
    import roster_madeline_1226 as roster
    B=probe.C.T.B
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    base,idle=B.ROM.read_bytes(),script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==base
    if installed:assert base==image
    rows=roster.roster(source_parent(base))
    with patch.object(probe.C.T.Q.R.PREV,'roster',lambda raw:rows):
        text=probe.controller(image,rows['DONKEY KONG'])
    text=text.replace('r(0x7ffc)==0','(r(0x7ffc)&127)==0')
    try:
        target.write_bytes(image)
        script.write_text(text,encoding='utf-8')
        result=B.Native.run(script,B.ROM if installed else target,Path('build/madeline-1226/capture'),sha256(image).hexdigest(),180)
    finally:
        script.write_bytes(idle)
        target.write_bytes(base)
    assert result['passed'] and len(result['images'])==4,result['receipt'].get('reason')
    samples=result['receipt']['qm']['roster_lifecycle']
    assert [x['slot'] for x in samples]==[0,27,28,27]
    grid=layout.decode(layout.BEFORE)[0]
    cells=layout.cursor_rows(image,grid)
    for x in samples:
        addr=int(cells[x['slot']]['address'],16)-0x2000
        nt=x['nametable']
        assert [i for i in range(128,736) if nt[i]!=grid[i]]==[addr] and nt[addr]==253
        assert x['hardware_mask']&24==24 and x['pending']&128==0
    tiles=[x['nametable'][0x22f] for x in samples]
    assert tiles==[228,228,253,228]
    return dict(sha256=sha256(image).hexdigest(),installed=installed,tiles=tiles,
                slots=[x['slot'] for x in samples],grid_matches_except_active_cursor=True,
                emulator=result['emulator_SHA256'],controller=result['script_SHA256'])

def deliver():
    import nightly_patch_guard_v1 as guard
    import capture_lives_native_1214 as lives
    B=lives.T.B
    play=Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes')
    old=B.ROM.read_bytes()
    assert sha256(old).hexdigest()==PARENT
    partner=play.read_bytes()
    assert sha256(partner).hexdigest()=='1acdeb27db152ff4d9508ec3d867bef8404bd406b5b7896ec164606e16dd477f'
    solo,coop=check(old),check(partner)
    assert sha256(solo).hexdigest()==FIXED
    report=dict(before=guard.check(B.ROM),solo=native(solo),coop=native(coop))
    target=B.SHARED/'candidate.nes'
    assert B.ROM.read_bytes()==target.read_bytes()==old and play.read_bytes()==partner
    try:
        B.ROM.write_bytes(solo)
        target.write_bytes(solo)
        report['after']=guard.check(B.ROM)
        report['downloads']=native(solo,True)
        play.write_bytes(coop)
        assert B.ROM.read_bytes()==target.read_bytes()==solo and play.read_bytes()==coop
        Path('docs/qa/dk-cursor-restored.json').write_text(json.dumps(report,indent=2)+'\n')
    except BaseException:
        B.ROM.write_bytes(old)
        target.write_bytes(old)
        play.write_bytes(partner)
        raise
    print(report['downloads'],report['coop'])
