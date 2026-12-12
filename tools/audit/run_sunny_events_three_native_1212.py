"""Final three-score Sunny controller/menu and all-roster WRAM census."""
from pathlib import Path
import json
from unittest.mock import patch
import compose_sunny_events_three_1212 as C
import run_sunny_music_menu_1212 as Menu
import run_sunny_all_menu_1212 as All
import run_sunny_music_native_1212 as Opening
import sunny_events_observer_1212 as Observe

B,H=Menu.B,C.H
OUT=C.ROOT/'build/sunny-events-three-native-1212/receipt.json'
BASE_PARENT=None

def replace_observer(text,p):
    old=Menu.Observe.observer();assert text.count(old)==1
    h=p['host'];return text.replace(old,Observe.observer(h['tempo_entry'],h['tempo_done']),1)

def controller(image,p,all_rows=False):
    parent=BASE_PARENT if BASE_PARENT is not None else C.R.parent()
    with C.R.source_parent(parent):text=(All if all_rows else Menu).controller(image)
    return replace_observer(text,p)

def opening(image,row,p,source=True):
    parent=BASE_PARENT if BASE_PARENT is not None else C.R.parent()
    with C.R.source_parent(parent):text=Opening.controller(image,row)if source else Opening.CacheOpen.controller(image,row)
    old='row.cookie[3]==6 and row.cookie[4]==1';assert text.count(old)==1
    text=text.replace(old,'row.cookie[3]==10 and row.cookie[4]==2',1)
    text=text.replace('7*8192-1','8*8192-1',1)
    return replace_observer(text,p)if source else text

def run(image,target,p,full_roster=True):
    script=B.SHARED/'controller.lua';idle=script.read_bytes();q={}
    try:
        for all_rows in(False,True):
            script.write_text(controller(image,p,all_rows),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),360,long_no_capture=True)
            obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],obs.get('reason')
            assert len(obs['results'])==(43 if all_rows else 14)
            replay=Observe.compare(obs)
            if not all_rows:assert replay['counts'].get('TempoAdd',0)>=1,'Actual hurry selection must accelerate'
            q['all43'if all_rows else'Sunny14']=dict(rows=obs['results'],replay=replay,result=result)
            print('Sunny three-bank menu',len(obs['results']),replay['counts'],flush=True)
        roster=B.O.G.Current.Cadence.Previous.roster(image);cases={}
        for name,row in roster.items():
            if not full_roster and name!='SUNNY':continue
            sunny=name=='SUNNY'
            script.write_text(opening(image,row,p,sunny),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),120,long_no_capture=True)
            obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],(name,obs.get('reason'))
            cache=obs['cache'];assert obs['script_RAM_writes']==0 and cache['foreign_tail_reads']==cache['foreign_private_writes']==0,(name,cache)
            assert len(cache['calls'])>=2 and cache['calls'][0]['PPUDATA_reads']>1024 and all(c['PPUDATA_reads']==0 for c in cache['calls'][1:])
            assert all(c['input']==c['output']for c in cache['calls'])
            cases[name]=dict(Main=obs['measured_Main'],lag=obs['native_lag_NMI'],cache=cache,result=result)
            if sunny:
                cases[name]['replay']=Observe.compare(obs)
                assert obs['native_lag_NMI']==0
            if len(cases)%10==0 or sunny:print('Three-bank WRAM census',len(cases),name,flush=True)
        q['openings']=cases;q['all101_cache_checked']=len(cases)==101
    finally:script.write_bytes(idle)
    return q

def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    p=C.program();image=C.apply(raw,p['records']);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua';idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),captures=0,
        scope='Three-bank Sunny14 choices incl source tempo API,43default rows,101cold/warm controller openings. Full original source replay on Sunny; expanded WRAM4..7/CHR743..755 census. No full traversal or new actor-SFX claim.')
    try:
        target.write_bytes(image);q.update(run(image,target,p));q['passed']=True
        q['source_SHA256']=H(Path(__file__).read_bytes());q['observer_SHA256']=H(Path(Observe.__file__).read_bytes())
    except BaseException as e:q['failure']=repr(e)[:1500];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')

if __name__=='__main__':main()
