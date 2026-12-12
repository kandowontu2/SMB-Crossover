"""Root queue: roster cold openings and real physical PPU reads after aliasing."""
from pathlib import Path
import json
import run_parodius_openings_1212 as Open
import component_chr_zero_alias_local_1212 as C

B,H=Open.B,Open.H
OUT=C.ROOT/'build/chr-alias-native-1212/receipt.json'


def controller(image,row):
    text=Open.controller(image,row)
    extra='''
local reclaimedReads=0
local celestePositive=0
local function forbidden()reclaimedReads=reclaimedReads+1 end
'''
    for page in C.Prior.TARGETS:
        extra+=f'emu.addMemoryCallback(forbidden,emu.callbackType.read,{page*1024},{(page+1)*1024-1},emu.cpuType.nes,emu.memType.nesChrRom)\n'
    extra+='''
emu.addMemoryCallback(function()celestePositive=celestePositive+1 end,emu.callbackType.read,740*1024,743*1024-1,emu.cpuType.nes,emu.memType.nesChrRom)
'''
    for before,after in(('local function finish(ok,why)',extra+'\nlocal function finish(ok,why)'),
        ('audio=audio,phases=phases,','chr_alias={forbidden_reads=reclaimedReads,celeste_prefix_reads=celestePositive},audio=audio,phases=phases,')):
        assert text.count(before)==1;text=text.replace(before,after,1)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PIN
    proof=json.loads(C.OUT.read_bytes());assert proof['passed']
    assert next(v for k,v in proof['bindings'].items()if Path(k).name==Path(C.__file__).name)==H(Path(C.__file__).read_bytes())
    image=C.compose(raw);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and set(B.SHARED.iterdir())=={target,script}and not guard['matching_patch_files']
    q=dict(passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),rows=[],captures=0,
        installed=False,allocation_granted=False,source_proof_SHA256=H(C.OUT.read_bytes()),
        scope='All101 current identities: real cold title/roster/lives and32/64Main opening. Physical PPU alias-page read rejection. Observed coverage, not complete runtime control-flow or full-level qualification.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        roster=B.O.G.Current.Cadence.Previous.roster(image);assert len(roster)==101
        for name,row in roster.items():
            script.write_text(controller(image,row),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),90,long_no_capture=True)
            obs=result.pop('receipt')
            assert result['passed']and not result['images']and not result['outputs_written'],(name,obs.get('reason'))
            assert obs['script_RAM_writes']==0 and obs['chr_alias']['forbidden_reads']==0,(name,obs['chr_alias'])
            frames=obs['audio']['frames'];audio=[f['events']for f in frames]
            record=dict(name=name,Main=obs['measured_Main'],lag=obs['native_lag_NMI'],
                CHR=obs['chr_alias'],APU_SHA256=H(json.dumps(audio,separators=(',',':')).encode()),result=result)
            q['rows'].append(record);save();print('CHR alias',len(q['rows']),name,record['lag'],flush=True)
        assert sum(r['CHR']['celeste_prefix_reads']for r in q['rows'])>0
        q.update(passed=True,source_SHA256=H(Path(__file__).read_bytes()))
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        save()


if __name__=='__main__':main()
