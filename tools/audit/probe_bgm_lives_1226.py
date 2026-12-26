"""Compare installed and private lives timings under identical controller routes."""
import json,base64,sys
from pathlib import Path
from probe_bgm_private_1226 import trial,H,observe
C=observe.Capture

def run(names,build=trial,output='bgm-private-lives-1226.json'):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    image,_=build(raw)
    root=C.T.B.SHARED
    script=root/'controller.lua'
    rom=root/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and rom.read_bytes()==raw
    rows={}
    try:
        for label,data in [('baseline',raw),('private',image)]:
            rom.write_bytes(data)
            roster=C.T.Q.R.PREV.roster(data)
            for name in names:
                text=C.controller(data,roster[name],transition=True,settled=True)
                if label=='private':
                    loc=image[1048592+493*1024+512:1048592+494*1024]
                    exp=(loc[:466]+loc[466:491][::-1]+loc[491:510][::-1]).hex()
                    hook="""
local expected='EXPECTED'
local monitor=false
emu.addMemoryCallback(guarded(function(pc)
 local p=emu.convertAddress(pc)
 if p and p.address//8192==14 then monitor=true;qm.io={}end
end),emu.callbackType.exec,0xa3e5)
local function log(a,v)
 if monitor and #qm.io<50 then qm.io[#qm.io+1]=string.format('%04x=%02x',a,v)end
end
emu.addMemoryCallback(guarded(log),emu.callbackType.write,0x2000,0x2006)
emu.addMemoryCallback(guarded(log),emu.callbackType.write,0x5120,0x5130)
emu.addMemoryCallback(guarded(function(a,v)
 if monitor and #qm.io<16 then log(a,v)end
end),emu.callbackType.read,0x2007)
emu.addMemoryCallback(guarded(function(pc)
 local p=emu.convertAddress(pc)
 if not lifeArmed or not p or p.address~=4*8192+0x1a2c then return end
 local count=0
 qm.bad={}
 for i=0,509 do
  local at=i<466 and 0x1a2c+i or i<491 and 0x1767+i-466 or 0x1943+i-491
  local value=emu.read(4*8192+at,emu.memType.nesWorkRam)
  if value~=tonumber(expected:sub(2*i+1,2*i+2),16) then
   count=count+1
   if count<=8 then qm.bad[#qm.bad+1]={i,value}end
  end
 end
 qm.mismatches=count
end),emu.callbackType.exec,0xda2c)
""".replace('EXPECTED',exp)
                    at=text.rindex('emu.addEventCallback(')
                    text=text[:at]+hook+text[at:]
                    text=text.replace("qm.loading_PC_pages=qm.loading_PC_pages", "qm.last_pc=pc;qm.loading_PC_pages=qm.loading_PC_pages")
                script.write_text(text,encoding='utf-8')
                r=C.T.B.Native.run(script,rom,Path('build/bgm-dpad-current-1225/capture'),H(data),180)
                m=r['receipt']['qm']
                if not r['passed']:
                    print(r['receipt'].get('reason'),m.get('io'),m.get('last_pc'),m.get('bad'),m.get('mismatches'),m.get('loading_PC_pages'),m.get('controller_frame_phases'),flush=True)
                    rows.setdefault(name,{})[label]=dict(failed=r['receipt'].get('reason'))
                    continue
                contract=C.stage_display_contract(name,roster[name],m['menu_name_tiles'],m['stage_top_name_row'],m['stage_hud_values'])
                if not contract['passed'] or len(r['images'])!=2:print(len(r['images']),contract,flush=True)
                row=dict(mismatches=m.get('mismatches'),display=contract['passed'],controller=r['script_SHA256'],images=[H(base64.b64decode(x['base64'])) for x in r['images']],
                    entry=m['lives']['frame']-m['confirm_frame'],exit=m['first_stage_frame']-m['lives']['frame'])
                print(name,label,row['entry'],row['exit'],flush=True)
                rows.setdefault(name,{})[label]=row
    finally:
        script.write_bytes(idle)
        rom.write_bytes(raw)
    (Path('docs/qa')/output).write_text(json.dumps(dict(parent=H(raw),
        private=H(image),rows=rows,scope='Frame deltas include intentional screen timer. No installation.'),indent=2)+'\n')

if __name__=='__main__':
    run(sys.argv[1:])
