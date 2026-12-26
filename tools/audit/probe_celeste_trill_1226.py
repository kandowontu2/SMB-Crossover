"""Observe actual current Celeste audio writes without retaining media."""
from pathlib import Path
from collections import Counter
import json,argparse
import probe_celeste_dmc_candidate_1225 as Old
import component_celeste_trill_1226 as Component

PIN='380abe942c24c32efe55ebb150eb86d6f719fc08856921c766a04216636cd2d1'
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/bgm-dpad-current-1225'

def controller(raw,cue=0):
    t=Old.controller(raw)
    start=t.index('local watched={')
    end=t.index('local traceNmi,traceMask',start)
    t=t[:start]+'''local watched={}
for a=0x4000,0x4017 do watched[a]=true end
for a=0x5000,0x5015 do watched[a]=true end
'''+t[end:]
    t=t.replace("#diag.registers<4096","#diag.registers<30000")
    t=t.replace('if diag.armed and watched[a]then','''if a==0x5010 or a==0x5011 then
  diag.PCM_writes=diag.PCM_writes or {}
  if #diag.PCM_writes<32 then diag.PCM_writes[#diag.PCM_writes+1]=point(a,v,'PCM')end
 end
 if diag.armed and watched[a]then''')
    t=t.replace('diag.frames=diag.frames+1','''diag.frames=diag.frames+1
  if diag.settled_frame and diag.frames%64==0 then
   diag.states=diag.states or {}
   local s={}
   for a=0xdd00,0xdeac do s[#s+1]=emu.read(6*8192+(a&8191),emu.memType.nesWorkRam)end
   diag.states[#diag.states+1]=s
  end''')
    t=t.replace("wait(6);diag.armed=true;",f"for i=1,{cue} do press('right')end;wait(6);diag.armed=true;")
    return t

def run(candidate=False):
    raw=Old.B.B.C.T.B.ROM.read_bytes()
    assert Old.H(raw)==PIN
    shared=Old.B.B.C.T.B.SHARED
    target=shared/'candidate.nes';script=shared/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    image,z=Component.build(raw) if candidate else (raw,None)
    pin=Old.H(image)
    try:
        target.write_bytes(image)
        script.write_text(controller(image),encoding='utf-8')
        r=Old.B.B.C.T.B.Native.run(script,target,OUT/'capture',pin,180)
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)
    assert r['passed'],r['receipt'].get('reason')
    d=r['receipt']['diagnostic']
    rows=d['registers']
    summary=Counter((x['kind'],f"{x['address']:04X}",x['value']) for x in rows)
    q=dict(nightly=pin,emulator=r['emulator_SHA256'],script=r['script_SHA256'],passed=True,
           counts=[dict(kind=k[0],address=k[1],value=k[2],count=v) for k,v in sorted(summary.items())],diagnostic=d,
           scope='Controller-only installed Celeste overworld, 512 settled frames. Register evidence only, no waveform or physical hardware claim.')
    name='celeste-trill-private-1226.json'if candidate else 'celeste-trill-native-1226.json'
    (ROOT/'docs/qa'/name).write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('TRACE',len(rows),'hosts',len(d['host_calls']),flush=True)
    for a in (0x5015,0x5000,0x5002,0x5003,0x5004,0x5006,0x5007,0x4000,0x4001,0x4002,0x4003,0x4007,0x4015,0x4011,0x5010,0x5011):
        hit=[x for x in rows if x['address']==a]
        print(hex(a),Counter((x['kind'],x['value']) for x in hit),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidate',action='store_true');args=p.parse_args()
    run(args.candidate)
