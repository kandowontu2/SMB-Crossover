"""Real public browser input/play/stop after actual imported cold entry."""
from pathlib import Path
from unittest.mock import patch
import argparse,inspect,json
import component_bgm_pictures_1214 as UI

T,N=UI.Names.Fixture.T,UI.Names.Fixture.N


def run(raw,image,before_stop=None):
    invoked=inspect.getsource(N.invoke);assert invoked.count('range(500000)')==1
    space=dict(vars(N));exec(compile(invoked.replace('range(500000)','range(5000000)'),__file__+'::bounded-real-cold-entry','exec'),space)
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',UI.Names.Fixture.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi),patch.object(N,'invoke',space['invoke']):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image),0)
        N.invoke(m,'SoundTestEnter');N.invoke(m,'SoundTestBuildPage')
        N.put(m,CrossoverMenuState=8,DisableScreenFlag=0,Mirror_PPUMASK=30,NmiDisable=255,FamilyMainCommit=1)
        N.invoke(m,'SoundTestQueue');UI.Names.Fixture.P.normal_nmi(m)
        def key(value):
            N.put(m,NmiDisable=255,FamilyMainCommit=1)
            result=T.Q.P.O.UI.key(m,value)
            return result
        path=[]
        for _ in range(128):
            if N.get(m,'SoundTestHero')==41:break
            key(4);UI.Names.Fixture.P.normal_nmi(m);path.append(N.get(m,'SoundTestHero'))
        else:raise AssertionError(('Actual publicDown cannot reachGBPit',path))
        key(128);E_after_play=m.rawtags[3]
        assert N.get(m,'SoundTestPlaying')==1
        for _ in range(30):UI.Names.Fixture.P.normal_nmi(m)
        active_result=before_stop(m)if before_stop is not None else None
        key(16);E_after_stop=m.rawtags[3]
        assert N.get(m,'SoundTestPlaying')==0
        UI.Names.Fixture.P.normal_nmi(m)
        after=[]
        for _ in range(128):
            if N.get(m,'SoundTestHero')==42:break
            key(4);UI.Names.Fixture.P.normal_nmi(m);after.append(N.get(m,'SoundTestHero'))
        else:raise AssertionError(('Actual publicDown stuck afterrealGBPitPlayStop',after))
        assert N.get(m,'SoundTestHero')==42 and m.rawtags[3]==255
        return dict(passed=True,first_path=path,after_play_stop_path=after,E_after_play=E_after_play,E_after_stop=E_after_stop,E_after_changed_hero=m.rawtags[3],
            real_GameAudioBegin_and_30_music_NMIs=True,actual_CrossoverMenuInput=True,final_Sunny_ID=42,active_probe=active_result)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();built=UI.build(UI.Shared.compose(UI.Names.compose(raw)));image=built['image'];result=run(raw,image)
    q=dict(result,parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(UI.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_real_play_1214']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('BGM_REAL_PLAY '+json.dumps(q,separators=(',',':')),flush=True)


if __name__=='__main__':main()
