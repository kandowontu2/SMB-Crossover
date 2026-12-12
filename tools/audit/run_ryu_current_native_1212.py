"""Root-owned current NG source/hardware check; one receipt and no captures."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_ryu_current_1212 as C
import run_ryu_music_native_1211 as Old
import run_tmnt_baseline_1212 as Open

B,H=Old.B,C.H
PIN='427dfcdf63b4e4da6d8594a2a2882c3d00fe6c5a67e965777564e095ccad8723'
CURRENT='07a763da6d487780ecdfbe081d57ec534e84dde1c3a547a7d2c0f9c0818b065b'
OUT=C.ROOT/'build/ryu-current-native-1212/receipt.json'
NAMES=('RYU HAYABUSA','THOMAS')
CONTROLS=('OCTOPUS','PIT','BASS','DARKWING DUCK','LEONARDO','KIRBY','FF FIGHTER','MINI MARIO')


def observer():
    with patch.object(Old,'C',C):text=ORIGINAL_OBSERVER()
    text=Old.once(text,'~=0xf6','~=0xf9')
    text=Old.once(text,'rb(0xa000,54)','rb(0xa000,53)')
    return text


def replay(obs):
    calls=obs['ry']['calls'];assert calls and not obs['ry'].get('pending')
    _,raw,_=Old.D.source();p=C.program()['ry'];memory=None
    starts=[];writes=inputs=0
    for index,q in enumerate(calls):
        # JInitTrack commits the new owner after its first Init returns.
        expected_owner=255 if index==0 else 0xf9
        assert(q['owner'],q['family'])==(expected_owner,10),(index,q['kind'],q['owner'],q['family'],q['regs'])
        if index==0:assert q['kind']=='init'
        a,x,y,ps=q['regs'];assert(x,y)==(0,0)
        init=q['kind']=='init'
        if init:memory=Old.InputMemory(raw,0);starts.append(a)
        else:assert memory and q['kind']=='play'
        memory.inputs=list(q['inputs']);inputs+=len(memory.inputs)
        ref,_,_,_=Old.D.invoke(memory,p,0xbfe0 if init else 0x8000,a,ps)
        assert not memory.inputs and memory.events==list(map(tuple,q['events']))
        assert Old.D.projection(memory)==bytes(q['state'])
        a,x,y,ps=q['final'];assert(a,x,y,ps&0xcf)==(ref.a,ref.x,ref.y,ref.p&0xcf)
        writes+=len(memory.events)
    assert set(starts)=={14}and obs['measured_Main']==64 and obs['script_RAM_writes']==0
    assert obs['ry']['irqs']>0
    return dict(source_calls=len(calls),starts=starts,ordered_APU_intents=writes,status_inputs=inputs,
        source270_AXYP_exact=True,lag=obs['native_lag_NMI'],split_IRQs=obs['ry']['irqs'],
        sample_bytes=obs['ry']['fetches'],peak_API_cycles=max(q['cycles']for q in calls))


def run(image,installed=False):
    assert H(image)==PIN
    raw=B.ROM.read_bytes();assert H(raw)==(PIN if installed else CURRENT)
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua'
    idle=script.read_bytes();guard=B.check(B.ROM)
    assert set(B.SHARED.iterdir())=={target,script}and target.read_bytes()==raw
    assert idle.startswith(b'-- Shared Mesen queue idle.')and not guard['matching_patch_files']
    roster=B.O.G.Current.Cadence.Previous.roster(image)
    q=dict(passed=False,candidate_SHA256=PIN,parent_SHA256=H(raw),cases=[],captures=0,
        scope='Two controller-only cold 1-1 openings with original NG replay and eight shared-music controls; no full traversal claim.')
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        target.write_bytes(image)
        with patch.object(Old,'C',C),patch.object(Old,'observer',observer):
            # Keep a reference to the original observer outside this patch.
            for name in NAMES:
                text=Old.controller(image,roster[name]);script.write_bytes(text.encode())
                result=B.Native.run(script,B.ROM if installed else target,B.SHARED/'capture',PIN,120,long_no_capture=True)
                obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],obs.get('reason')
                row=dict(name=name,original=replay(obs),result=result);q['cases'].append(row);save()
                print('NG native',name,row['original'],flush=True)
        q['passed']=True
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert target.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
        save()
    with patch.object(Open,'PARENT',H(raw)):
        q['controls']=Open.run(image,'downloads'if installed else'candidate',OUT,CONTROLS)
    q['bindings']={Path(x).relative_to(C.ROOT).as_posix():H(Path(x).read_bytes())for x in(__file__,C.__file__,C.Host.__file__)}
    save();return q


ORIGINAL_OBSERVER=Old.observer


if __name__=='__main__':
    image=C.compose(C.parent());assert C.inverse(image)==C.parent();run(image)
