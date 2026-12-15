"""Controller fixture gate for both the old boot and the visible-loading boot."""


def apply(text):
    old=" wait(420);press('down')"
    assert text.count(old)==1,'Expected one original BGM startup wait'
    new=''' local titleReady=false
 for f=1,900 do
  local a=L.CrossoverMenuState
  local mode=emu.read(a>=0x6000 and a&8191 or a,a>=0x6000 and emu.memType.nesWorkRam or emu.memType.nesDebug)
  if emu.read(4,emu.memType.nesWorkRam)==1 and emu.read(0x775,emu.memType.nesDebug)==0 and mode==0 then titleReady=true;break end
  wait(1)
 end
 assert(titleReady,'Actual title/menu initialization finished')
 wait(16);press('down')'''
    return text.replace(old,new,1)
