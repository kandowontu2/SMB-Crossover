"""Observe actual inline APU instructions and retain complete source replay."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_ryu_inline_parodius_1212 as C
import run_ryu_current_native_1212 as Test

B,H=Test.B,C.H
OUT=C.ROOT/'build/ryu-inline-native-1212/receipt.json'


def observer():
    p=C.program()['ry'];s=p['symbols'];io=[]
    for pc,op,address,mode in p['APU_sites']:
        at=s['RyApu%04X'%pc]
        if op=='LDA':
            assert address==0x4015 and p['images']['RY_CORE'][at-0xc000:at-0xc000+3]==b'\xad\x15\x40'
            at+=3
        io.append(dict(pc=at,op=op,address=address,mode=mode))
    bundle=Test.Old.W.Symbols.bundle()
    fields={k:Test.Old.W.address(bundle,k)for k in('OperMode','OperMode_Task','SoundTestHero','IrqScrollSplit')}
    config=dict(entries=[dict(pc=p['APIs'][name],kind=name.lower())for name in('Init','Play')],
        done=s['JRyCoreReturn'],io=io,sample=list(p['sample_image'][:769]),**fields)
    return r'''
local RC=@@CFG@@
local function rr(a)return emu.read(a,emu.memType.nesDebug)end
local function rb(a,b)
 local p=emu.convertAddress(a)
 return p and p.memType==emu.memType.nesPrgRom and p.address//8192==b
end
emu.addMemoryCallback(guarded(function()
 if rr(RC.OperMode)~=1 or rr(RC.OperMode_Task)~=3 or rr(0x6f37)~=0xf9 then return end
 assert(emu.getState()['ppu.scanline']==31,'NG world split scanline')
 ry.irqs=ry.irqs+1
end),emu.callbackType.exec,RC.IrqScrollSplit)
for _,entry in ipairs(RC.entries)do
 emu.addMemoryCallback(guarded(function()
  if not rb(entry.pc,55)then return end
  assert(not ry.pending and rb(0xf980,110)and rb(0x8000,126),'NG API map/overlap')
  local s=emu.getState()
  local row={kind=entry.kind,hero=rr(RC.SoundTestHero),owner=rr(0x6f37),family=rr(0x727d),
   regs={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']},events={},inputs={},begin=s['cpu.cycleCount']}
  ry.calls[#ry.calls+1]=row;ry.pending=row;assert(#ry.calls<=600,'API call budget')
 end),emu.callbackType.exec,entry.pc)
end
for _,w in ipairs(RC.io)do
 emu.addMemoryCallback(guarded(function()
  if not rb(w.pc,55)then return end
  local row=assert(ry.pending,'Inline audio boundary outside API');local s=emu.getState()
  if w.op=='LDA'then row.inputs[#row.inputs+1]=s['cpu.a']
  else
   local offset=w.mode=='abx'and s['cpu.x']or w.mode=='aby'and s['cpu.y']or 0
   row.events[#row.events+1]={w.address+offset,w.op=='STX'and s['cpu.x']or s['cpu.a']}
  end
 end),emu.callbackType.exec,w.pc)
end
emu.addMemoryCallback(guarded(function()
 if not rb(RC.done,55)then return end
 local row=assert(ry.pending,'Return without NG API')
 assert(rb(0x8000,126)and rb(0xa000,53)and rb(0xf980,110),'NG API return maps')
 local s=emu.getState();row.final={s['cpu.a'],s['cpu.x'],s['cpu.y'],s['cpu.ps']}
 row.cycles=s['cpu.cycleCount']-row.begin;row.begin=nil;row.state={}
 for a=0x7400,0x740d do row.state[#row.state+1]=rr(a)end
 for a=0x7600,0x76ff do row.state[#row.state+1]=rr(a)end
 ry.pending=nil
end),emu.callbackType.exec,RC.done)
emu.addMemoryCallback(guarded(function(address,value)
 if not rb(address,110)then return end
 assert(value==RC.sample[address-0xf980+1],'Original DPCM sample')
 ry.fetches=ry.fetches+1;if address==0xf980 or address==0xfa80 then ry.heads=ry.heads+1 end
end),emu.callbackType.read,0xf980,0xfc80)
emu.addMemoryCallback(guarded(function(address,value)
 if not ry.pending then return end
 assert(value==0xe6 or value==0xea,'Mapped NG sample descriptor')
 ry.descriptors=ry.descriptors+1
end),emu.callbackType.write,0x4012)
'''.replace('@@CFG@@',B.O.G.Current.Cadence.Previous.Timing.value(config))


def main():
    source=json.loads(C.OUT.read_bytes());assert source['passed']
    image=C.compose(C.parent());pin=H(image);assert pin==source['candidate_SHA256']and C.inverse(image)==C.parent()
    with patch.multiple(Test,C=C,PIN=pin,CURRENT=C.PARENT,OUT=OUT,observer=observer):q=Test.run(image)
    q['inline_component']=str(C.Fast.OUT.relative_to(C.ROOT));q['composite']=H(C.OUT.read_bytes())
    q['adapter_SHA256']=H(Path(__file__).read_bytes())
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
