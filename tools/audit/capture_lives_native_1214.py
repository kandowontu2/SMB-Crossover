"""Real menu and initial lives-screen screenshots; two images per native run."""
import json
import sys
from pathlib import Path
import trace_gb_audio_1214 as T
import run_sound_menu_current_1130 as Menu


def controller(raw,row):
    with T.patch.object(T.Q,'WATCH','qm={}\n'):text=T.Q.controller(raw,row,0x25)
    donor=Path('tools/playthroughs/ff_full_stage_stdout_1110_v5.lua').read_text()
    begin=donor.index("local alphabet='ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    helper=donor[begin:donor.index("guarded('setup'",begin)]
    bundle=Menu.E.W.Symbols.bundle()
    nmi=Menu.E.W.address(bundle,'NonMaskableInterrupt')
    pc=Menu.E.W.address(bundle,'ExitNMI')
    from py65.devices.mpu6502 import MPU
    from py65.disassembler import Disassembler
    memory=[0]*65536;memory[0xe000:]=raw[16+127*8192:16+128*8192]
    dis=Disassembler(MPU(memory=memory))
    for _ in range(24):
        length,_=dis.instruction_at(pc)
        if memory[pc]==0x40:break
        pc+=length
    else:raise AssertionError('Current NMI RTI')
    observer=helper+'''
local lifeArmed,lifeSeen,lifeNmi,lifeReady,lifeFrames=false,false,false,false,0
local chrUpper,chrRegs=0,{}
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5130 then chrUpper=v&3 else chrRegs[tostring(a)]=v+256*chrUpper end
end),emu.callbackType.write,0x5120,0x5130)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeArmed and p and p.memType==emu.memType.nesPrgRom and p.address==3*8192+0x13f0 then
  lifeSeen=true;qm.lives_entry={frame=frame,owner=r(0x6002)}
 end
end),emu.callbackType.exec,0xb3f0)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeSeen and p and p.memType==emu.memType.nesPrgRom and p.address//8192==127 and r(0x139)==0 then lifeNmi=true end
end),emu.callbackType.exec,NMI_ENTRY)
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeNmi and p and p.memType==emu.memType.nesPrgRom and p.address//8192==127 then lifeReady=true end
end),emu.callbackType.exec,NMI_RTI)
'''
    observer=observer.replace('NMI_ENTRY',str(nmi)).replace('NMI_RTI',str(pc))
    marker='local task=coroutine.create(function()'
    assert text.count(marker)==1
    text=text.replace(marker,observer+'\n'+marker,1)
    before=' identity()\n press(16);menuDone=true'
    assert text.count(before)==1
    text=text.replace(before," identity()\n print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))\n lifeArmed=true\n press(16);menuDone=true",1)
    frame=" frame=frame+1;assert(frame<=2000,'Physical bound')"
    assert text.count(frame)==1
    text=text.replace(frame,frame+'''
 if lifeReady and r(0x77a)&24~=0 then
  lifeFrames=lifeFrames+1
  if lifeFrames==2 then
   qm.lives={frame=frame,owner=r(0x6002),CHR=chrRegs,hardware_oam={},palette={},top_name_row={}}
   for i=0,63 do
    local cell={};for j=0,3 do cell[#cell+1]=emu.read(4*i+j,emu.memType.nesSpriteRam)end
    qm.lives.hardware_oam[#qm.lives.hardware_oam+1]=cell
   end
   for i=0,31 do
    qm.lives.palette[#qm.lives.palette+1]=emu.read(0x3f00+i,emu.memType.nesPpuDebug)
    qm.lives.top_name_row[#qm.lives.top_name_row+1]=emu.read(0x2040+i,emu.memType.nesPpuDebug)
   end
   print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
   finish(true,'Actual selected menu and initial lives screen after normal NMI');return
  end
 end''',1)
    return text


def main(names):
    raw=T.B.ROM.read_bytes();rows=T.Q.R.PREV.roster(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    path=Path('build/global-lag-1214/dispatch.json');q=json.loads(path.read_bytes())
    group=q.setdefault('lives_native',{}).setdefault(T.H(raw),{})
    for name in names:
        if name in group and len(group[name]['images'])!=2:
            q.setdefault('lives_native_invalid_unarmed_fixture',{})[name]=group.pop(name)
    try:
        for name in names:
            script.write_text(controller(raw,rows[name]),encoding='utf8')
            response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(raw),180)
            receipt=response['receipt'];receipt.pop('audio',None)
            group[name]=dict(receipt=receipt,images=response['images'])
            path.write_text(json.dumps(q))
            assert response['passed']and len(response['images'])==2,(name,receipt.get('reason'))
            print(name,'menu/lives captured',flush=True)
    finally:script.write_bytes(idle);target.write_bytes(raw)


if __name__=='__main__':main(sys.argv[1:])
