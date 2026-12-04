"""Compact actual cold/status execution of the unqualified v2 memory image.

Retains the immutable e44 negative as a dependency. No CPU case forests,
ROM/capture/emulator writer or asynchronous DMA equivalence claim.
"""
import argparse
from collections import Counter,deque
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_shared_parodius_music_v2_1204 as C
import check_shared_parodius_music_current_1204 as Previous

T=Previous.T;ROOT=C.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'
NEGATIVE=ROOT/'docs/qa/parodius-music-v1-cold-negative-1204.json'
NEGATIVE_SHA='dc6d32a9a7b8bc20ed68535f621af770ca78a506f69c11b0f1ef3d7622b9dffe'


class AudioCPU(Previous.AudioCPU):
    last=None
    history=deque(maxlen=48)
    status_callers=Counter()
    sound_reset_callers=Counter()
    def step(self):
        m=self.memory;here=T.point(self)
        if here==(0xab,0xed0a):
            ret=m[0x101+self.sp]|(m[0x102+self.sp]<<8)
            type(self).status_callers[(m.rawtags[1],m[0x145],ret)]+=1
        if here==(0xe3,0xa4da):
            ret=m[0x101+self.sp]|(m[0x102+self.sp]<<8)
            type(self).sound_reset_callers[(m.rawtags[1],m[0x145],ret)]+=1
        return super().step()


def census(raw):
    hits=[]
    for bank in range(128):
        page=raw[16+8192*bank:16+8192*(bank+1)]
        for i in range(8190):
            if page[i:i+3]in(bytes.fromhex('200aed'),bytes.fromhex('4c0aed')):
                hits.append(dict(physical_bank=bank,CPU_A=0xa000+i,opcode=page[i]))
    # These two native near callers are the executable source entry domains.
    # Other raw byte matches remain explicit, not discarded as absent.
    assert raw[C.off(29,0xa084):C.off(29,0xa084)+3]!=b''
    assert raw[C.off(29,0xa572):C.off(29,0xa572)+3]==bytes.fromhex('200aed')
    return dict(raw_direct_pattern_census=hits,
        canonical_after_SFX_call=dict(bank=29,PC=0xa572,return_word=0xa574),
        caller_reachability_complete=False,
        sound_reset_caller_coherence_complete=False)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--names',nargs='+',default=['PENTAROU','OCTOPUS','TWINBEE'])
    args=ap.parse_args()
    assert H(NEGATIVE.read_bytes())==NEGATIVE_SHA
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image,journal=C.construction(raw);assert C.inverse(image)==raw
    q=dict(passed=False,source_qualified=False,host_integration_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,ROM_files=0,Mesen=False,
        negative_predecessor=dict(path=NEGATIVE.relative_to(ROOT).as_posix(),SHA256=NEGATIVE_SHA),
        construction=dict(passed=True,inverse_exact=True,journal=C.describe(raw)),
        caller_census=census(raw),stages={},
        source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in
            (Path(__file__),Path(C.__file__),Path(C.Old.__file__),Path(Previous.__file__),
             Path(T.__file__),Path(C.Old.Data.__file__),Path(C.Old.Helpers.__file__))})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save();print('PARODIUS_V2_CONSTRUCTED '+json.dumps(dict(candidate_SHA256=H(image),inverse=True)),flush=True)
    try:
        with T.context(),patch.object(T.N,'NesMPU',AudioCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',AudioCPU),patch.object(Previous,'C',C):
            for name in args.names:
                AudioCPU.status_callers.clear();AudioCPU.sound_reset_callers.clear();AudioCPU.history.clear()
                row=Previous.smoke(image,name)
                row['observed_status_callers']=[dict(hardware_A=k[0],logical_A=k[1],return_word=k[2],count=v)
                    for k,v in AudioCPU.status_callers.items()]
                row['observed_sound_reset_callers']=[dict(hardware_A=k[0],logical_A=k[1],return_word=k[2],count=v)
                    for k,v in AudioCPU.sound_reset_callers.items()]
                q['stages'][name]=row;save()
                print('PARODIUS_V2_SMOKE '+json.dumps(dict(name=name,passed=True)),flush=True)
        q['passed']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        c=AudioCPU.last
        if c is not None:q['failure']['CPU']=dict(PC=c.pc,SP=c.sp,A=c.a,X=c.x,Y=c.y,P=c.p,
            tags=c.memory.rawtags,history=list(AudioCPU.history),
            status_callers=[dict(hardware_A=k[0],logical_A=k[1],return_word=k[2],count=v)
                for k,v in AudioCPU.status_callers.items()])
        save();raise
    save();print('PARODIUS_V2_DONE '+json.dumps(dict(passed=True,source_qualified=False,
        receipt_SHA256=H(args.output.read_bytes()))),flush=True)


if __name__=='__main__':main()
