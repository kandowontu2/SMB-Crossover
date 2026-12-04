"""Final mapped v4 ordered core: every intro and two loops for three heroes.

Direct private StableStart/StableTick callbacks, not whole NMI per frame.
Actual placed compressed streams, tables, E code and mapping tail are used.
"""
import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path

import compose_shared_parodius_music_v4_1204 as C
import check_parodius_music_host_lifecycle_1204 as Host

T=Host.T;ROOT=C.ROOT;H=lambda b:sha256(b).hexdigest()
OUT=ROOT/'build/music-ordered-adapter-source-1203/receipt.json'
CANDIDATE=Host.CANDIDATE
HOST=ROOT/'docs/qa/parodius-music-host-lifecycle-source-1204.json'
HOST_SHA='48ab790bf0c7a568fe21e9476f6c852c5baa879242373a79a7c6393966c01c69'


class Bus(list):
    def __init__(self,image):
        super().__init__([0]*65536);self.image=image;self.A=0xe7;self.E=0xab
        self.apu=[];self.mapping=[];self.rom_writes=[];self.rawtags=[0xfe,0xe7,0xf4,0xab]
    def __getitem__(self,k):
        if isinstance(k,int):
            if 0xa000<=k<0xc000:return self.image[C.off(self.A&127,k)]
            if k>=0xe000:return self.image[C.off(self.E&127,k)]
        return list.__getitem__(self,k)
    def __setitem__(self,k,v):
        if isinstance(k,int):
            v&=255
            if k==0x5115:self.A=v;self.rawtags[1]=v;self.mapping.append((k,v))
            if k==0x5117:self.E=v;self.rawtags[3]=v;self.mapping.append((k,v))
            if 0x4000<=k<=0x4017:self.apu.append((k,v))
            if k>=0x8000:self.rom_writes.append((k,v))
        return list.__setitem__(self,k,v)


def replay(image,name):
    themes=Host.source_themes();index=next(i for i,(n,_)in enumerate(themes)if n==name)
    rows=themes[index][1];expected=rows['intro']+rows['loop']*2
    symbols=C.Data.actual_program()[0]['symbols'];m=Bus(image)
    # Deterministic stack history remains live above the direct callback frame.
    list.__setitem__(m,slice(0x100,0x200),bytes((i*37+11)&255 for i in range(256)))
    cpu=T.Strict.Strict(memory=m,pc=symbols['OM23StableStart'])
    minimum=255;costs=[];writes=0;trace=sha256();mapping_digest=sha256()
    def call(pc,a,x,y,p,bank,label):
        nonlocal minimum
        cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p=pc,0xcf,a,x,y,p
        m.A=bank;m.rawtags[1]=bank;list.__setitem__(m,0x145,bank)
        cpu.stPushWord(0x5aff)
        smc=bytes(m[0x15a:0x17b]);live=bytes(m[0x1d0:0x200])
        m.apu.clear();m.mapping.clear();before=cpu.processorCycles
        for _ in range(40000):
            if(cpu.pc,cpu.sp)==(0x5b00,0xcf):break
            cpu.step();minimum=min(minimum,cpu.sp)
        else:raise AssertionError(('Mapped private callback bound',name,hex(cpu.pc)))
        assert bytes(m[0x15a:0x17b])==smc,('All33 SMC bytes',name,label,bytes(m[0x15a:0x17b]).hex(),smc.hex())
        assert bytes(m[0x1d0:0x200])==live,('Live source frame',name,label)
        assert(m.A,m[0x145],m.E)==(bank,bank,0xab),('Mapping restore',name,label,(m.A,m[0x145],m.E),(bank,bank,0xab))
        assert not m.rom_writes,('Unexpected high memory store',name,label,m.rom_writes[-12:],
            {k:hex(m[symbols[k]]|(m[symbols[k]+1]<<8))for k in('XgLzPosition','XgLzCopy')})
        return cpu.processorCycles-before
    call(symbols['OM23StableStart'],0xad,index,0x3d,0x65,0xe7,'Start')
    intro_bank=(44,42,103)[index];loop_bank=(42,42,43)[index]
    assert m.mapping==[(0x5115,intro_bank|128),(0x5115,0xe7)]
    assert m[symbols['XgAudioSelection']]==index
    for frame,row in enumerate(expected):
        flags=(0x65,0x24,0xa9)[frame%3]
        cost=call(symbols['OM23StableTick'],0xad,23,61,flags,0xb3,frame)
        physical=[(a,(v+0xc4)&255 if a==0x4012 else v)for a,v in row]
        assert m.apu==physical,('Mapped original source events',name,frame,m.apu,physical)
        assert(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc)==(0xb3,23,61,(flags|0x30)&~0x82|0x80,0xcf,0x5b00),(
            'Private callback ABI',name,frame,(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp,cpu.pc),
            (0xb3,23,61,(flags|0x30)&~0x82|0x80,0xcf,0x5b00))
        n=len(rows['intro']);old_bank=intro_bank if frame<=n else loop_bank
        maps=[(0x5115,old_bank|128)]
        if frame>=n and(frame-n)%len(rows['loop'])==0:maps.append((0x5115,loop_bank|128))
        maps.append((0x5115,0xb3))
        assert m.mapping==maps,('Exact actual stream/restore transactions',name,frame,m.mapping,maps)
        for a,v in m.apu:trace.update(bytes((a&255,a>>8,v)))
        for a,v in m.mapping:mapping_digest.update(bytes((a&255,a>>8,v)))
        costs.append(cost);writes+=len(row)
    return dict(passed=True,name=name,frames=len(expected),intro_frames=len(rows['intro']),
        loop_frames=len(rows['loop']),complete_loop_iterations=2,ordered_APU_stores=writes,
        ordered_APU_SHA256=trace.hexdigest(),ordered_mapper_SHA256=mapping_digest.hexdigest(),
        minimum_direct_callback_SP=minimum,mean_direct_callback_cycles=sum(costs)/len(costs),
        peak_direct_callback_cycles=max(costs),actual_v4_E_code_tables_and_raw_A_streams=True,
        exact_all33_SMC_live_frame_and_hardware_logical_A_restore=True,
        no_world_noise_mask_in_this_replay=True,source4012_relocation_delta=0xc4,
        fixture_not_NMI_frame_cadence_and_no_DMC_fetch_timing_claim=True)


