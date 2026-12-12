"""Mounted Sunny event/area and Chip/Dale varied-playlist source replay."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_music_playlist_followup_1212 as C
import run_sunny_events_three_native_1212 as Three
import run_sunny_rooms_1212 as Rooms
import run_chip_music_native_1211 as ChipNative

B,H=Three.B,C.H
OUT=C.ROOT/'build/music-playlist-followup-native-1212/receipt.json'
OLD_OPEN=Three.opening
BASE_PARENT=None

def opening(image,row,p,source=True):
    with patch.multiple(Three,C=C,BASE_PARENT=BASE_PARENT):text=OLD_OPEN(image,row,p,source)
    assert text.count('row.cookie[3]==10 and row.cookie[4]==2')==1
    return text.replace('row.cookie[3]==10 and row.cookie[4]==2','row.cookie[3]==10 and row.cookie[4]==3',1)

def chip_observer(text,p,menu=False):
    cp=p['chip'];fields={name:cp['host']['symbols'][symbol]for name,symbol in(
        ('ACQUIRE','Ch24Acquire'),('RELEASE','Ch24Release'),('STATUS','Ch24Status'),
        ('STORE00Y','Ch24Store00Y'),('STORE01','Ch24Store01'),('STORE05','Ch24Store05'))}
    fields.update(INIT=cp['core']['symbols']['Ch23PAF99'],PLAY=cp['core']['symbols']['Ch23P8000'])
    extra=ChipNative.EXTRA
    for name,value in fields.items():extra=extra.replace('@@'+name+'@@',hex(value))
    assert '@@'not in extra
    extra=extra.replace('#chip.calls<=256','#chip.calls<=6000')
    for at in('0x7400','0x7480'):extra=extra.replace('r('+at+'+i)','emu.read('+at+'+i,emu.memType.nesDebug)')
    assert text.count('local function finish(ok,why)')==1
    text=text.replace('local function finish(ok,why)','local chip={calls={},pending=nil,resets=0}\nlocal function finish(ok,why)',1)
    if menu:
        text=text.replace('sunny=sunny,characters=','chip=chip,sunny=sunny,characters=',1)
        marker='local function wait(n)'
    else:
        text=text.replace('audio=audio,phases=phases,','chip=chip,audio=audio,phases=phases,',1)
        marker='local function frames(n)'
    assert text.count(marker)==1;text=text.replace(marker,extra+'\n'+marker,1)
    return text

def chip_menu(image,p,index):
    with patch.multiple(Three,C=C,BASE_PARENT=BASE_PARENT):text=Three.controller(image,p)
    text=chip_observer(text,p,True)
    before="for i=1,42 do press('down')end";assert text.count(before)==1
    text=text.replace(before,"for i=1,%d do press('down')end"%index,1).replace('local i=43','local i=%d'%(index+1),1)
    before='local first=#sunny.calls+1';assert text.count(before)==1
    text=text.replace(before,before+'\n  local chipFirst=#chip.calls+1',1)
    before='results[#results].last=#sunny.calls';assert text.count(before)==1
    text=text.replace(before,before+'\n  results[#results].chip_first=chipFirst\n  results[#results].chip_last=#chip.calls',1)
    B.O.G.Current.Cadence.Previous.LuaRuntime().compile(text)
    return text

def run(image,target,p,rooms=True):
    script=B.SHARED/'controller.lua';idle=script.read_bytes();q={}
    try:
        with patch.multiple(Three,C=C,BASE_PARENT=BASE_PARENT,opening=opening):q['Sunny']=Three.run(image,target,p,False)
        roster=B.O.G.Current.Cadence.Previous.roster(image)
        q['Chip_Dale']={}
        for name,index in(('CHIP',23),('DALE',24)):
            script.write_text(chip_menu(image,p,index),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),360,long_no_capture=True)
            obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],(name,obs.get('reason'))
            assert len(obs['results'])==14
            proof=ChipNative.original(obs['chip']['calls'])
            starts=[r['regs'][0]+1 for r in obs['chip']['calls']if r['kind']=='init']
            assert starts[0]==(3 if name=='CHIP'else 2),(name,starts[:8])
            q['Chip_Dale'][name]=dict(rows=obs['results'],source=proof,starts=starts,result=result)
            script.write_text(chip_observer(opening(image,roster[name],p,False),p),encoding='utf8')
            result=B.Native.run(script,target,B.SHARED/'capture',H(image),120,long_no_capture=True)
            obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],(name,obs.get('reason'))
            q['Chip_Dale'][name]['opening']=dict(lag=obs['native_lag_NMI'],Main=obs['measured_Main'],source=ChipNative.original(obs['chip']['calls']),result=result)
            print('Final playlist native',name,proof,flush=True)
        if rooms:
            q['rooms']=[]
            for role in range(1,5):
                candidate,room=Rooms.Rooms.scene(image,role);(B.SHARED/'candidate.nes').write_bytes(candidate)
                parent=BASE_PARENT if BASE_PARENT is not None else C.R.parent()
                with C.R.source_parent(parent):text=Rooms.controller(candidate,roster['SUNNY'],room)
                text=text.replace('row.cookie[3]==6 and row.cookie[4]==1','row.cookie[3]==10 and row.cookie[4]==3',1)
                text=Three.replace_observer(text,p)
                script.write_text(text,encoding='utf8')
                result=B.Native.run(script,B.SHARED/'candidate.nes',B.SHARED/'capture',H(candidate),120,long_no_capture=True)
                obs=result.pop('receipt');assert result['passed']and not result['images']and not result['outputs_written'],obs.get('reason')
                q['rooms'].append(dict(role=role,room=room,lag=obs['native_lag_NMI'],Main=obs['measured_Main'],source=Three.Observe.compare(obs),result=result))
            (B.SHARED/'candidate.nes').write_bytes(image)
    finally:script.write_bytes(idle)
    return q

def main():
    raw=B.ROM.read_bytes();assert H(raw)==C.PARENT
    p=C.program();image=C.compose(raw);assert C.inverse(image)==raw
    target,script=B.SHARED/'candidate.nes',B.SHARED/'controller.lua';idle=script.read_bytes();guard=B.check(B.ROM)
    assert target.read_bytes()==raw and not guard['matching_patch_files']
    q=dict(passed=False,installed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),captures=0,
        scope='Final compositeSunny14 and43defaultMusicTest rows,28Chip/Dalechoices withoriginalNSFreplay,3cold64Main openings,4privateSunnyroomstarts. Prior101cachecensus separatelybound; no full traversal/actorSFX claim.')
    try:
        target.write_bytes(image);q.update(run(image,target,p));q['passed']=True
        q['bindings']={Path(f).relative_to(C.ROOT).as_posix():H(Path(f).read_bytes())for f in(__file__,C.__file__,Three.__file__,Three.Observe.__file__,ChipNative.__file__)}
        prior=(C.ROOT/'docs/qa/sunny-events-three-native-1212.json').read_bytes();a=json.loads(prior)
        assert a['passed']and a['all101_cache_checked'];q['prior101_census_SHA256']=H(prior)
    except BaseException as e:q['failure']=repr(e)[:1500];raise
    finally:
        target.write_bytes(raw);script.write_bytes(idle)
        assert B.ROM.read_bytes()==target.read_bytes()==raw and B.check(B.ROM)==guard
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')

if __name__=='__main__':main()
