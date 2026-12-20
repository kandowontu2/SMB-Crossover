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
  elseif pc==0xa251 and emu.convertAddress(pc).address==10*8192+0x251
     and r(pc-2)==0x91 and r(pc-1)==3 then
   base=r(3)+256*r(4)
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

def extended(lua,attack):
    lua=lua.replace(' audio.frames[#audio.frames+1]=row',' if #audio.frames>=192 then return end\n audio.frames[#audio.frames+1]=row')
    lua=lua.replace('local dirty={}', 'local dirty={}\nlocal runs={}\nlocal age=0')
    lua=lua.replace('  tracking=true','  tracking=true;age=0')
    lua=lua.replace('indexedStoreReads=0}', 'indexedStoreReads=0,maxScroll=0,play=0}\n  table.insert(runs,qm.maps)')
    lua=lua.replace('local function mappedCell(a)', '''
for _,pc in ipairs({0xa49b,0xbafe,0xa349,0xa40f,0xb680,0xaf3a,0xbf4a,0xa26d,0xaf51}) do
 emu.addMemoryCallback(guarded(function(a)
  if not qm.maps or r(15)~=11 then return end
  local m=qm.maps
  m.owner=m.owner or {r(0x6002),r(0x5fe5),r(0x6007)}
  m.trace=m.trace or {}
  if #m.trace>=24 then return end
  local p=emu.convertAddress(a)
  table.insert(m.trace,{a,p.address//8192,r(a),emu.getState()['cpu.sp'],frame})
 end),emu.callbackType.exec,pc)
end
emu.addMemoryCallback(guarded(function(a)
 local p=emu.convertAddress(a)
 if r(0x771)~=1 or not p or p.memType~=emu.memType.nesPrgRom or p.address~=3*8192+0x13f0 then return end
 -- Native Mario can skip the guest shadow-map clear entirely.
 if not qm.maps or qm.maps.card then
  dirty={};age=0
  qm.maps={written={0,0,0,0,0},early=0,examples={},indexedStoreReads=0,maxScroll=0,play=0,skippedClear=true}
  table.insert(runs,qm.maps)
 end
 qm.maps.card=frame
end),emu.callbackType.exec,0xb3f0)
local function mappedCell(a)''')
    lua=lua.replace(' emu.setInput({right=', ''' if qm.maps and qm.first_stage_frame then
  local playing=r(0x771)==1 and r(0x773)==3 and r(15)==8
  local attack=ATTACK or #runs>1
  emu.setInput({right=playing,a=playing and attack and age%68>=25 and age%68<51,
    b=playing and attack and age%12<6},0)
  return
 end
 emu.setInput({right='''.replace('ATTACK','true' if attack else 'false'))
    start=lua.index('  qm.confirm_to_lives_frames=')
    end=lua.index(' if lifeArmed then',start)
    lua=lua[:start]+'''
  if r(0x771)==1 and r(0x773)==3 and r(15)==8 and qm.maps then
   age=age+1
   qm.maps.play=age
   qm.maps.lives=qm.maps.lives or r(0x75f)
   qm.maps.buttons=(qm.maps.buttons or 0)|r(0xdc)
   qm.maps.maxScroll=math.max(qm.maps.maxScroll,256*r(0x71d)+r(0x71f))
  end
  if r(15)==11 and qm.maps then
   local m=qm.maps
   m.dead=(m.dead or 0)+1
   if m.dead<=4 or m.dead%120==0 then
    m.samples=m.samples or {}
    table.insert(m.samples,{m.dead,r(0x715),r(0x153),r(0x102),r(0xa4),r(0xbd),r(0x8e),r(0x74a),r(14),r(0x6009),emu.getState()['cpu.pc'],emu.getState()['cpu.sp']})
   end
  end
  if frame-qm.first_stage_frame>=LIMIT or (#runs>=2 and age>=120) then
   assert(not pending)
   qm.maps.terminal={r(0x771),r(0x773),r(0x73f),r(15),r(0x75f),r(0x7307),emu.getState()['cpu.pc']}
   qm.map_runs=runs
   finish(true,'Bounded live map access trace');return
  end
  return
 end
 '''.replace('LIMIT','820' if attack else '1520')+lua[end:]
    # Use the navigation only. The inherited 64/96-Main benchmark prohibits
    # enemies; this route intentionally contacts one to exercise respawn.
    check='local observe=menuDone and active()and ticks<'
    assert lua.count(check)==1
    return lua.replace('frame<=2000','frame<=2600').replace(check,'local observe=false and ticks<')

DEATH=16+8192+0x49b
OLD=bytes.fromhex('ad0260c908f05cc90690138d6a01a9fe8d6c01a9ba8d6d01a9ce205a0160c90390138d6a01a9428d6c01a9a38d6d01a996205a0160c902d0138d6a01a98e8d6c01a9ba8d6d01a9df205a0160c901d0138d6a01a93a8d6c01a9af8d6d01a988205a0160')

