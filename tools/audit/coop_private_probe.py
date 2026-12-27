"""Private controller-driven MMC5 co-op experiment. Never install this overlay."""
from hashlib import sha256
from unittest.mock import patch
import json
from pathlib import Path
import qualify_deferred_music_native_1226 as native

def run():
    parent=native.Lives.T.B.ROM.read_bytes()
    assert sha256(parent).hexdigest()=='0293b56c55700e0ae3627921847c9475acbc3deae64cdbdc04ea0e28336dbb39'
    import compose_deferred_music_1226 as C
    roster_base=C.source_parent(parent)
    from coop_mario_kernel import probe
    image=probe(parent)
    original=native.Lives.controller
    def controller(*args,**kwargs):
        text=original(*args,**kwargs)
        text=text.replace('#qm.stage_Main_costs>=4','#qm.stage_Main_costs>=186')
        text=text.replace("if ticks>=64 then","if ticks>=64 and not qm.lives_captured then")
        return text+"""
emu.addEventCallback(guarded(function()
 if not qm.stage_Main_costs then return end
 local n=#qm.stage_Main_costs
 emu.setInput({right=(n>=50 and n<64) or (n>=120 and n<161),a=n==55 or (n>=142 and n<158)},0,0)
 emu.setInput({select=n>=12 and n<20,right=n>=70 and n<103,a=n>=80 and n<93,left=n>=121 and n<140},1,1)
 if n%10==0 then
  local s=''
  for _,i in ipairs({15,0x75,0xbd,0xdc,0xdd,0x71f,0x5c00,0x5c01,0x5c02,0x5c03,0x5c04,0x5c05}) do s=s..string.format('%02x ',r(i)) end
  for i=16,23 do s=s..string.format('%02x',r(512+i)) end
  qm.dual=qm.dual or {};qm.dual[tostring(n)]=s
 end
end),emu.eventType.inputPolled)
"""
    import subprocess
    launch=subprocess.Popen
    def dual(cmd,*a,**kw):
        if isinstance(cmd,list) and "--testRunner" in cmd:
            cmd=cmd[:2]+["--nes.autoConfigureInput=false","--nes.port2.type=NesController"]+cmd[2:]
        return launch(cmd,*a,**kw)
    with patch.object(subprocess,"Popen",dual),patch.object(native.Lives,'controller',controller):
        result=native.verify_game(image,names=('MARIO',),roster_source=roster_base,
            receipt_name='coop-private-probe.json')
    samples=result['rows']['MARIO']['receipt']['qm']['dual']
    def at(n):
        return bytes.fromhex(samples[str(n)])
    assert at(10)[6]!=0xc2 and at(20)[6]==0xc2
    assert at(60)[2]<0xb0 and at(60)[8]==0xc0
    assert at(100)[2]==0xb0 and at(100)[8]<0xc0
    assert at(130)[3:5]==bytes([1,2])
    assert at(120)[1]<at(130)[1]<at(140)[1]
    assert at(120)[7]>at(130)[7]>at(140)[7]
    assert at(140)[1]>at(140)[7] and at(140)[8]==0xc0
    assert at(180)[5]>0 and at(180)[5]+at(180)[7]==at(140)[7]
    for n in range(20,181,10):
        row=at(n)
        assert row[12]==row[16]==row[8]
        assert sorted([row[15],row[19]])==[row[7],row[7]+8]
        assert row[14]==row[18] and row[14]&3==1
    result['scope']='Private Mario pair opening only. P2 Select joins, separate jumps, opposite directions, crossing, landing and camera offset. OAM checked, no visual or full-stage certification.'
    result['sample_format']='hex engine p1x p1y pad1 pad2 scroll join p2screenX p2top p2vy p2previous lastScroll OAM16..23'
    result['synthetic_goomba_checks']=check_contacts()
    result['dual_checks_passed']=True
    Path('docs/qa/coop-private-probe.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('Co-op opening checks passed')

def check_contacts():
    from py65.devices.mpu6502 import MPU
    from coop_mario_kernel import SOURCE,assemble
    code=assemble('contact:'+SOURCE.split('contact:')[1],0xa800)
    for slot in range(6):
        for mode in ('stomp','side','above','foreign','old','next_page'):
            cpu=MPU()
            m=cpu.memory
            cpu.pc=0xa800
            m[cpu.pc:cpu.pc+len(code)]=code
            m[0x5c01:0x5c04]=[64,192 if mode=='side' else 160 if mode=='above' else 181,4]
            m[0x0571],m[0xbd]=24,176
            m[0x071f]=224
            m[0x10+slot]=1
            m[0x17+slot]=5 if mode=='foreign' else 6
            m[0x1f+slot]=4 if mode=='old' else 0
            m[0x5d+slot]=2 if mode=='next_page' else 1
            m[0x76+slot]=32
            m[0xa5+slot]=1
            m[0xbe+slot]=192
            for _ in range(512):
                if m[cpu.pc]==0x60:break
                cpu.step()
            else:raise AssertionError('contact loop')
            assert (m[0x0571],m[0xbd])==(24,176)
            if mode=='stomp':
                assert m[0x1f+slot]==4 and m[0x793+slot]==16
                assert m[0x5c03]==252 and m[0x105]==4
                assert m[0x114+slot]==64 and m[0x11b+slot]==192
            elif mode=='side':
                assert m[0x5c01]==24 and m[0x5c0c]==64 and not m[0x1f+slot]
            else:
                assert not m[0x105] and not m[0x5c0c] and m[0x5c03]==4
    return 36

if __name__=='__main__':run()
