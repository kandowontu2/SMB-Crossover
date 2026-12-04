"""Actual source callbacks of the private manual-transport v3 music image.

One aggregate retains the v2 negative and each completed genuine cold cohort.
No ROM/emulator/capture writer or asynchronous DMC hardware claim.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_shared_parodius_music_v3_1204 as C
import check_shared_parodius_music_v2_1204 as Prior

T=Prior.T;Previous=Prior.Previous
ROOT=C.ROOT;OUT=Prior.OUT;H=lambda b:sha256(b).hexdigest()


class AudioCPU(Prior.AudioCPU):
    decoder_trace=[]
    def step(self):
        m=self.memory
        if getattr(m,'pa23_trace',False)and len(type(self).decoder_trace)<50:
            here=T.point(self);s=m.pa23_symbols
            if here[0]==0xab and here[1]in(s['OM23Start'],s['OM23Tick'],s['OM23RawByte'],s['OM23WriteApu']):
                ptr=m[s['XgAudioPtr']]|m[s['XgAudioPtr']+1]<<8
                type(self).decoder_trace.append(dict(PC=here[1],A=self.a,X=self.x,Y=self.y,
                    hardware_A=m.rawtags[1],logical_A=m[0x145],pointer=ptr,
                    pointed_byte=m[ptr],stream_bank=m[s['XgAudioBank']],
                    selection=m[s['XgAudioSelection']]))
        return super().step()


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--names',nargs='+',default=['PENTAROU','OCTOPUS','TWINBEE']);args=ap.parse_args()
    previous_attempt=json.loads(args.output.read_bytes())if args.output.exists()else None
    inherited=previous_attempt
    if inherited and inherited.get('candidate_SHA256')!='2e2235a7bf9080fd0e2f502bf1bf242e94f3f5a70646e5d4419294e1d6315c4e':
        inherited=inherited.get('retained_v2_negative')
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image,journal=C.construction(raw);assert C.inverse(image)==raw
    q=dict(passed=False,source_qualified=False,host_integration_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,ROM_files=0,Mesen=False,
        retained_v2_negative=inherited,
        previous_attempt=previous_attempt,
        negative_v1=dict(path=Prior.NEGATIVE.relative_to(ROOT).as_posix(),SHA256=Prior.NEGATIVE_SHA),
        construction=dict(passed=True,inverse_exact=True,journal=C.describe(raw)),
        caller_census=Prior.census(raw),stages={},
        source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in
            (Path(__file__),Path(C.__file__),Path(C.V2.__file__),Path(C.Old.__file__),
             Path(Prior.__file__),Path(Previous.__file__),Path(T.__file__),
             Path(C.Data.__file__),Path(C.Helpers.__file__))})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save();print('PARODIUS_V3_CONSTRUCTED '+json.dumps(dict(candidate_SHA256=H(image),inverse=True)),flush=True)
    try:
        with T.context(),patch.object(T.N,'NesMPU',AudioCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',AudioCPU),patch.object(Previous,'C',C):
            for name in args.names:
                AudioCPU.status_callers.clear();AudioCPU.sound_reset_callers.clear();AudioCPU.history.clear();AudioCPU.decoder_trace=[]
                row=Previous.smoke(image,name)
                row['observed_status_callers']=[dict(hardware_A=k[0],logical_A=k[1],return_word=k[2],count=v)
                    for k,v in AudioCPU.status_callers.items()]
                row['observed_sound_reset_callers']=[dict(hardware_A=k[0],logical_A=k[1],return_word=k[2],count=v)
                    for k,v in AudioCPU.sound_reset_callers.items()]
                q['stages'][name]=row;save()
                print('PARODIUS_V3_SMOKE '+json.dumps(dict(name=name,passed=True)),flush=True)
        q['passed']=True
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        c=AudioCPU.last
        if c is not None:q['failure']['CPU']=dict(PC=c.pc,SP=c.sp,A=c.a,X=c.x,Y=c.y,P=c.p,
            tags=c.memory.rawtags,history=list(AudioCPU.history),
            decoder_trace=AudioCPU.decoder_trace,
            status_callers=[dict(hardware_A=k[0],logical_A=k[1],return_word=k[2],count=v)
                for k,v in AudioCPU.status_callers.items()])
        save();raise
    save();print('PARODIUS_V3_DONE '+json.dumps(dict(passed=True,source_qualified=False,
        receipt_SHA256=H(args.output.read_bytes()))),flush=True)


if __name__=='__main__':main()
