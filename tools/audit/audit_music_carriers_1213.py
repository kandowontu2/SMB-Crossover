"""Observe potential music storage on the installed ROM without changing CHR."""
import json,sys
from pathlib import Path
import run_chr_alias_native_1212 as Base
from run_music_directory_1213 import PIN,B,H

OUT=Path('build/music-carriers-1213/reads.json')
PAGES=(511,512,519,523,667,735,846,925,933,943)
SPANS=[(p,0,1024) for p in PAGES]+[(724,992,1024),(726,992,1024),(727,160,1024),(740,0,1024)]

def controller(raw,row):
    text=Base.Open.controller(raw,row)
    hooks=['local musicPages={}']
    for p,a,z in SPANS:
        hooks.append(f'''emu.addMemoryCallback(function()
 musicPages['p{p}']=(musicPages['p{p}'] or 0)+1
end,emu.callbackType.read,{p*1024+a},{p*1024+z-1},emu.cpuType.nes,emu.memType.nesChrRom)''')
    for a,b in [('local function finish(ok,why)','\n'.join(hooks)+'\nlocal function finish(ok,why)'),
                ('audio=audio,phases=phases,','audio=audio,musicPages=musicPages,phases=phases,')]:
        assert text.count(a)==1
        text=text.replace(a,b)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text

def main():
    raw=B.ROM.read_bytes()
    assert H(raw)==PIN and not B.check(B.ROM)['matching_patch_files']
    roster=B.O.G.Current.Cadence.Previous.roster(raw)
    assert len(roster)==101
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    OUT.parent.mkdir(exist_ok=True,parents=True)
    q=json.loads(OUT.read_bytes()) if OUT.exists() else dict(parent=PIN,reads={},spans=SPANS)
    assert q['parent']==PIN and list(map(tuple,q['spans']))==SPANS
    names=sys.argv[1:] or list(roster)
    if names==['--remap']:
        return remap(raw,roster,script,idle)
    if names==['--priority']:
        names=[n for n in roster if any(k in n for k in (
            'BOWSER','RASH','ZITZ','SUNNY','CELESTE','GRANT','SIMON','ALUCARD',
            'PENTAR','OCTOP','TWIN','VIC','KONG','GOKU','ARTHUR','ZELDA','SMB3'))]
    try:
        for name in names:
            if name in q['reads']:continue
            script.write_text(controller(raw,roster[name]),encoding='utf8')
            res=B.Native.run(script,B.ROM,B.SHARED/'capture',PIN,105,long_no_capture=True)
            obs=res['receipt']
            assert res['passed'] and not res['images'] and not res['outputs_written'],(name,obs.get('reason'))
            assert obs['script_RAM_writes']==0
            q['reads'][name]=obs['musicPages']
            print(name,obs['musicPages'],flush=True)
            OUT.write_text(json.dumps(q)+'\n')
    finally:
        script.write_bytes(idle)
        assert raw==B.ROM.read_bytes()==(B.SHARED/'candidate.nes').read_bytes()

def remap(raw,roster,script,idle):
    import component_music_carriers_1213 as C
    image=C.compose(raw)
    target=B.SHARED/'candidate.nes'
    assert target.read_bytes()==raw
    names=[n for n in roster if any(k in n for k in ('BOWSER','HOGAN','DIBIASE','BAM BAM','HONKY','SAVAGE','ANDRE'))]
    print(names,flush=True)
    assert len(names)==8
    result={}
    try:
        target.write_bytes(image)
        for n in names:
            script.write_text(controller(image,roster[n]),encoding='utf8')
            res=B.Native.run(script,target,B.SHARED/'capture',H(image),105,long_no_capture=True)
            obs=res['receipt']
            assert res['passed'] and not res['images'] and not res['outputs_written'],(n,obs.get('reason'))
            counts=obs['musicPages']
            print(n,counts,flush=True)
            assert not counts.get('p667') and not counts.get('p933')
            assert counts.get('p943' if 'BOWSER' in n else 'p512',0)>0
            result[n]=counts
        OUT.with_name('remap.json').write_text(json.dumps(dict(candidate=H(image),reads=result))+'\n')
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
        assert B.ROM.read_bytes()==raw

if __name__=='__main__':main()
