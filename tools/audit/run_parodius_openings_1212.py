"""Root's private comparison of the same naturally empty openings. No captures."""
from pathlib import Path
import json
import run_darkwing_music_baselines_native_1211 as N

B,H=N.Base,N.H
PARENT='adb520b5d99a540b62c74d88ce2cded9d393bcd6cca1bf1e423296bb7b2d9d8b'
NAMES=('OCTOPUS','TWINBEE','PENTAROU','VIC VIPER','KIRBY','SMB3 MARIO','DARKWING DUCK',
       'FF FIGHTER','FF WHITE MAGE','FF BLACK MAGE','FF THIEF')
BASE=B.ROOT/'build/pa-openings-base-1212/receipt.json'


def controller(image,row):
    text=N.controller(image,row)
    if row['name'] in NAMES[:3]:
        for old,new in (('ticks<48','ticks<16'),('ticks==48','ticks==16'),
                        ('ticks<64','ticks<32'),('ticks==64','ticks==32'),
                        ('ticks>=64','ticks>=32'),('idle48','idle16'),
                        ('64 actual Main completions','32 actual Main completions'),
                        ('empty64-Main','empty32-Main')):
            assert old in text
            text=text.replace(old,new)
        B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def run(image,mode,out,names=NAMES):
    assert mode in ('baseline','candidate','downloads')
    raw=B.ROM.read_bytes()
    assert H(raw)==(H(image) if mode=='downloads' else PARENT)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    assert set(B.SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    old=script.read_bytes()
    guard=B.check(B.ROM)
    assert not guard['matching_patch_files']
    roster=B.O.G.Current.Cadence.Previous.roster(image)
    assert set(names)<=roster.keys(),(set(names)-roster.keys(),[k for k in roster if 'MARIO' in k])
    q=dict(passed=False,mode=mode,ROM_SHA256=H(image),cases={},captures=0,source_SHA256=H(Path(__file__).read_bytes()))
    def save():
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        if mode=='candidate':target.write_bytes(image)
        for name in names:
            script.write_bytes(controller(image,roster[name]).encode())
            run=B.Native.run(script,target if mode=='candidate' else B.ROM,B.SHARED/'capture',H(image),120,long_no_capture=True)
            obs=run.pop('receipt')
            assert run['passed'] and not run['images'] and not run['outputs_written'],(name,obs.get('reason'))
            updates=32 if name in NAMES[:4] else 64
            assert obs['measured_Main']==updates and obs['script_RAM_writes']==0
            frames=obs['audio']['frames']
            assert len(frames)>=updates
            hw=[f['events'] for f in frames[:updates]]
            row=q['cases'][name]=dict(result=run,measured_Main=updates,lag=obs['native_lag_NMI'],
                APU_SHA256=H(json.dumps(hw,separators=(',',':')).encode()),writes=sum(map(len,hw)))
            print(mode,name,row['lag'],row['writes'],row['APU_SHA256'][:12],flush=True)
            assert row['writes']
            save()
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:580]
        raise
    finally:
        script.write_bytes(old)
        if mode=='candidate':target.write_bytes(raw)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        assert set(B.SHARED.iterdir())=={script,target}
        save()
    return q


if __name__=='__main__':
    run(B.ROM.read_bytes(),'baseline',BASE)
