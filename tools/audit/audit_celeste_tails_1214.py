"""Watch physical tail reads during natural roster selection and 1-1 openings."""
import json
from run_mini_music_1214 import B,Q,G,H,native
from pathlib import Path
OUT=Path('build/celeste-tails-1214/proof.json')
PIN='be2e5e3bf9373d02e47593b5965a14aff3ec281cd5b22b51d0cef411160d52fb'
# Boundaries in bytes, rounded to complete 8x16 sprite pairs. Exclude
# Darkwing 300 (transparent tiles $38..$3C) and Excitebike 733 entirely.
STARTS={91:224,386:128,388:128,390:128,392:128,704:64,705:192,706:192,
        707:160,715:128,721:128,727:160}
PAGES=tuple(STARTS)
def controller(raw,row):
    t=Q.R.Open.controller(raw,row)
    init=['local tails={}']
    for p in PAGES:
        init.append(f"""emu.addMemoryCallback(function(a)
 local j={p}
 tails[j]=(tails[j] or 0)+1
end,emu.callbackType.read,{p*1024+STARTS[p]},{p*1024+1023},emu.cpuType.nes,emu.memType.nesChrRom)""")
    t=G.one(t,'local function finish(ok,why)','\n'.join(init)+'\nlocal function finish(ok,why)')
    return G.one(t,'audio=audio,phases=phases,','audio={},tails=tails,phases=phases,')
def main():
    raw=B.ROM.read_bytes()
    assert H(raw)==PIN and not B.check(B.ROM)['matching_patch_files']
    assert all(not any(raw[1048592+p*1024+STARTS[p]:1048592+p*1024+1024]) for p in PAGES)
    roster=Q.R.PREV.roster(raw)
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    OUT.parent.mkdir(exist_ok=True)
    starts=list(STARTS.values())
    q=json.loads(OUT.read_bytes())if OUT.exists()else dict(parent=PIN,pages=PAGES,starts=starts,reads={},scope='Physical CHR reads from per-page start through 1023, menu and opening only.')
    assert q['parent']==PIN and tuple(q['pages'])==PAGES and q['starts']==starts
    priority=('VIC','MAC','DARKWING','SUNNY','CELESTE','GOKU','RASH','PENTAR','KONG','MEGA MAN','OCTOP','TWIN','TYSON','LEWIS')
    try:
        for name in sorted(roster,key=lambda n:not any(s in n for s in priority)):
            if name in q['reads']:continue
            d=native(script,B.ROM,raw,controller(raw,roster[name]))['tails']
            print(name,d,flush=True)
            q['reads'][name]=d
            OUT.write_text(json.dumps(q,indent=2)+'\n')
    finally:script.write_bytes(idle)
    assert len(q['reads'])==len(roster)==101
if __name__=='__main__':main()
