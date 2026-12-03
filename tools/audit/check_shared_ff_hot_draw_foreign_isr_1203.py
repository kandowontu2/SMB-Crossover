"""Literal-I/O foreign frontend interrupt supplement to frozen FF core.

No foreign target changes. This reuses the exact changed-prefix capture,
publication-phase correspondence and full continuations, replacing only the
selected22 three-map oracle by a stricter zero-removal comparison.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os

import check_shared_ff_hot_draw_isr_1203 as Core

C,T,F=Core.C,Core.T,Core.F
H=lambda q:sha256(q).hexdigest()
SOURCE=Path(__file__).read_bytes()
CORE_SHA='fec6de8db3dcd596450229a43972fa95c8885ea7705d88d1b458bcdc8a92893e'


def compare(pair,saved,intervals,label):
    a,z=(c.memory for c in pair)
    assert list.__getitem__(a,0x6002)==list.__getitem__(z,0x6002)!=22
    assert a.rawtags[1]==z.rawtags[1]==saved
    assert a.joint_io_writes[slice(*intervals[0])]==z.joint_io_writes[slice(*intervals[1])]
    T.equal(a,z,label,[T.regs(c)for c in pair])
    cells={i for i in range(0x17b,0x200)if list.__getitem__(a,i)!=list.__getitem__(z,i)}
    assert all(i<=0x100+pair[0].sp for i in cells)
    return cells,set()


def qualify(raw,name,limit=None):
    assert H(Path(Core.__file__).read_bytes())==CORE_SHA
    with patch.object(Core,'compare_callback',compare):result=Core.qualify(raw,name,limit)
    result.update(foreign_selected22_shortcut_not_entered=True,
        changed_IO_only_exact3_completed_foreground_maps=False,
        every_ordered_foreground_and_ISR_hardware_transaction_literal=True,
        scope='Genuine reached foreign HotDraw frontend under actual busy Main. Target and all ordered I/O remain literal; only redundant Y stack save is removed. Same source-publication-phase matching and strict callback/current/nextMain as frozen core. Pending common-SFC cuts are separate.',
        source_SHA256={**result['source_SHA256'],str(Path(__file__).resolve()):H(SOURCE)},
        reused_core_SHA256=CORE_SHA)
    return result


def flush(name,result,before):
    assert Path(__file__).read_bytes()==SOURCE and all(H(Path(p).read_bytes())==h for p,h in before.items())
    data=json.loads(F.OUTPUT.read_text());assert data['candidate_SHA256']==C.CANDIDATE
    assert name not in data['stages']
    data['stages'][name]=dict(result=result,executed_checker_SHA256=H(SOURCE),executed_checker_source=SOURCE.decode(),
        bindings=before,pre_post_python_dependencies_verified=True)
    with F.OUTPUT.open('w',encoding='utf-8',newline='\n')as stream:
        json.dump(data,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('FF_HOT_FOREIGN_ISR_STAGE '+json.dumps(dict(stage=name,SHA256=H(F.OUTPUT.read_bytes()),pairs=result['pairs'])),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--names',nargs='+',required=True)
    parser.add_argument('--limit',type=int);parser.add_argument('--save',action='store_true');args=parser.parse_args()
    raw=Core.B.parent_input()
    for name in args.names:
        before=F.bindings();result=qualify(raw,name,args.limit)
        if args.save:flush('ISR_foreign_prefix_'+name.replace(' ','_'),result,before)
        else:print('FF_HOT_FOREIGN_ISR '+json.dumps(result,separators=(',',':')),flush=True)
