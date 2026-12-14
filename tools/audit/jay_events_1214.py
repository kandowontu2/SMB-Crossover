"""Verify just the four Jay table edits and replay every Jay cue."""
import music_eight_1214 as E
from jay_mix_1214 import original
from music_eight_1214 import ROOT,ROM,PROOF,S,Menu,F,patch,json

WATCH="""
emu.addMemoryCallback(guarded(function()
 if emu.convertAddress(0xbc00).address//8192~=6 then return end
 if emu.getState()['cpu.a']~=0 then cf.noteTick=0;cf.notes=nil end
 cf.noteTick=(cf.noteTick or 0)+1
end),emu.callbackType.exec,0xbc00)
emu.addMemoryCallback(guarded(function(a,v)
 if cf.noteTick and cf.noteTick>=2 and cf.noteTick<=250 then
  cf.notes=(((cf.notes or 2166136261)~(cf.noteTick*65536+(a%256)*256+v))*16777619)&0xffffffff
 end
end),emu.callbackType.write,0x4000,0x400f)
"""


def digest(song):
    value=2166136261
    for tick,frame in enumerate(original(250,{},song),1):
        if tick==1:continue
        for i in range(0,len(frame),4):
            value=((value^(tick*65536+int(frame[i:i+4],16)))*16777619)&0xffffffff
    return value


def run():
    old=S.ROM.read_bytes()
    previous=json.loads((ROOT/'docs/qa/bassline-proof-1214.json').read_bytes())
    q=json.loads(PROOF.read_bytes())
    image=ROM.read_bytes()
    assert previous['image']==S.H(old)==q['previous_install']
    assert S.H(image)==q['image']
    addr=1354177
    assert old[addr:addr+14]==bytes(F.Events.TRACKS)
    assert old[:addr]+bytes(F.JAY_CUES)+old[addr+14:]==image
    assert F.JAY_CUES[7:]==(1,13,3,12,13,3,3)
    name='JAY MCCRAY'
    q['inherited']={'source':previous['image'],'scope':'All other identities unchanged. Exactly four literal Jay cue IDs changed.'}
    for key in ('play','menu'):
        q[key]={k:v for k,v in previous[key].items() if k!=name}
    E.save(q)
    with patch.object(Menu,'WATCH',Menu.WATCH+WATCH):
        E.test('menu')
    q=json.loads(PROOF.read_bytes())
    for i,(r,song) in enumerate(zip(q['menu'][name],F.JAY_CUES,strict=True)):
        expected=digest(0 if song==4 else song)
        print(i,song,r.get('notes'),expected,flush=True)
        assert r.get('notes')==expected
    q['jay_source_match']='All 14 cues, pulse/triangle/noise writes after mixing, ticks 2 through 250.'
    E.save(q)
    E.test('play')


if __name__=='__main__':run()
