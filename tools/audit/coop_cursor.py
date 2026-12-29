"""Drive P2 over every playable slot, using controller input only."""
import json
from pathlib import Path
from coop_menu_matrix import PARTNERS


def visit(text):
    # Record interrupted audio and the A-window mapping after RTI.
    text+="""
local depth=0
emu.addMemoryCallback(guarded(function()
 depth=depth+1
 if depth>1 and qm.stage_Main_costs then
  local sp=emu.getState()['cpu.sp']
  local pc=r(0x102+sp)+256*r(0x103+sp)
  qm.nested={#qm.stage_Main_costs,pc,emu.convertAddress(0xa000).address//8192,r(0x145)}
 end
end),emu.callbackType.exec,0xe33c)
emu.addMemoryCallback(guarded(function()
 if depth>1 and qm.nested then
  local pc=qm.nested[2]
  if pc>=0xa000 and pc<0xc000 then
   local bank=emu.convertAddress(0xa000).address//8192
   assert(bank==qm.nested[3],'Nested NMI changed A bank: '..table.concat(qm.nested,',')..' -> '..bank)
  end
 end
 depth=depth-1
end),emu.callbackType.exec,0xe40f)
"""
    marker=" assert(r(0x7309)==0 and r(0x6002)==0,'P2 reached Mario')"
    assert text.count(marker)==1
    return text.replace('frame<=2000','frame<=4000').replace(marker,marker+"""
 qm.visited={}
 local function readyAt(slot,raw,addr,mask,value,name)
  assert(r(0x7309)==slot,'Wrong slot for '..name..' '..r(0x7309))
  for i=1,12 do
   if r(0x6002)==raw and r(addr)&mask==value and r(0x766)==2 then
    checkTurn('P2','OK  ')
    table.insert(qm.visited,name)
    return
   end
   edge(32)
  end
  error('Cannot reach '..name..' '..r(0x6002)..'/'..r(addr)..'/'..r(0x766))
 end
 readyAt(0,0,0x730a,255,0,'MARIO')
 readyAt(0,8,0x730a,255,1,'LUIGI')
 readyAt(0,0,0x730a,255,5,'TOAD')
 readyAt(0,0,0x730a,255,6,'PEACH')
 readyAt(0,0,0x730a,255,7,'MARIO THE TANK')
 readyAt(0,0,0x730a,255,4,'CELESTE MARIO')
 assert(r(0x7ffc)&128==0)
 readyAt(0,0,0x7ffc,128,128,'MADELINE')
 edge(1)
 readyAt(1,1,0x73dd,255,0,'MEGA MAN')
 readyAt(1,1,0x73dd,255,1,'PROTO MAN')
 edge(1)
 readyAt(2,2,0x5fee,255,0,'SAMUS ARAN')
 edge(1)
 readyAt(3,3,0x6c05,255,0,'BILL RIZER')
 readyAt(3,3,0x6c05,255,1,'LANCE BEAN')
 edge(1)
 readyAt(4,4,0x73f8,255,0,'LINK')
 readyAt(4,4,0x73f8,255,1,'ZELDA II LINK')
 edge(1)
 readyAt(5,5,0x5fe7,255,0,'SIMON BELMONT')
 edge(1)
 readyAt(6,6,0x5fe0,255,0,'PIT')
 readyAt(6,6,0x5fe0,255,1,'GB PIT')
 edge(1)
 readyAt(7,7,0x5fe5,1,0,'RYGAR')
 edge(4)
 readyAt(15,16,0x730b,96,0,'MIKE JONES')
 readyAt(15,16,0x730b,96,32,'JAY MCCRAY')
 readyAt(15,16,0x730b,96,64,'STEVE HERMANN')
 edge(2)
 edge(2)
 readyAt(13,14,0x5fe1,255,0,'CHIP')
 readyAt(13,14,0x5fe1,255,1,'DALE')
 edge(2)
 readyAt(12,13,0x5fe9,255,0,'KIRBY')
 edge(1)
 edge(4)
 readyAt(21,22,0x5fef,255,0,'FF FIGHTER')
 readyAt(21,22,0x5fef,255,1,'FF WHITE MAGE')
 readyAt(21,22,0x5fef,255,2,'FF BLACK MAGE')
 readyAt(21,22,0x5fef,255,3,'FF THIEF')
 edge(1)
 readyAt(22,23,0x6002,255,23,'SUNNY')
 edge(2)
 edge(8)
 edge(2)
 edge(2)
 readyAt(11,11,0x5fe5,2,0,'SOPHIA III')
 edge(2)
 readyAt(10,10,0x5fe5,68,0,'RYU HAYABUSA')
 edge(4)
 readyAt(18,19,0x5fe6,255,0,'LEONARDO')
 readyAt(18,19,0x5fe6,255,1,'RAPHAEL')
 readyAt(18,19,0x5fe6,255,2,'MICHELANGELO')
 readyAt(18,19,0x5fe6,255,3,'DONATELLO')
 edge(1)
 readyAt(19,20,0x5fec,255,0,'POPO')
 readyAt(19,20,0x5fec,255,1,'NANA')
 edge(2)
 edge(8)
 edge(2)
 readyAt(9,9,0x5fe5,32,0,'BASS')
 assert(r(0x5feb)==0,'Roll selected')
 edge(2)
 readyAt(8,12,0x73df,255,0,'SCROOGE MCDUCK')
 edge(4)
 edge(4)
 readyAt(24,25,0x5fe3,255,0,'SMB2 MARIO')
 readyAt(24,25,0x5fe3,255,1,'SMB2 LUIGI')
 readyAt(24,25,0x5fe3,255,2,'SMB2 TOAD')
 readyAt(24,25,0x5fe3,255,3,'SMB2 PEACH')
 readyAt(24,25,0x5fe3,255,4,'IMAJIN')
 readyAt(24,25,0x5fe3,255,5,'LINA')
 readyAt(24,25,0x5fe3,255,6,'PAPA')
 readyAt(24,25,0x5fe3,255,7,'MAMA')
 edge(8)
 edge(8)
 edge(8)
 readyAt(0,0,0x730a,255,0,'MARIO')
 """)


def verify(result,receipt):
    for row in result['rows'].values():
        route=row['receipt']['qm']['visited']
        assert set(route[:-1])==set(PARTNERS) and len(route)==len(PARTNERS)+1 and route[-1]=='MARIO'
    result['cursor_passed']=True
    result['scope']='Controller two navigates to every supported partner and verifies OK, then starts with Mario. Other pairings are not launched by this test.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
