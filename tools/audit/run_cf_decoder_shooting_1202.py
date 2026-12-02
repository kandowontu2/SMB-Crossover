"""Controller-only CF starting-weapon regression for the shared decoder.

Reuse the clock/queue of the established opening observer, replacing only
its16-update walking phase with B held. Witness real weapon allocation in
the unchanged CF actor code. No game-state writes or captures.
"""
import argparse
import json
from unittest.mock import patch

import check_shared_result_copy_1123 as Compare
import run_global_opening_lag_1129 as Current
from run_shared_source_candidate_1202 import prepare, H

NAMES = ('BURNS', 'SMITH', 'IRON', 'BEANS')
ALLOCATE_FILE = 2006215
ALLOCATE = bytes.fromhex('9982c3c90af0034ce7a0a90099b2c34c')


def shooting(text):
    def replace(old, new):
        nonlocal text
        assert text.count(old) == 1, old
        text = text.replace(old, new, 1)
    replace('local function finish(ok,why)',
        "local shots=0\nlocal function finish(ok,why)\n if ok then assert(shots>0,'Real starting-weapon allocation observed')end")
    replace('character=C.name,', 'character=C.name,shot_allocations=shots,shooting_probe=true,')
    replace("name='Right16'", "name='B16'")
    replace('pad=1 end', 'pad=64 end')
    replace("phases[2].after.x>phases[2].before.x,'Right moves through the empty opening'",
        "phases[2].after.x==phases[2].before.x,'Shooting stays in the empty opening'")
    replace('right=pad&1~=0,down=pad&4~=0,', 'right=pad&1~=0,b=pad&64~=0,down=pad&4~=0,')
    text += r'''
emu.addMemoryCallback(guarded(function()
 if not started or not live or not live.observe or ticks<48 then return end
 local mapped=emu.convertAddress(0xa0ba)
 if not mapped or mapped.memType~=emu.memType.nesWorkRam or mapped.address~=0x20ba then return end
 local cpu=emu.getState();local slot,kind=cpu['cpu.y'],cpu['cpu.a']
 assert(r(0x6002)==31 and r(0x75b)==0,'Ordinary starting CF tier')
 assert(slot>=10 and slot<=21 and kind==1,'Genuine basic shot kind and source slot')
 assert(emu.read(2*8192+0x382+slot,emu.memType.nesWorkRam)==kind,'Shot stored in its actual actor slot')
 shots=shots+1
end),emu.callbackType.exec,0xa0ba)
'''
    Current.Cadence.Previous.LuaRuntime().compile(text)
    return text


def native(raw, image, downloads=False):
    base=Current.Cadence.Previous
    timing=base.Timing
    work=timing.SHARED
    target,script=work/'candidate.nes',work/'controller.lua'
    assert set(work.iterdir())=={target,script} and target.read_bytes()==raw
    for payload in (raw,image):
        assert payload[ALLOCATE_FILE:ALLOCATE_FILE+len(ALLOCATE)]==ALLOCATE
    guard=base.check(timing.ROM)
    assert guard['ROM_sha256']==H(raw) and not guard['matching_patch_files']
    base.require_free_workspace(timing.R,timing.ROM,allow_interactive=True)
    original=script.read_bytes()
    reference,rows=Current.current_observer_image(raw),base.roster(raw)
    launches=(('actual Downloads',raw,timing.ROM),) if downloads else (
        ('parent',raw,timing.ROM),('trial',image,target))
    try:
        for label,payload,path in launches:
            if path==target:target.write_bytes(payload)
            for name in NAMES:
                text=shooting(Compare.Cadence.controller(reference,rows[name]))
                assert text.count(timing.PIN)==1
                script.write_bytes(text.replace(timing.PIN,H(payload),1).encode())
                result=base.run(script,path,work/'capture',H(payload),100,long_no_capture=True)
                assert result['passed'],result['receipt']['reason']
                assert not result['images'] and result['outputs_written']==0
                record=dict(version=label,ROM=H(payload),character=name,
                    receipt_SHA256=result['receipt_SHA256'],receipt=result['receipt'])
                print('CF_SHOOTING '+json.dumps(record,separators=(',',':')),flush=True)
    finally:
        target.write_bytes(raw)
        script.write_bytes(original)
        assert target.read_bytes()==timing.ROM.read_bytes()==raw
        assert set(work.iterdir())=={target,script} and base.check(timing.ROM)==guard


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proof',required=True,type=__import__('pathlib').Path)
    parser.add_argument('--downloads',action='store_true')
    args=parser.parse_args()
    raw,image=prepare('compose_shared_cf_service_index_1130',args.proof,args.downloads)
    native(raw,image,args.downloads)
