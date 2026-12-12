"""Verify specialized reader code and re-run real typed host checks."""
import json
import traceback
from pathlib import Path
from unittest.mock import patch
import compose_ryu_class_fast_1211 as Fast
import check_ryu_actual_component_1211 as Unit
import check_ryu_joint_host_1211 as Host

T,CPU=Host.T,Host.CPU
OUT=Fast.ROOT/'build/ryu-class-fast-source-1211/receipt.json'


class Memory(Unit.Memory):
    def __getitem__(self,at):
        if isinstance(at,int) and 0xcc13<=at<0xcee2:
            return list.__getitem__(self,at)
        return super().__getitem__(at)


def main():
    files=(__file__,Fast.__file__,Fast.V1.__file__,Fast.Ry.__file__,Host.__file__,Unit.__file__,
           Fast.Classes.__file__,Fast.CPU,Fast.DMC,Fast.CHECK)
    q=dict(passed=False,source_only=True,stages={},parent_SHA256=Fast.PARENT,
           bindings={str(Path(f).resolve()):Fast.H(Path(f).read_bytes()) for f in files})
    def save():
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    def stage(name,result):
        q['stages'][name]=result
        save()
        print(name,flush=True)
    try:
        p=Fast.fast()
        print(len(p['typed_sites']),{k:len(v) for k,v in p['images'].items()},flush=True)
        raw=Fast.parent()
        image=Fast.compose(raw)
        assert Fast.inverse(image)==raw
        q.update(candidate_SHA256=Fast.H(image),typed_sites=p['typed_sites'],APIs=p['APIs'])
        print(q['candidate_SHA256'],flush=True)
        with patch.object(Host,'C',Fast),T.context(),patch.object(T.N,'NesMPU',CPU),\
             patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            opening,m=Host.opening(image)
            stage('opening',opening)
            stage('lifecycle',Host.lifecycle(m))
            stage('menu',Host.menu(image))
        _,nsf,_=Unit.B.source()
        with patch.object(Unit,'Memory',Memory):
            stage('bridge',Unit.loans(nsf,p))
        stage('pairs',Unit.R.pairs(nsf,p,256))
        assert all(Fast.H(Path(f).read_bytes())==h for f,h in q['bindings'].items())
        q['passed']=True
    except BaseException:
        q['error']=traceback.format_exc()
        raise
    finally:
        CPU.recorder=None
        save()


if __name__=='__main__':
    main()
