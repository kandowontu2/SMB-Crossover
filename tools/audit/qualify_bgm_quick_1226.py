"""Bounded checks for the second visible-loader revision."""
from pathlib import Path
from unittest.mock import patch
import json,sys
import study_bgm_quick_1226 as quick
import qualify_bgm_visible_1226 as Q
import probe_bgm_lives_1226 as lives
import check_bgm_layout_cpu_1226 as cpu

PIN=Q.SHA
SHA='380abe942c24c32efe55ebb150eb86d6f719fc08856921c766a04216636cd2d1'
QA=Q.QA
def check(path,image,z):
    with patch.object(Q,'SHA',SHA):
        return Q.verify(path,image,z)


def run(which):
    raw=Q.ROM.read_bytes()
    assert Q.H(raw)==PIN
    image,z=quick.candidate(raw)
    assert Q.H(image)==SHA
    if which=='cpu':
        cpu.test(quick.plan,'bgm-quick-cpu-1226.json',quick.installed.inverse(raw))
        ref=json.loads((QA/'bgm-layout-cpu-1226.json').read_bytes())['rows']
        now=json.loads((QA/'bgm-quick-cpu-1226.json').read_bytes())['rows']
        assert len(now)==len(ref)==16
        for a,b in zip(ref,now):
            assert a['bursts']==b['bursts'] and b['cycles_excluding_wait']<a['cycles_excluding_wait']
    elif which=='lives':
        names=list(json.loads((QA/'bgm-private-lives-1226.json').read_bytes())['rows'])
        lives.run(names,quick.candidate,'bgm-quick-lives-1226.json')
    elif which=='menu':
        assert Q.TARGET.read_bytes()==raw
        try:
            Q.TARGET.write_bytes(image)
            result=check(Q.TARGET,image,z)
        finally:
            Q.TARGET.write_bytes(raw)
        (QA/'bgm-quick-menu-1226.json').write_text(json.dumps(dict(parent=PIN,candidate=SHA,runs=result),indent=2)+'\n')
    else:
        raise ValueError(which)

if __name__=='__main__':
    run(sys.argv[1])
