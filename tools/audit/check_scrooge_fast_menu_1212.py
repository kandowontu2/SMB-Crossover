"""Repeat audio lifecycle checks with six borrowed bytes and three direct writes."""
from pathlib import Path
from unittest.mock import patch
import json
import compose_scrooge_fast_1212 as C
import check_scrooge_menu_1212 as Menu

H=C.H
OUT=C.ROOT/'build/scrooge-fast-menu-1212/receipt.json'
ORIGINAL=Menu.CoreCheck.normalized


def normalized(m):
    state=bytearray(ORIGINAL(m))
    state[0xe0:0xe2],state[0xe4:0xe6]=state[0xe4:0xe6],state[0xe0:0xe2]
    return bytes(state)


class Recorder(Menu.Recorder):
    def __init__(self):
        super().__init__()
        self.points={v['PC']:v['register']for v in C.program()['sc']['observer_points']}
    def watch(self,c):
        if self.pending and c.pc in self.points and Menu.T.point(c)[0]==0xb1:
            self.pending['actual'].append((self.points[c.pc],c.a))
        super().watch(c)


def main():
    with patch.multiple(Menu,C=C,OUT=OUT,Recorder=Recorder),patch.object(Menu.CoreCheck,'normalized',normalized):
        Menu.main()
    q=json.loads(OUT.read_bytes())
    original=json.loads((C.ROOT/'docs/qa/scrooge-menu-1212.json').read_bytes())
    assert q['passed']and original['passed']and q['parent_SHA256']==original['parent_SHA256']==C.PARENT
    assert q['stages']['AudioTest']['source']==original['stages']['AudioTest']['source']
    q.update(public_API_source_matches_first_trial=True,borrowed=[0xdc,0xe2])
    for p in (__file__,C.Loan.__file__,C.Writer.__file__):
        q['bindings'][Path(p).relative_to(C.ROOT).as_posix()]=H(Path(p).read_bytes())
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
