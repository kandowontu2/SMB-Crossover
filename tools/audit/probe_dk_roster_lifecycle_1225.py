"""Root roster visit/leave/revisit observations with four bounded PNGs."""
from pathlib import Path
from hashlib import sha256
import argparse,base64,json
import capture_lives_native_1214 as C

H=lambda b:sha256(b).hexdigest()
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'


def controller(raw,row):
    text=C.controller(raw,row,settled=True)
    old='right=pad&1~=0,down=pad&4~=0'
    assert text.count(old)==1;text=text.replace(old,'right=pad&1~=0,left=pad&2~=0,down=pad&4~=0,up=pad&8~=0')
    start=text.index('local task=coroutine.create(function()');end=text.index('\nend)\n',start)+len('\nend)')
    task='''local function settled()
 for i=1,12 do coroutine.yield()end
 ready(function()return r(0x775)==0 and r(0x146)==0 and r(0x2fb)&128==0 end)
end
local function sample(label)
 local q={label=label,frame=frame,slot=r(0x7309),raw=r(0x6002),hardware_mask=hardwareMask,
  palette={},OAM={},CHR={},metadata={},nametable={},pending=r(0x2fb),queue_offset=r(0x4ae)}
 for k,v in pairs(chrRegs)do q.CHR[k]=v end
 for i=0,31 do q.palette[#q.palette+1]=emu.read(0x3f00+i,emu.memType.nesPpuDebug)end
 for i=0,255 do q.OAM[#q.OAM+1]=emu.read(i,emu.memType.nesSpriteRam)end
 for i=0,14 do q.metadata[#q.metadata+1]=emu.read(0x13e0+i,emu.memType.nesWorkRam)end
 for i=0,1023 do q.nametable[#q.nametable+1]=emu.read(0x2000+i,emu.memType.nesPpuDebug)end
 qm.roster_lifecycle=qm.roster_lifecycle or {};qm.roster_lifecycle[#qm.roster_lifecycle+1]=q
 print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
end
local task=coroutine.create(function()
 ready(function()return frame>=70 and r(0x6004)==1 and r(0x775)==0 end)
 press(16);ready(function()return r(0x7307)==2 and r(0x775)==0 end)
 assert(r(0x7309)==0,'Initial roster slot');settled();sample('before_DK_visit')
 for _,b in ipairs(C.directions)do press(b)end
 assert(r(0x7309)==C.slot,'Actual DK slot');settled();sample('DK_highlighted')
 press(1);assert(r(0x7309)~=C.slot,'Move right away from DK');settled();sample('after_DK_leave')
 press(2);assert(r(0x7309)==C.slot,'Revisit DK');settled();sample('DK_revisited')
 finish(true,'Actual DK roster visit, leave and revisit');return
end)'''
    return text[:start]+task+text[end:]


def main(a):
    a.output.mkdir(parents=True,exist_ok=True)
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    row=C.T.Q.R.PREV.roster(raw)['DONKEY KONG']
    script=C.T.B.SHARED/'controller.lua';target=C.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        script.write_text(controller(raw,row),encoding='utf-8')
        r=C.T.B.Native.run(script,target,a.output/'capture',PIN,180)
    finally:script.write_bytes(idle)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),ROM_SHA256=PIN,passed=r['passed'],receipt=r['receipt'],
        script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],images=[])
    for index,item in enumerate(r['images']):
        data=base64.b64decode(item['base64']);name='roster-'+str(index)+'.png';(a.output/name).write_bytes(data)
        q['images'].append(dict(path=name,SHA256=H(data)))
    path=a.output/'receipt.json';temp=path.with_suffix('.tmp');temp.write_text(json.dumps(q,separators=(',',':'))+'\n');temp.replace(path)
    assert r['passed']and len(r['images'])==4,r['receipt'].get('reason')
    print('DK_ROSTER_LIFECYCLE',[(x['label'],x['slot'])for x in r['receipt']['qm']['roster_lifecycle']],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
