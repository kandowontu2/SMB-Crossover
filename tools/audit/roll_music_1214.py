"""Give Roll a distinct installed MM2 playlist, leaving Bass on MM10."""
from unittest.mock import patch
import json,sys
import run_quick_music_1213 as Q
import run_cf_music_1214 as N
C,H,B=Q.C,Q.H,Q.B
OUT=C.ROOT/'build/roll-music-1214'
PIN='5bdad8fcb95f4cb9b6b30a7c316942ffe35e216f7241857b460ec84ab7912b33'
ROLL=(13,7,6,11,0,10,23,65,15,21,23,15,21,11)
def code(change):
    src=C.SOURCE
    if change:
        src=src[:src.index(' lda $7307')]+''' jsr Choice
 bne QActive
'''+' nop\n'*16+src[src.index('QOther:'):]
        src=src.replace(' beq QStop\n lda #$ff',''' beq QStop
 cmp #13
 bne Advance
 ldy $6901
 bne Advance
 ldy $6920
 bne Advance
 ldy $693f
 bne Advance
 ldy $695e
 beq QPlay
Advance:
 lda #$ff''')
        src=src.replace(' lda QTracks,x',''' jsr Choice
 cmp #1
 bne Quick
 lda RollTracks,x
 cmp #13
 bne QPlay
 sta $6f3c
 jmp QPlay
Quick:
 lda QTracks,x''')
        src+="""
Choice:
 lda $7307
 cmp #8
 bne Game
 lda $73c9
 cmp #18
 beq Roll
 cmp #43
 beq IsQuick
 lda #0
 rts
Game:
 lda $5fe5
 and #32
 bne IsQuick
 lda $5feb
 cmp #1
 beq Roll
 lda #0
 rts
Roll:
 lda #1
 rts
IsQuick:
 lda #2
 rts
RollTracks:
 .byte """+','.join(map(str,ROLL))+'\n'
    with patch.multiple(C.Host,SOURCE=src,START=0xc4c3):
        obj=C.Host.program(True,10 if change else 4)
    for k,v in [('QOther',0xc4e3),('QLittleMac',0xc4e8),('QActive',0xc4f8)]:
        assert obj['symbols'][k]==v
    return bytes(obj['images']['QM'])[11:]
def build(raw,reverse=False):
    a=C.off(50,0xc4ce)
    old,new=code(False),code(True)
    assert len(new)<=len(old)
    new+=old[len(new):]
    if reverse:old,new=new,old
    assert raw[a:a+len(old)]==old
    return raw[:a]+new+raw[a+len(old):]
def menu(image,target,index):
    obs=Q.OBS.replace('==43 and readQ(0x6002)==9 and readQ(0x5fe5)==32',f'=={index} and readQ(0x6002)==9')
    with patch.multiple(Q,OBS=obs,Menu=N.G.Quick.Menu):
        t=Q.controller(image,index)
    t=t.replace('wait(300);press','wait(420);press')
    if index==18:
        t=t.replace('local saved=0','local saved,late=0,0').replace('writes=writes+1','writes=writes+1; if frames>1450 then late=late+1 end').replace('calls={};tones=0','late=0;calls={};tones=0').replace('row.requests=calls','row.late=late;row.requests=calls')
        t=Q.Gameplay.R.one(t,'active=true;press(\'a\');wait(240)',"active=true;press('a');wait(cue==0 and 5600 or cue==6 and 1750 or 240)")
        t=t.replace('frame<16000','frame<26000')
    t=Q.Gameplay.R.one(t,'for step=1,%d do press'%(44-index),'for step=1,%d do press'%(68-index))
    t=t.replace("if cue<13 then press('right')end","if cue<13 then press('right');wait(15)end")
    rows=N.native(B.SHARED/'controller.lua',target,image,t)['results']
    assert len(rows)==14
    if index==18:
        assert 2<=len(rows[0]['requests'])<12 and rows[6]['late']>0
    for i,r in enumerate(rows):
        tracks={18:ROLL,43:Q.TRACKS}.get(index)
        if tracks:
            assert r['requests'][-1:]==[tracks[i]] and r['tones'] and r['frames']>=270,(i,r)
        else:assert not r['requests'] and not r['frames']
    print(index,[r['requests'] for r in rows],flush=True)
    return rows
def verify(image,installed=False):
    raw=B.ROM.read_bytes()
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    assert not B.check(B.ROM)['matching_patch_files']
    if installed:
        assert image==raw
        target=B.ROM
    result=dict(candidate=H(image),menu={},rooms=[])
    try:
        if not installed:target.write_bytes(image)
        for index in ([18] if installed else [18,43,17]):
            result['menu'][str(index)]=menu(image,target,index)
        roster=N.Q.R.PREV.roster(raw)
        for name,tracks in [('ROLL',ROLL),('QUICK MAN',Q.TRACKS),('BASS',None)]:
            for role in range(1 if installed or not tracks else 5):
                scene,room=N.Q.R.scene(image,role)
                if installed:assert scene==image
                else:target.write_bytes(scene)
                t=Q.Gameplay.controller(scene,roster[name],room)
                if role:t=t.replace("ticks==64 and phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'","ticks==64,'Complete alternate room sample'")
                d=N.native(script,target,scene,t)['qm']
                print(name,role,d,flush=True)
                if tracks:assert d['ticks']>=64 and d['requests'][-1:]==[tracks[role]]
                else:assert not d['ticks'] and not d['requests']
                result['rooms'].append(dict(name=name,role=role,driver=d))
    finally:
        script.write_bytes(idle)
        if not installed:target.write_bytes(raw)
    return result
if __name__=='__main__':
    raw=B.ROM.read_bytes()
    assert H(raw)==PIN
    image=build(raw)
    assert build(image,True)==raw
    proof=verify(image)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(proof)+'\n')
