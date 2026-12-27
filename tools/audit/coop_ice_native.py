"""Controller-two Popo/Nana opening and stage receipt checks."""
from coop_ice import ICE,IDS


def route(text,row,mode):
    from coop_turtles import route as base
    return (base(text,row,'leo').replace('{4,4,1}','{4,4,1,1}')
            .replace('==18 and r(0x6002)==19','==19 and r(0x6002)==20')
            .replace('r(0x5fe6)==0',f'r(0x5fec)=={ICE.index(mode)}')
            .replace('FF slot','Ice slot').replace('FF class','Ice variant')
            .replace('Unexpected turtle projectile','Unexpected Ice projectile'))


def check_opening(result,mode,receipt):
    i=ICE.index(mode)
    assert result['passed'] and set(result['rows'])=={'MARIO','LUIGI'}
    for name,v in result['rows'].items():
        q=v['receipt']['qm']
        poses=q['poses']
        assert len(poses)==121
        assert all(p[8:]==[0 if name=='MARIO' else 8,IDS[i]] for p in poses.values())
        assert poses['30'][2]==4 and poses['90'][2]==5
        assert poses['90'][7]<poses['30'][7]
        assert any(p[3] and p[2]>=4 for p in poses.values())
        assert q['classPages'] and all(712<=int(p)<=715 and owner==255 for p,owner in q['classPages'].items())


def check_stage(q,mode,lead):
    second=IDS[ICE.index(mode)]
    assert q['pole']<q['arrived']<=q['finished']-32
    assert q['reentry']==[lead,second,lead//8]
    assert q['route'][-1][5:10]==[8,1,194,second,194]
    assert q['reentryWrites']>5 and q['classReturn']
    assert all(712<=int(p)<=715 and owner==255 for p,owner in q['classReturn'].items())
