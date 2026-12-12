"""Current native PPU-read census for a possible music archive; no allocation."""
from pathlib import Path
import json
import run_parodius_openings_1212 as Open

B,H=Open.B,Open.H
PIN='4fa5043c6dc1f613f24be804366ea1db36c6f33a2e3bd2e3521aef92b139ade9'
OUT=B.ROOT/'build/celeste-chr-tail-reads-1212/receipt.json'

EXTRA=r'''
local chrReads={}
for page=740,755 do chrReads[page]=0 end
emu.addMemoryCallback(function(address)
 local page=address//1024
 if page<740 or page>755 then
  local p=emu.convertAddress(address,emu.memType.nesPpuMemory)
  if not p or p.memType~=emu.memType.nesChrRom then return end
  page=p.address//1024
 end
 if chrReads[page]then chrReads[page]=chrReads[page]+1 end
end,emu.callbackType.read,740*1024,756*1024-1,emu.cpuType.nes,emu.memType.nesChrRom)
local function chrReport()
 local pages={};local prefix=0;local tail=0
 for page=740,755 do
  local n=chrReads[page]
  pages[#pages+1]={page,n}
  if page<743 then prefix=prefix+n else tail=tail+n end
 end
 return {pages=pages,prefix_reads=prefix,tail_reads=tail}
end
'''


def controller(image,row):
    text=Open.controller(image,row)
    for before,after in(('local function finish(ok,why)',EXTRA+'\nlocal function finish(ok,why)'),
        ('audio=audio,phases=phases,','chr=chrReport(),audio=audio,phases=phases,')):
        assert text.count(before)==1;text=text.replace(before,after,1)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text);return text


def main():
    raw=B.ROM.read_bytes();assert H(raw)==PIN
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}and not guard['matching_patch_files']
    q=dict(passed=False,ROM_SHA256=PIN,captures=0,CHR_changes=0,allocation_granted=False,
        scope='Controller-only Celeste cold title/roster/lives and64Main opening, with physical PPU read counters. This is observed coverage, not full-publisher closure.')
    try:
        roster=B.O.G.Current.Cadence.Previous.roster(raw)
        script.write_bytes(controller(raw,roster['CELESTE MARIO']).encode())
        result=B.Native.run(script,B.ROM,B.SHARED/'capture',PIN,120,long_no_capture=True)
        obs=result.pop('receipt');q.update(result=result,observation={k:obs[k]for k in('chr','measured_Main','script_RAM_writes','native_lag_NMI')})
        assert result['passed']and not result['images']and not result['outputs_written'],obs.get('reason')
        assert obs['measured_Main']==64 and obs['script_RAM_writes']==0
        assert obs['chr']['prefix_reads']>0,'Positive control: actual Celeste prefix must be read'
        assert obs['chr']['tail_reads']==0,'Candidate tail was actually read'
        q.update(passed=True,bindings={Path(x).relative_to(B.ROOT).as_posix():H(Path(x).read_bytes())for x in(__file__,Open.__file__)})
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:
        script.write_bytes(idle);assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('Celeste CHR read census',q.get('observation'),q['passed'],flush=True)


if __name__=='__main__':main()
