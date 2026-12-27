"""Exact68B Mode8 stale-HUD IRQ gate and read-only native audio observers.

No ROM/output writer or emulator runner.  Native gameplay HUD qualification
remains root-owned: the first PPU preparation/font writes move eight CPU
cycles, while both final split writes retain their exact original offsets.
"""
from hashlib import sha256
from pathlib import Path
from py65.devices.mpu6502 import MPU
from verify_native_relocation import NesMPU
import compact_madeline_names_1226 as Asm

H = lambda data: sha256(data).hexdigest()
OLD = bytes.fromhex('488a482c0452ad380129010a0a8d0620a9008d2851a9208d052029f80a0aae37018d3701a9002403eaeaea8a4a4a4a0d37018e05208d06208e3701eaeaeaeaea68aa6840')
SOURCE = '''
IRQ:
 pha
 txa
 pha
 bit $5204
 lda $7307
 cmp #8
 beq Exit
 lda $0138
 and #1
 asl a
 asl a
 sta $2006
 lda #0
 sta $5128
 lda #32
 sta $2005
 ; A32 already satisfies AND F8.  Its removal funds the menu gate.
 asl a
 asl a
 ldx $0137
 sta $0137
 lda #0
 bit $03
 ; Three old NOPs retire: gate8 - redundantAND2 - NOP6 =0 cycles.
 txa
 lsr a
 lsr a
 lsr a
 ora $0137
 stx $2005
 sta $2006
 stx $0137
 nop
 nop
 nop
Exit:
 pla
 tax
 pla
 rti
'''


def plan(raw):
    assert len(OLD) == 68
    code,symbols = Asm.assemble(SOURCE,0x8000)
    assert len(code) == 68 and symbols['Exit'] == 0x8040
    assert code[0x40:0x44] == OLD[0x40:0x44] == bytes.fromhex('68aa6840')
    assert Asm.span(raw,126,0x8000,68) == OLD
    records = [dict(offset=Asm.off(126,0x8000),before=OLD,after=code,
                    role='Same68B nativeIRQ: Menu8 ACK/return; ordinary finalsplit timing retained')]
    image = Asm.apply(raw,records)
    assert Asm.apply(image,records,True) == raw
    return records,dict(source_only=True,installed=False,Mesen=False,new_allocation=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),
        physical_PRG=126,half_open=[0x8000,0x8044],Exit=0x8040,
        original_restore_PCs=[0x8040,0x8041,0x8042,0x8043],
        exact_preimage=OLD.hex(),exact_inverse=True,Mode8='Read5204 ACK, restoreAX/P andRTI; noPPU/CHR writes.',
        ordinary_timing='First2006,5128font andY32 preparation writes +8CPUcycles; final2005/2006 split writes exactlysameoffset; return4CPUcycles earlier.',
        native_HUD_qualified=False,scope='Normal initialized expandedMMC5 with physical8-window126 and CrossoverMenuState0..8.')


apply = Asm.apply


class Flat(bytearray):
    def __init__(self,code):
        super().__init__(65536)
        self[0x8000:0x8044] = code
        self[0xfffe:0x10000] = bytes.fromhex('0080')
        self.io,self.ack,self.clock,self.point = [],0,0,0
    def __getitem__(self,at):
        if at == 0x5204:
            self.ack += 1
            return 128
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        if isinstance(at,int) and hasattr(self,'io') and 0x2000 <= at < 0x6000:
            self.io.append((at,value,self.clock+3,self.point))
        super().__setitem__(at,value)


def _irq(m,menu,ctrl,scroll,status=0x31):
    m[0x7307],m[0x138],m[0x137],m[3] = menu,ctrl,scroll,(scroll*13+ctrl)&255
    m.io.clear()
    m.ack = 0
    c = NesMPU(memory=m,pc=0x5b00)
    c.a,c.x,c.y,c.p,c.sp = (ctrl*37+scroll)&255,ctrl^scroll,(ctrl-2*scroll)&255,status,0xd7
    before = c.a,c.x,c.y,c.p&0xcf,c.sp,c.pc
    live = bytes(m[0x1d8:0x200])
    c.irq()
    for steps in range(64):
        if (c.pc,c.sp) == (0x5b00,0xd7):
            break
        m.clock,m.point = c.processorCycles,c.pc
        c.step()
    else:
        raise AssertionError(('IRQ bound',hex(c.pc)))
    assert (c.a,c.x,c.y,c.p&0xcf,c.sp,c.pc) == before
    assert bytes(m[0x1d8:0x200]) == live and m[0x137] == scroll
    return c.processorCycles,tuple(m.io),m.ack


