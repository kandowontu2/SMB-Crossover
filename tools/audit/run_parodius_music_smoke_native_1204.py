"""Root-only diagnostic music smoke in the existing two-file Mesen queue.

Natural menu/Start and controller input only. Retain one compact aggregate,
not captures or duplicate ROMs. This diagnostic does not authorize delivery.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import json

import compose_shared_parodius_music_v4_1204 as C
import run_metadata_openings_1202 as Opening
import run_stdout_mesen_1110 as Native
import check_shared_parodius_music_current_1204 as Source
from nightly_patch_guard_v1 import check

ROOT = Path(__file__).resolve().parents[2]
SHARED = ROOT / 'build/smb2-flag-native-1113'
OUT = SHARED / 'parodius-smoke.json'
PROOF = ROOT / 'docs/qa/parodius-music-v4-source-smoke-1204.json'
PIN = 'faa184547b3ada51d1209bb071a61f2a57ca872da1ecd81d3963d3b171018b5a'
H = lambda b: sha256(b).hexdigest()

EXTRA = r'''
local function physical(a,bank)
 local q=emu.convertAddress(a)
 return q and q.memType==emu.memType.nesPrgRom and q.address==bank*8192+(a&8191)
end
emu.addMemoryCallback(guarded(function()
 if not physical(0xf685,43)then return end
 audio.ticks=audio.ticks+1
 audio.frames[#audio.frames+1]={frame=frame,events={},owner=r(0x6f37),
  stream=r(0x6f39),pointer=r(0xde)+256*r(0xdf),logicalA=r(0x145)}
 assert(#audio.frames<=160,'Bounded music frame witness')
end),emu.callbackType.exec,0xf685)
emu.addMemoryCallback(guarded(function()
 if not physical(0xf794,43)then return end
 local f=audio.frames[#audio.frames];assert(f,'Writer follows real Tick')
 local s=emu.getState();local reg=s['cpu.x'];local value=s['cpu.a']
 assert(reg>=0 and reg<=23,'Ordered APU register range')
 f.events[#f.events+1]={0x4000+reg,value}
 assert(#f.events<=128,'Bounded events per source frame')
end),emu.callbackType.exec,0xf794)
emu.addMemoryCallback(guarded(function(_,value)
 if value~=0xab then return end
 local s=emu.getState()
 local row={frame=frame,oldE=emu.convertAddress(0xf685).address//8192,
  remaining=s['apu.dmc.bytesRemaining'],disable=s['apu.dmc.disableDelay'],
  start=s['apu.dmc.transferStartDelay'],current=s['apu.dmc.currentAddr']}
 audio.acquires[#audio.acquires+1]=row
 assert(#audio.acquires<=8,'Bounded new-E acquisitions')
 assert(row.remaining==0 and row.disable==0 and row.start==0,
  'Old DMC DMA must retire before new sample bank publication')
end),emu.callbackType.write,0x5117)
emu.addMemoryCallback(guarded(function(address,value)
 if not physical(address,43)then return end
 audio.sampleReads=audio.sampleReads+1
 if #audio.sampleReadPrefix<16 then
  audio.sampleReadPrefix[#audio.sampleReadPrefix+1]={address,value,frame}
 end
end),emu.callbackType.read,0xf140,0xf640)
'''


def controller(raw, row, candidate):
    base = Opening.G.Current.Cadence.Previous
    reference = Opening.G.Current.current_observer_image(raw)
    text = Opening.controller(reference, row)
    if row['name'] in ('OCTOPUS', 'TWINBEE', 'PENTAROU'):
        for old, new in (('ticks<48', 'ticks<16'), ('ticks==48', 'ticks==16'),
                ('ticks<64', 'ticks<32'), ('ticks==64', 'ticks==32'),
                ('ticks>=64', 'ticks>=32'), ('idle48', 'idle16'),
                ('64 actual Main completions', '32 actual Main completions'),
                ('empty64-Main', 'empty32-Main')):
            assert old in text, old
            text = text.replace(old, new)
    assert text.count(base.Timing.PIN) == 1
    text = text.replace(base.Timing.PIN, H(candidate), 1)
    marker = 'local function finish(ok,why)'
    assert text.count(marker) == 1
    text = text.replace(marker, 'local audio={ticks=0,frames={},acquires={},sampleReads=0,sampleReadPrefix={}}\n'+marker, 1)
    marker = 'phases=phases,terminal=state(),'
    assert text.count(marker) == 1
    text = text.replace(marker, 'audio=audio,phases=phases,terminal=state(),', 1)
    marker = 'local function frames(n)'
    assert text.count(marker) == 1
    text = text.replace(marker, EXTRA+'\n'+marker, 1)
    base.LuaRuntime().compile(text)
    return text


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('characters', nargs='*', default=['PENTAROU', 'OCTOPUS', 'TWINBEE'])
    args = ap.parse_args()
    proof = json.loads(PROOF.read_bytes())
    assert proof['passed'] and proof['candidate_SHA256'] == PIN
    for path, digest in proof['source_SHA256'].items():
        assert H((ROOT/path).read_bytes()) == digest, path
    raw = C.ROM.read_bytes()
    assert H(raw) == C.PARENT
    candidate = C.compose(raw)
    assert H(candidate) == PIN and C.inverse(candidate) == raw
    target, script = SHARED/'candidate.nes', SHARED/'controller.lua'
    assert set(SHARED.iterdir()) == {target, script} and target.read_bytes() == raw
    guard = check(C.ROM)
    assert not guard['matching_patch_files']
    previous = script.read_bytes()
    rows = Opening.G.Current.Cadence.Previous.roster(raw)
    report = dict(passed=False,diagnostic_only=True,delivery_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=PIN,source_smoke_SHA256=H(PROOF.read_bytes()),
        cases=[],captures=0,source_SHA256=H(Path(__file__).read_bytes()))
    def save(): OUT.write_text(json.dumps(report,separators=(',',':'))+'\n')
    save()
    try:
        target.write_bytes(candidate)
        for name in args.characters:
            text = controller(raw,rows[name],candidate)
            script.write_bytes(text.encode())
            result = Native.run(script,target,SHARED/'capture',PIN,100,long_no_capture=True)
            case = dict(name=name,result=result)
            report['cases'].append(case)
            save()
            assert not result['images'] and not result['outputs_written']
            assert result['passed'],result['receipt'].get('reason')
            audio = result['receipt']['audio']
            expected = Source.source_rows(name)
            observed = audio['frames']
            assert audio['ticks'] == len(observed) and len(observed)>=32
            assert len(observed)<=len(expected)
            for i,frame in enumerate(observed):
                # The shared Lua serializer emits an empty table as {}, while
                # all nonempty event arrays remain ordered JSON arrays. Only
                # that exact empty representation is normalized here.
                events = [] if frame['events']=={} else frame['events']
                assert events==[list(p)for p in expected[i]],(name,i,'native ordered events')
                assert frame['owner']==0xf0
            assert audio['acquires'] and audio['sampleReads']>0
            case['original_ordered_events_match']=True
            save()
            print('PARODIUS_NATIVE_SMOKE '+json.dumps(dict(name=name,passed=True,
                ticks=audio['ticks'],sample_reads=audio['sampleReads'],
                receipt_SHA256=result['receipt_SHA256'])),flush=True)
        report['passed']=True
    except BaseException as e:
        report['failure']=repr(e)
        raise
    finally:
        save()
        script.write_bytes(previous)
        target.write_bytes(raw)
        assert C.ROM.read_bytes()==target.read_bytes()==raw and check(C.ROM)==guard
        assert set(SHARED.iterdir())=={target,script,OUT}
        print('PARODIUS_NATIVE_AGGREGATE '+json.dumps(dict(passed=report['passed'],
            SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size)),flush=True)


if __name__=='__main__':main()
