"""Compare actual card duration as well as polling across all three lives."""
from pathlib import Path
import json
import compose_gimmick_refill_only_1215 as trial
import study_gimmick_clear_1215 as clear

def check_timer(m):
    # IntervalTimerControl counts down to underflow before ScreenTimer
    # decrements. Task 8 resets the screen timer on the seventh tick.
    timer=m['timer']
    start,screen,interval,task,mode=timer[1]
    assert (start,screen,task,mode)==(2,7,7,1)
    first=start+interval+1
    for i in range(7):
        assert timer[i+2]==[first+21*i,6-i if i<6 else 7,20,7 if i<6 else 8,1]
    assert m['entry']-m['card']==first+126+17
    return interval

def check():
    p=trial.refill.P
    raw=p.Binding.ROM.read_bytes()
    data=json.loads(Path('build/global-lag-1214/dispatch.json').read_bytes())
    name='MR GIMMICK'
    pictures=None
    for label,module in [('installed',None),('cache',trial),
                         ('schedule',trial.refill.mirror.parent),('both',trial.Scheduled),('clear',clear)]:
        image=module.compose(raw) if module else raw
        if module:
            assert module.inverse(image)==raw
        key=p.H(image)
        maps=data['lives_init_repeat'][key][name]['maps']
        assert [m['lives'] for m in maps]==[2,1,0] and maps[-1]['play']==120
        assert all(m['dead']>0 for m in maps[:2])
        results=[]
        for m in maps:
            assert not m['early'] and m['written']==[416]*5
            assert m['boundary']['frames']==1 and m['stageWindow']['frames']==8
            elapsed=m['entry']-m['card']
            assert elapsed==m['cardWindow']['frames']+2
            results.append([elapsed]+[m[k]['misses'] for k in ('cardWindow','boundary','stageWindow')])
            if label in ('both','clear'):
                assert m['missing']==[[i+1,page] for i,page in enumerate(p.PAGES)]
                assert results[-1][1:3]==[0,0]
        print(label,key,results)
        if label in ('installed','both','clear'):
            print('intervals',list(map(check_timer,maps)))
        if label in ('schedule','both'):
            item=data['lives_native_foot'][key][name]
            r=item['receipt']
            assert r['passed'] and r['native_execution']['ROM_SHA256']==key
            assert r['qm']['name_matches_canonical_menu'] and r['qm']['stage_display_contract']['passed']
            shots=[i['SHA256'] for i in item['images']]
            assert len(shots)==2 and (pictures is None or pictures==shots)
            pictures=shots
            print(label,'pre-card misses',r['qm']['controller_frame_phases']['before_lives']['input_free_frames'])

if __name__=='__main__':
    check()