def qualify(raw):
    records,info = plan(raw)
    old,new = Flat(OLD),Flat(records[0]['after'])
    count,mode8,digest = 0,0,sha256()
    def check(menu,ctrl,scroll,status):
        nonlocal count,mode8
        a,b = _irq(old,menu,ctrl,scroll,status),_irq(new,menu,ctrl,scroll,status)
        if status & 4:
            assert a == b == (0,(),0)
        elif menu == 8:
            assert b[1] == () and a[2] == b[2] == 1
            mode8 += 1
        else:
            assert [(x[0],x[1]) for x in a[1]] == [(x[0],x[1]) for x in b[1]]
            assert [y[2]-x[2] for x,y in zip(a[1],b[1])] == [8,8,8,0,0]
            assert a[0]-b[0] == 4 and a[2] == b[2] == 1
        digest.update(bytes((menu,ctrl,scroll,status)))
        count += 1
    for menu in (0,8):
        for ctrl in range(256):
            for scroll in range(256):
                status = 0x30 | ((ctrl^scroll)&0xcb)
                check(menu,ctrl,scroll,status)
    for menu in range(1,8):
        for ctrl in (0,1,0xa8,0xa9,255):
            for scroll in range(256):
                check(menu,ctrl,scroll,0x31)
    for status in range(256):
        for menu in (0,8):
            check(menu,0xa9,0xad,status)
    return dict(passed=True,source_only=True,Mesen=False,files_written=0,installed=False,
        cases=count,Mode8_IRQ_cases=mode8,case_SHA256=digest.hexdigest(),
        all256_CTRL_and_scroll=True,all256_input_P=True,AXYP_SP_PC_live_stack_NewScroll_exact=True,
        ordinary_ordered_PPU_CHR_values_exact=True,final_split_cycle_offsets_exact=True,
        first_preparation_font_Y_cpu_cycle_delta=8,ordinary_return_cpu_cycle_delta=-4,
        Mode8_PPU_and_CHR_writes=0,Mode8_ACK_reads=1,placement=info)