def main():
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=OUT)
    ap.add_argument('--names',nargs='+',default=['PENTAROU','OCTOPUS','TWINBEE']);args=ap.parse_args()
    raw=C.ROM.read_bytes();assert H(raw)==C.PARENT
    image=C.compose(raw);assert H(image)==CANDIDATE and C.inverse(image)==raw
    assert H(HOST.read_bytes())==HOST_SHA
    q=json.loads(args.output.read_bytes())if args.output.exists()else dict(passed=False,stages={})
    if 'failure'in q:
        q.setdefault('retained_fixture_errors',[]).append(dict(failure=q.pop('failure'),source_SHA256=q.get('source_SHA256')))
    q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),source_only=True,source_qualified=False,
        ROM_files=0,Mesen=False,host_lifecycle=dict(path=HOST.relative_to(ROOT).as_posix(),SHA256=HOST_SHA),
        source_SHA256={p.relative_to(ROOT).as_posix():H(p.read_bytes())for p in
            (Path(__file__),Path(C.__file__),Path(C.V3.__file__),Path(C.V2.__file__),Path(C.Old.__file__),
             Path(Host.__file__),Path(T.__file__),Path(C.Data.__file__),Path(C.Helpers.__file__))})
    args.output.parent.mkdir(parents=True,exist_ok=True)
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.J.strict_context():
            for name in args.names:
                assert name not in q['stages'],'Do not replay a completed source theme'
                q['stages'][name]=replay(image,name);save()
                print('PARODIUS_MAPPED_REPLAY '+json.dumps(q['stages'][name],separators=(',',':')),flush=True)
        q['passed']=all(n in q['stages']for n in('PENTAROU','OCTOPUS','TWINBEE'))
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error));save();raise
    save();print('PARODIUS_MAPPED_REPLAY_DONE '+json.dumps(dict(passed=q['passed'],
        receipt_SHA256=H(args.output.read_bytes()))),flush=True)


if __name__=='__main__':main()