def timed(raw, sunny=False):
    assert raw[DEATH:DEATH+99]==OLD
    source='''lda $6002
 beq Native
 cmp #8
 beq Native
 sta $016a
 cmp #31
 beq Timed
 cmp #41
 beq Timed
 cmp #6
 bcc Smaller
 lda #$fe
 sta $016c
 lda #$ba
 sta $016d
 lda #$ce
 bne Call
Smaller:
 cmp #3
 bcc Small
 lda #$42
 sta $016c
 lda #$a3
 sta $016d
 lda #$96
 bne Call
Small:
 cmp #2
 bcc One
 lda #$8e
 sta $016c
 lda #$ba
 sta $016d
 lda #$df
 bne Call
One:
 cmp #1
Timed:
 lda #$3a
 sta $016c
 lda #$af
 sta $016d
 lda #$88
Call:
 jsr $015a
 rts
Native:
 nop'''
    if sunny:
        source=source.replace(' cmp #31',' cmp #23\n beq Timed\n cmp #31')
    code,_=F.assemble(source,0xa49b)
    assert len(code)<=100
    patch=code[:-1].ljust(99,b'\xea')
    assert raw[DEATH+99:DEATH+104]==bytes.fromhex('ad4a07c9f0')
    check_dispatch(patch, (23,31,41) if sunny else (31,41))
    return raw[:DEATH]+patch+raw[DEATH+99:]

def check_dispatch(patch, timed_owners=(31,41)):
    """Compare at FarCall entry or after Native's timer comparison."""
    from py65.devices.mpu6502 import MPU
    cpu=MPU()
    def enter(block,owner,flags):
        cpu.memory[0xa49b:0xa503]=block+bytes.fromhex('ad4a07c9f0')
        cpu.memory[0x6002]=owner
        cpu.memory[0x16a:0x16e]=[0xaa]*4
        cpu.pc,cpu.sp,cpu.p,cpu.x,cpu.y=0xa49b,0xdc,flags,19,246
        for _ in range(32):
            cpu.step()
            if cpu.pc in (0x15a,0xa503):
                if cpu.pc==0x15a:
                    ret=cpu.memory[0x1db]+256*cpu.memory[0x1dc]+1
                    assert cpu.memory[ret]==0x60
                return cpu.pc,cpu.a,cpu.x,cpu.y,cpu.sp,cpu.p,cpu.memory[0x16a:0x16e]
        raise AssertionError(owner)
    for flags in (0,255):
        for owner in range(256):
            expect=enter(OLD,1 if owner in timed_owners else owner,flags)
            if owner in timed_owners:expect[-1][0]=owner
            assert enter(patch,owner,flags)==expect,owner

def run(names,route='entry',builder=None):
    raw=T.B.ROM.read_bytes()
    image=builder(raw) if builder else raw if route=='control' else timed(raw) if route in ('timed','repeat') else compose(raw)
    if route not in ('control','timed','repeat'):assert inverse(image)==raw
    path=F.Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    group=data.setdefault('lives_init_reads' if route=='entry' else 'lives_init_'+route,{}).setdefault(T.H(image),{})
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
            lua=lua.replace(shot,'-- no images').replace(mark,mark+'\n'+HOOK)
            if route!='entry':lua=extended(lua,route=='attack')
            if route=='repeat':
                lua=lua.replace('#runs>1','#runs>2').replace('#runs>=2','#runs>=3').replace('frame<=2600','frame<=3800').replace('first_stage_frame>=1520','first_stage_frame>=2600')
            script.write_text(lua,encoding='utf8')
            result=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(image),180)
            assert result['passed'] and not result['images'],result.get('receipt',{}).get('reason',list(result))
            q=result['receipt']['qm']
            maps=q.get('maps') if route=='entry' else q['map_runs']
            if route=='repeat':
                assert [m.get('lives') for m in maps]==[2,1,0],(name,[(m.get('card'),m.get('lives'),m.get('play'),m.get('terminal'),m.get('dead'),m.get('samples',[])[-1:],m.get('route',[])[-3:]) for m in maps])
                assert all(m.get('dead',0)>0 and m.get('card') for m in maps[:2])
                assert maps[2]['play']==120 and maps[2]['buttons']==193 and maps[2]['terminal'][:5]==[1,3,12,8,0]
            group[name]=dict(maps=maps,phases=q['controller_frame_phases'],script=result['script_SHA256'])
            print(name,maps,flush=True)
            latest=json.loads(path.read_bytes())
            key='lives_init_reads' if route=='entry' else 'lives_init_'+route
            latest.setdefault(key,{}).setdefault(T.H(image),{})[name]=group[name]
            path.write_text(json.dumps(latest))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)

if __name__=='__main__':
    if sys.argv[1] in ('attack','respawn','control','timed','repeat'):run(sys.argv[2:],sys.argv[1])
    else:run(sys.argv[1:])
