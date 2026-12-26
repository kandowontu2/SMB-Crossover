"""Root canonical-art diagnostic after visiting expanded portraits."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import capture_bgm_legacy_diagnostic_1225 as B

H=lambda b:sha256(b).hexdigest()


def controller(raw):
    text=B.controller(raw)
    old=' for _,hero in ipairs({0,2})do\n'
    assert text.count(old)==1
    new=old+'''
  local previous=hero==0 and65 or66
  for n=1,128 do if r('SoundTestHero')==previous then break end;press('down')end
  assert(r('SoundTestHero')==previous,'Actual expanded precursor');wait(12)
'''
    return text.replace(old,new,1).replace('and65 or66','and 65 or 66')


def main(a):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==B.PIN
    script,target=B.B.T.B.SHARED/'controller.lua',B.B.T.B.SHARED/'candidate.nes';idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        script.write_text(controller(raw),encoding='utf-8')
        r=B.B.T.B.Native.run(script,target,a.output/'capture',B.PIN,180)
    finally:script.write_bytes(idle)
    q=dict(source_SHA256=H(Path(__file__).read_bytes()),engine_source_SHA256=H(Path(B.__file__).read_bytes()),
        ROM_SHA256=B.PIN,passed=r['passed'],receipt=r['receipt'],images=r['images'],script_SHA256=r['script_SHA256'],
        emulator_SHA256=r['emulator_SHA256'],seconds=r['seconds'],scope='Mini65→Mario0 andCeleste66→Mega2, before/afterA, actualcontrolleronly.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());assert 'legacy_after_expanded'not in outer
    outer['legacy_after_expanded']=q;t=path.with_suffix('.tmp');t.write_text(json.dumps(outer,separators=(',',':'))+'\n');t.replace(path)
    assert r['passed']and len(r['images'])==4,r['receipt'].get('reason')
    print('LEGACY_AFTER_EXPANDED',[(x['hero'],x['label'])for x in r['receipt']['results']],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);main(p.parse_args())
