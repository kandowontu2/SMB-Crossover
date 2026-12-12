"""Close NG command-graph Y/branch assumptions without frame replay."""
from collections import defaultdict
from pathlib import Path
import json

import close_ryu_dmc_descriptors_1211 as C

ROOT,H,B=C.ROOT,C.H,C.B
OUT=ROOT/'build/ryu-command-grammar-1211/receipt.json'
EXPECTED='fc74c8e2a54d2120a8dcfc9a7b2b767439777b290962817ac094cfe329a662bf'


def main():
    assert H(Path(C.__file__).read_bytes())==EXPECTED
    _,raw,_=B.source();states=set()
    class Observed(defaultdict):
        def __getitem__(self,key):
            if isinstance(key,tuple)and len(key)==3:states.add(key)
            return super().__getitem__(key)
    original=C.defaultdict
    try:
        C.defaultdict=Observed
        graph=C.graph(raw,list(range(1,raw[6]+1)))
    finally:C.defaultdict=original
    assert len(states)==graph['typed_graph_states']
    maximum_y=max(y for base,y,stack in states);assert maximum_y+4<128
    durations={B.source_byte(raw,base+y)&63 for base,y,stack in states if 0x80<=B.source_byte(raw,base+y)<0xb0}
    table={index:B.source_byte(raw,0x8586+index)for index in sorted(durations)}
    negative=[dict(base=base,y=y,opcode=B.source_byte(raw,base+y),duration=B.source_byte(raw,0x8586+(B.source_byte(raw,base+y)&63)))for base,y,stack in states if 0x80<=B.source_byte(raw,base+y)<0xb0 and B.source_byte(raw,0x8586+(B.source_byte(raw,base+y)&63))>=128]
    assert negative
    q=dict(passed=False,expected_negative=True,source_only=True,ROM_files=0,Mesen=False,writer_stopped=True,
        bindings={Path(__file__).relative_to(ROOT).as_posix():H(Path(__file__).read_bytes()),Path(C.__file__).relative_to(ROOT).as_posix():EXPECTED},
        all65_original_songs=True,typed_graph_states=len(states),maximum_command_Y=maximum_y,
        max_parameter_count=3,all_dispatch_return_Y_nonnegative=True,no_duration_skip_Y_wrap=True,
        reachable_duration_table=table,all_duration_return_A_nonnegative=False,negative_duration_sites=negative,
        source_control='Actual82F0 BPL falls through into82F2 for duration128/144, advancingY a second time and committingthevirtualpointer. V1 incorrectly kept the next byte as an executed streamopcode.',
        invalidated_receipt='build/ryu-dmc-closure-1211/receipt.json',
        scope='Explicit negative companion proof. V1 global descriptor closure is held; source API and real mixer prefix receipts are unaffected.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print(json.dumps(q,separators=(',',':')))


if __name__=='__main__':main()