def instrument_controller(text,image):
    """Append bounded audio/backend frame observers; retain all root checks.

    Entry is physical-bank qualified.  AudioTick closes only at its verified
    source caller's actual returnPC/SP; Gimmick HOST closes at9A0C with the
    unchanged entrySP and entry return word.  No callbacks register at runtime.
    """
    assert Asm.span(image,5,0xb7b4,9) == bytes.fromhex('ad450148a9858d4501')
    assert Asm.span(image,127,0xf0e8,6) == bytes.fromhex('2023aa4ccef0')
    assert Asm.span(image,126,0x9a0c,4) == bytes.fromhex('8d165160')
    anchor = 'local function choose(hero)'
    assert text.count(anchor) == 1
    observer = r'''
lazy.audio_frames={tick_entries=0,tick_returns=0,max_tick_depth=0,
 backend_entries=0,backend_returns=0,max_backend_depth=0,
 max_tick_cycles=0,max_backend_cycles=0,reentry_events={},deep_NMI_contexts={}}
local af=lazy.audio_frames
local ticks,backends={},{}
local function physical(a,t,b)
 local p=emu.convertAddress(a)
 return p and p.memType==t and p.address//8192==b
end
local function stackword(sp)
 local lo=emu.read(0x100+((sp+1)&255),emu.memType.nesDebug)
 local hi=emu.read(0x100+((sp+2)&255),emu.memType.nesDebug)
 return lo|(hi<<8)
end
local function point(s)
 local p=emu.convertAddress(s['cpu.pc'])
 return {PC=s['cpu.pc'],physical=p and p.address,memType=p and p.memType}
end
local function context(s,isNMI)
 local sp=s['cpu.sp']
 local lo=emu.read(0x100+((sp+2)&255),emu.memType.nesDebug)
 local hi=emu.read(0x100+((sp+3)&255),emu.memType.nesDebug)
 local v={frame=frame,scanline=s['ppu.scanline'],sp=sp,hero=rd(0x73c9),kind=rd(0x73ca),
  playing=rd(0x73cc),command=rd(0x73cd),nmi_disable=rd(0x139),
  stack_word=stackword(sp),tick_depth=#ticks,backend_depth=#backends,where=point(s)}
 if isNMI then
  v.interrupt_PC=lo|(hi<<8)
  v.interrupt_P=emu.read(0x100+((sp+1)&255),emu.memType.nesDebug)
  v.actual_native_NMI_prefix=emu.read(L.NonMaskableInterrupt,emu.memType.nesDebug)==0x48
   and emu.read(L.NonMaskableInterrupt+1,emu.memType.nesDebug)==0x8a
   and emu.read(L.NonMaskableInterrupt+2,emu.memType.nesDebug)==0x48
 end
 return v
end
local function entered(frames,kind,s,ret,returnSP)
 local f={sp=s['cpu.sp'],word=stackword(s['cpu.sp']),ret=ret,returnSP=returnSP,
  cycle=s['cpu.cycleCount'],observed=observed,context=context(s)}
 f.context.returnPC,f.context.returnSP=ret,returnSP
 frames[#frames+1]=f
 if observed then
  af[kind..'_entries']=af[kind..'_entries']+1
  af['max_'..kind..'_depth']=math.max(af['max_'..kind..'_depth'],#frames)
  if #frames>1 and #af.reentry_events<8 then
   af.reentry_events[#af.reentry_events+1]={kind=kind,inner=f.context,outer=frames[#frames-1].context}
  end
 end
end
emu.addMemoryCallback(guarded(function()
 if not physical(0xb7b4,emu.memType.nesPrgRom,5)then return end
 local s=emu.getState();local ret=(stackword(s['cpu.sp'])+1)&65535
 assert(ret==0xf0eb,'Bound physical5 AudioTick source caller return')
 entered(ticks,'tick',s,ret,(s['cpu.sp']+2)&255)
end),emu.callbackType.exec,0xb7b4)
emu.addMemoryCallback(guarded(function()
 local f=ticks[#ticks];if not f then return end
 local s=emu.getState()
 if s['cpu.sp']~=f.returnSP then return end
 assert(s['cpu.pc']==f.ret,'Actual AudioTick returnPC')
 ticks[#ticks]=nil
 if f.observed then
  af.tick_returns=af.tick_returns+1
  af.max_tick_cycles=math.max(af.max_tick_cycles,s['cpu.cycleCount']-f.cycle)
 end
end),emu.callbackType.exec,0xf0eb)
emu.addMemoryCallback(guarded(function()
 if not physical(0xdf00,emu.memType.nesWorkRam,6)or rd(0x73c9)~=72
  or emu.read(4*8192+0x1ff0,emu.memType.nesWorkRam)~=101 then return end
 local s=emu.getState();entered(backends,'backend',s,0x9a0c,s['cpu.sp'])
end),emu.callbackType.exec,0xdf00)
emu.addMemoryCallback(guarded(function()
 local f=backends[#backends];if not f then return end
 if not physical(0x9a0c,emu.memType.nesPrgRom,126)then return end
 local s=emu.getState()
 if s['cpu.sp']~=f.returnSP then return end
 assert(stackword(s['cpu.sp'])==f.word,'Actual Gimmick HOST return frame')
 backends[#backends]=nil
 if f.observed then
  af.backend_returns=af.backend_returns+1
  af.max_backend_cycles=math.max(af.max_backend_cycles,s['cpu.cycleCount']-f.cycle)
 end
end),emu.callbackType.exec,0x9a0c)
emu.addMemoryCallback(guarded(function()
 if observed and depth>1 and #af.deep_NMI_contexts<8 then
  af.deep_NMI_contexts[#af.deep_NMI_contexts+1]=context(emu.getState(),true)
 end
end),emu.callbackType.exec,L.NonMaskableInterrupt)
'''
    text = text.replace(anchor,observer+'\n'+anchor,1)
    finish = ' observed=false\n assert(lazy.blank_frames==0'
    assert text.count(finish) == 1
    return text.replace(finish,
        ' af.final_active_ticks=#ticks;af.final_active_backends=#backends\n'+finish,1)
