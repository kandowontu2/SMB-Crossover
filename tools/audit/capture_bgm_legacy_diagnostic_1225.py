"""Four native legacy BGM portrait screenshots, kept in one receipt."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import capture_bgm_portrait_native_1215 as B

H=lambda b:sha256(b).hexdigest()
PIN='d8c642cfda285525b9064b3169c8c9e83001781167de67aa84c60cdd27504e09'


def controller(raw):
    text=B.controller(raw,0)
    start=text.index(' for n=1,128 do if r(\'SoundTestHero\')==0')
    end=text.index('\nend)\n',start)
    task='''
 local function sample(label)
  local row={label=label,hero=r('SoundTestHero'),kind=r('SoundTestKind'),playing=r('SoundTestPlaying'),
   hardware_CHR={},logical_CHR={},modes={},hardware_OAM={},foreground_OAM={},palette={}}
  for k,v in pairs(chrRegs)do row.hardware_CHR[k]=v end
  for i=0,11 do row.logical_CHR[#row.logical_CHR+1]=emu.read(0x147+i,emu.memType.nesDebug)end
  for i=0,14 do row.modes[#row.modes+1]=emu.read(0x13e0+i,emu.memType.nesWorkRam)end
  for i=0,255 do row.hardware_OAM[#row.hardware_OAM+1]=emu.read(i,emu.memType.nesSpriteRam)
   row.foreground_OAM[#row.foreground_OAM+1]=emu.read(0x200+i,emu.memType.nesDebug)end
  for i=0,31 do row.palette[#row.palette+1]=emu.read(0x3f00+i,emu.memType.nesPpuDebug)end
  results[#results+1]=row;print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))
 end
 for _,hero in ipairs({0,2})do
  for n=1,128 do if r('SoundTestHero')==hero then break end;press('down')end
  assert(r('SoundTestHero')==hero,'Requested genuine legacy identity');wait(12);sample('before_A')
  press('a');wait(60)
  for n=1,600 do if hardwareMask&24~=0 and r('SoundTestCommand')==0 then break end;wait(1)end
  wait(4);sample('after_A');press('start')
 end
 finish(true,'Four legacy BGM portraits; diagnostic images, no canonical acceptance assertion')
'''
    return text[:start]+task+text[end:]


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    script,target=B.T.B.SHARED/'controller.lua',B.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        script.write_text(controller(raw),encoding='utf-8')
        r=B.T.B.Native.run(script,target,a.output/'capture',PIN,180)
    finally:script.write_bytes(idle)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),ROM_SHA256=PIN,passed=r['passed'],receipt=r['receipt'],
        images=r['images'],script_SHA256=r['script_SHA256'],emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],
        scope='Four bounded screenshots for Mario/MegaMan before and afterA. No canonical correctness claim; inspect actual pixels and CHR against character-select assets.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());assert 'legacy_canonical_diagnostic'not in outer
    outer['legacy_canonical_diagnostic']=q;t=path.with_suffix('.tmp');t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(path)
    assert r['passed']and len(r['images'])==4,r['receipt'].get('reason')
    print('LEGACY_BGM_DIAGNOSTIC',[(x['hero'],x['label'])for x in r['receipt']['results']],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
