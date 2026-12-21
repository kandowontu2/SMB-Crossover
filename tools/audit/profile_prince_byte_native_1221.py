"""Native reached decoder costs; one aggregate, no PNG/state dumps."""
from pathlib import Path
import argparse,json
import capture_lives_native_1214 as Lives
import probe_jay_stage_control_1215 as Extended


def controller(image,row):
    text=Extended.controller(image,row,transition=True,settled=True,foot=True)
    marker='local hardwareNmiStart=nil';assert text.count(marker)==1
    hook='''
qm.prince_byte_profile={entries={},returns={},cycles={},open={}}
local function princeWorker(a)
 local p=emu.convertAddress(a)
 return p and p.address//8192==2 and emu.read(0x1da1,emu.memType.nesWorkRam)==2
  and emu.read(0xc0d4,emu.memType.nesDebug)==0x60
  and emu.read(0xc0c8,emu.memType.nesDebug)==0x91
  and emu.read(0xc0c9,emu.memType.nesDebug)==3
  and emu.read(0xc0ca,emu.memType.nesDebug)==0xd1
  and emu.read(0xc0cb,emu.memType.nesDebug)==3
end
for _,site in ipairs({{0xc0a9,0xc0c7,'GetByte'},{0xc0c8,0xc0d4,'PutByte'}})do
 local begin,ending,key=site[1],site[2],site[3]
 emu.addMemoryCallback(guarded(function(a)
  if not princeWorker(a)then return end
  local q=qm.prince_byte_profile
  q.entries[key]=(q.entries[key]or 0)+1
  assert(not q.open[key],'No recursive byte helper')
  q.open[key]=emu.getState()['cpu.cycleCount']
 end),emu.callbackType.exec,begin)
 emu.addMemoryCallback(guarded(function(a)
  if not princeWorker(a)then return end
  local q=qm.prince_byte_profile;local start=q.open[key]
  if not start then return end
  local cycles=emu.getState()['cpu.cycleCount']-start
  local bucket=q.cycles[key]or{count=0,sum=0,min=cycles,max=cycles,histogram={}}
  q.cycles[key]=bucket;bucket.count=bucket.count+1;bucket.sum=bucket.sum+cycles
  bucket.min=math.min(bucket.min,cycles);bucket.max=math.max(bucket.max,cycles)
  local h=tostring(cycles);bucket.histogram[h]=(bucket.histogram[h]or 0)+1
  q.returns[key]=(q.returns[key]or 0)+1;q.open[key]=nil
 end),emu.callbackType.exec,ending)
end
'''
    return text.replace(marker,hook+'\n'+marker,1)


def run(out):
    T=Lives.T;raw=T.B.ROM.read_bytes();rows=T.Q.R.PREV.roster(raw)
    script,target=T.B.SHARED/'controller.lua',T.B.SHARED/'candidate.nes'
    idle=script.read_bytes();assert idle.startswith(b'-- Shared Mesen queue idle.')and target.read_bytes()==raw
    try:
        script.write_text(controller(raw,rows['PRINCE PERSIA']),encoding='utf8')
        response=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(raw),180)
    finally:script.write_bytes(idle)
    assert T.B.ROM.read_bytes()==target.read_bytes()==raw
    receipt=response.get('receipt')or{};profile=receipt.get('qm',{}).get('prince_byte_profile',{})
    assert response['passed']and receipt.get('script_RAM_writes')==0
    assert len(response['images'])==2 and profile.get('entries',{}).get('PutByte',0)>0,profile
    assert profile['entries']==profile['returns']and not profile['open'],profile
    q=dict(passed=True,ROM_SHA256=T.H(raw),source_SHA256=T.H(Path(__file__).read_bytes()),
        script_SHA256=response['script_SHA256'],profile=profile,PNG_files_retained=0,
        receipt=receipt,scope='Real native helper entry-to-RTS opcode cycles, excluding final RTS and caller JSR; interrupt time remains included.')
    path=out/'receipt.json'
    if path.exists():
        old=json.loads(path.read_bytes())
        q['superseded_observer']=dict(source_SHA256=old['source_SHA256'],profile=old['profile'],
            reason='Earlier observer included the restored final-state decoder whereC0D4 is DEC rather thanRTS, plus three unrelated entry visits. It does not qualify byte-stream helper costs.')
    out.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(q,indent=2)+'\n')
    print('NATIVE_PRINCE_BYTE_PROFILE',profile,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
