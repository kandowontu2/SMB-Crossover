"""Serial outline/full-power histories using frozen AEC2 producer observer."""
from pathlib import Path
import argparse,inspect
import qualify_music_c108_producer_histories_1225 as B

BASE='8a7ae49ece334d633923bf17e587a5fcb4ddac3e424552e327aada7601ffddee'
KEY='Music_C108_actual_option_histories_1225'


def options(m,history,main,press):
    N=B.N
    def settle(state):
        for _ in range(128):
            if N.get(m,'CrossoverMenuState')==state and N.get(m,'DisableScreenFlag')==0:return
            main(m,0)
        raise AssertionError(('Actual options route unavailable',history,state,N.get(m,'CrossoverMenuState')))
    press(m,4);press(m,16);settle(4)
    assert N.get(m,'CrossoverOptionsFocus')==0
    if history in('outlines_flip','outlines_plus_power'):
        before=N.get(m,'PlayerOutlinesOff');press(m,128)
        assert N.get(m,'PlayerOutlinesOff')==before^1
    if history in('power_toggle','outlines_plus_power'):
        press(m,4);press(m,4);press(m,128);settle(6)
        assert N.get(m,'CrossoverOptionsFocus')==0
        for _ in range(5):press(m,4)
        before=N.get(m,'CheatInvincible');press(m,128)
        assert N.get(m,'CheatInvincible')==before^16
        press(m,64);settle(4)


def run(output):
    assert B.H(Path(B.__file__).read_bytes())==BASE
    scope=dict(vars(B));scope.update(__file__=__file__,KEY=KEY,options=options)
    source=inspect.getsource(B.run)
    changes=[("histories=['SMB2 MARIO','PENTAROU','ROGUE DAWN']if stage=='gameplay'else['KAMIKAZE MARIO','CELESTE MARIO','SONIC','SUPER SONIC']",
        "histories=['outlines_flip','power_toggle','outlines_plus_power']"),
        ('press(m,64);A.title_ready(m);A.open_select(m);A.navigate(m,history,roster,raw)',
         'press(m,64);A.title_ready(m);options(m,history,main,press)'),
        ("history_kind='Genuine serial prioralternate/menuBack/title'","history_kind='Genuine serial outline/full-power options, thenBack/title/select'")]
    for old,new in changes:
        assert source.count(old)==1,old;source=source.replace(old,new)
    exec(compile(source,__file__+'::frozen-producer-option-adapter','exec'),scope)
    scope['run'](output,'options')
    assert B.H(Path(B.__file__).read_bytes())==BASE


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
