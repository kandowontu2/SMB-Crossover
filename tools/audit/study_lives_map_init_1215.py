"""Private test of column-owned map initialization. No installation."""
import json,sys
import study_lives_fill_1215 as F
import profile_lives_exit_native_1215 as Trace
T=Trace.T
AT=F.P.Clear.AT

def code():
    blob,_=F.assemble('''lda #0
 sta $6005
 ldx #7
Prefix:
 sta $6000,x
 inx
 cpx #81
 bne Prefix
 ldx #113
Suffix:
 sta $6800,x
 inx
 cpx #212
 bne Suffix
 stx $03
 ldy #104
 sty $04
 tay
 rts''',0xa240)
    assert len(blob)<=36
    return blob.ljust(36,b'\xea')

def compose(raw):
    image=F.compose(raw)
    assert image[AT:AT+36]==F.P.program(False)
    return image[:AT]+code()+image[AT+36:]

def inverse(image):
    assert image[AT:AT+36]==code()
    return F.inverse(image[:AT]+F.P.program(False)+image[AT+36:])

HOOK='''
local dirty={}
local tracking=false
local pending=nil
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if lifeArmed and p and p.memType==emu.memType.nesPrgRom and p.address==10*8192+0x240 then
  tracking=true
  dirty={}
  qm.maps={written={0,0,0,0,0},early=0,examples={},indexedStoreReads=0}
 end
end),emu.callbackType.exec,0xa240)
local function mappedCell(a)
 local p=emu.convertAddress(a)
 if p and p.memType==emu.memType.nesWorkRam and p.address>=0x51 and p.address<0x871 then
  return p.address-0x51
 end
end
emu.addMemoryCallback(guarded(function(a)
 if not tracking then return end
 if pending then
  assert(emu.getState()['cpu.pc']==pending.pc and a==pending.addr,'Indexed store mismatch')
  qm.maps.indexedStoreReads=qm.maps.indexedStoreReads+1
  pending=nil
 end
 local cell=mappedCell(a)
 if cell and not dirty[cell] then
  dirty[cell]=true
  local i=cell//416+1
  qm.maps.written[i]=qm.maps.written[i]+1
 end
end),emu.callbackType.write,0x6000,0xffff)
emu.addMemoryCallback(guarded(function(a)
 if not tracking then return end
 local cell=mappedCell(a)
 if cell and not dirty[cell] then
  local q=qm.maps
  -- STA abs,Y places the uncorrected high byte on the bus before writing.
  -- Only classify a dummy after checking opcode, effective address and write.
  local s=emu.getState()
  local pc=s['cpu.pc']
  local base=nil
  if (pc==0xe5ef or pc==0xe5f2 or pc==0xe5f5 or (pc>=0x9080 and pc<=0x90a3))
     and r(pc-3)==0x99 then
   base=r(pc-2)+256*r(pc-1)
  elseif pc==0x90c7 and r(pc-2)==0x91 and r(pc-1)==11 then
   base=r(11)+256*r(12)
  end
  if base then
   local addr=base+s['cpu.y']
   assert(not pending and a==((base&0xff00)|(addr&255)))
   pending={addr=addr,pc=pc}
   return
  end
  q.early=q.early+1
  if q.early<=6 then table.insert(q.examples,{cell,emu.getState()['cpu.pc'],frame}) end
 end
end),emu.callbackType.read,0x6000,0xffff)
'''

def run(names):
    raw=T.B.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    path=F.Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    group=data.setdefault('lives_init_reads',{}).setdefault(T.H(image),{})
    script=T.B.SHARED/'controller.lua'
    target=T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        target.write_bytes(image)
        for name in names:
            lua=Trace.Lives.controller(image,T.Q.R.PREV.roster(image)[name],transition=True,settled=True,foot=True)
            mark='local lifeArmed,lifeSeen,lifeNmi,lifeReady,lifeFrames=false,false,false,false,0'
            shot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
            assert lua.count(shot)==2 and lua.count(mark)==1
            script.write_text(lua.replace(shot,'-- no images').replace(mark,mark+'\n'+HOOK),encoding='utf8')
            result=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),180)
            assert result['passed'] and not result['images']
            q=result['receipt']['qm']
            group[name]=dict(maps=q.get('maps'),phases=q['controller_frame_phases'],script=result['script_SHA256'])
            print(name,q.get('maps'),q['controller_frame_phases']['before_lives'],flush=True)
            path.write_text(json.dumps(data))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)

if __name__=='__main__':run(sys.argv[1:])
