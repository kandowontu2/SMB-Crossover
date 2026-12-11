"""Root-only native SMB music route checks on the delivered Chip lineage."""
import argparse
import json
from pathlib import Path

import compose_mario_music_current_1211 as C
import prepare_mario_native_music_native_1211 as Q

ROOT=C.ROOT
OUT=ROOT/'build/mario-music-native-1211/receipt.json'
NAMES=Q.NAMES


def run(mode,names,shooting=False):
    installed=Q.Mini.ROM.read_bytes()
    if mode=='candidate':
        assert C.H(installed)==C.PARENT
        raw=installed;image=C.compose(raw)
    else:
        image=installed;raw=C.inverse(image)
    assert C.H(image)==C.CANDIDATE and C.compose(raw)==image
    target,script=Q.Base.SHARED/'candidate.nes',Q.Base.SHARED/'controller.lua'
    assert set(Q.Base.SHARED.iterdir())=={target,script} and target.read_bytes()==installed
    previous=script.read_bytes();guard=Q.Base.check(Q.Mini.ROM)
    assert not guard['matching_patch_files']
    roster=Q.Base.O.G.Current.Cadence.Previous.roster(raw)
    data=dict(passed=False,mode=mode,parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,
        cases=[],captures=0,no_releases=True,source_SHA256=C.H(Path(__file__).read_bytes()),
        controller_adapter_SHA256=C.H(Path(Q.__file__).read_bytes()),
        component_source_SHA256=C.H(Path(Q.Mini.__file__).read_bytes()),
        bridge_source_SHA256=C.H(Path(C.__file__).read_bytes()))
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(data,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(image)
        for name in names:
            text=Q.controller(image,roster[name],C.CANDIDATE,shooting=shooting)
            script.write_bytes(text.encode())
            observed=Q.Base.Native.run(script,Q.Mini.ROM if mode=='downloads'else target,
                Q.Base.SHARED/'capture',C.CANDIDATE,120,long_no_capture=True)
            data['cases'].append(dict(name=name,result=observed));save()
            assert observed['passed'] and not observed['images'] and not observed['outputs_written']
            validation=Q.validate(observed['receipt'],name)
            data['cases'][-1]['validation']=validation;save()
            print('MARIO_MUSIC_NATIVE '+json.dumps(dict(mode=mode,**validation),separators=(',',':')),flush=True)
        data['passed']=True
    except BaseException as error:
        data['failure']=repr(error)
        raise
    finally:
        script.write_bytes(previous);target.write_bytes(installed);save()
        assert Q.Mini.ROM.read_bytes()==target.read_bytes()==installed
        assert Q.Base.check(Q.Mini.ROM)==guard and set(Q.Base.SHARED.iterdir())=={target,script}
        print('MARIO_MUSIC_NATIVE_RECEIPT '+C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=('candidate','downloads'),default='candidate')
    ap.add_argument('--names',nargs='+',choices=NAMES,default=list(NAMES));ap.add_argument('--shooting',action='store_true')
    args=ap.parse_args();run(args.mode,args.names,args.shooting)
