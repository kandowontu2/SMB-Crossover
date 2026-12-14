"""Check the actual four Audio Test rows against the project's source player."""
from pathlib import Path
from unittest.mock import patch
import json
import sys
import run_tmnt_playlist_1212 as Test
import recover_music_playlist_followup_parent_1212 as Base

B,H,Music=Test.B,Test.H,Test.Music
TRACKS=tuple((2,5,under,castle,8,1,7,14,16,win,end,6)
             for under,castle,win,end in ((3,10,13,11),(9,12,13,11),(3,12,15,15),(9,10,15,15)))

def controller(image,index):
    host=Test.C.Fast.program()
    cfg=dict(symbols=host['symbols'],player=dict(fields=host['symbols']))
    with patch.object(Test.C,'program',return_value=cfg):
        lua=Test.controller(image,33+index)
    # Sunny is now row 43. Allow cold decompression before the first input.
    lua=Test.one(lua,"wait(70);press('down')","wait(300);press('down')")
    lua=Test.one(lua,"for i=1,%d do press('up')end"%(9-index),
                 "for i=1,%d do press('up')end"%(10-index))
    Music.PREV.LuaRuntime().compile(lua)
    return lua

def check(obs,index,tracks,pitches):
    calls=obs['pa']['calls']
    rows=obs['results']
    assert len(rows)==14 and rows[-1]['last']==len(calls)
    for cue,r in enumerate(rows):
        assert (r['hero'],r['index'])==(33+index,cue)
        assert r['ticks']==r['nmis'] and r['static_frames']==30 and r['max_NMI_cycles']<29780
        assert not r['visible_scroll_writes'] and r['APU_writes'] and not r['IRQ_calls']
        assert r['first']==(1 if not cue else rows[cue-1]['last']+1)
        group=calls[r['first']-1:r['last']]
        song=tracks[Test.SLOTS[cue]]
        proof=Music.replay(group)
        assert proof['requests']==([song-1] if cue<7 else [1,song-1]),(index,cue,song,proof)
        start=max(i for i,c in enumerate(group) if c['mode']==8)
        tones=[(i,a,v) for i,c in enumerate(group[start:start+260]) for a,v in c['events']
               if 0x4000<=a<=0x400b and a%4>=2]
        assert tones
        digest=H(json.dumps(tones,separators=(',',':')).encode())
        assert pitches.setdefault(song,digest)==digest
        r.update(song=song,proof=proof,pitch_SHA256=digest)
    return rows

def run(image,baseline=False,installed=False):
    raw=B.ROM.read_bytes()
    assert H(raw)==(H(image) if installed else Base.CURRENT)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    q=dict(sha256=H(image),installed=installed,baseline=baseline,characters={},captures=0)
    pitches={}
    try:
        if not installed:target.write_bytes(image)
        for i,name in enumerate(Music.NAMES):
            script.write_text(controller(image,i),encoding='utf8')
            result=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',H(image),300,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed'] and not result['images'] and not result['outputs_written'],(name,obs.get('reason'))
            rows=check(obs,i,TRACKS[0 if baseline else i],pitches)
            q['characters'][name]=rows
            print(name,[r['song'] for r in rows],flush=True)
            if baseline:break
        assert len(set(pitches.values()))==len(pitches)==(12 if baseline else 15)
        return dict(q,passed=True,distinct=len(pitches))
    finally:
        script.write_bytes(idle)
        if not installed:target.write_bytes(raw)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard

if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('baseline','candidate','installed')
    image=B.ROM.read_bytes()
    if mode=='candidate':
        import compose_turtle_variants_1213 as Build
        image=Build.compose(image)
    result=run(image,mode=='baseline',mode=='installed')
    out=Base.ROOT/('build/turtle-'+mode+'-1213/receipt.json')
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,separators=(',',':'))+'\n')
