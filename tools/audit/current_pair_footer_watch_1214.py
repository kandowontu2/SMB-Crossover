"""Native physical-WRAM footer observer; generator only, no emulator ownership.

The existing controller supplies genuine menu, music initialization and play.
Only DFE4..DFEF (physical offset1FE4..1FEF in banks2/3) is watched: nearby
mutable clock mailboxes and every other physical WRAM bank are excluded.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json

H = lambda b: sha256(b).hexdigest()


def prefixes(raw):
    def get(bank, pc, size):
        at = 16 + bank * 8192 + (pc & 8191)
        return raw[at:at + size]
    result = {}
    for index in range(8):
        ptr = get(65, 0xABAF + index, 1)[0] | get(65, 0xABB7 + index, 1)[0] << 8
        row = get(126 if ptr < 0xA000 else 65, ptr, 16)
        owner = 36 if index == 7 else 37 + index
        assert row[:2] == bytes((0xA7, owner))
        result[row[:4].hex()] = dict(owner=owner, header=row.hex())
    jay = get(65, 0xA728, 16)
    assert jay[:4] == bytes.fromhex('aa10200e')
    result[jay[:4].hex()] = dict(owner=16, alternates=[32, 64], header=jay.hex())
    assert len(result) == 9
    assert get(127, 0xE33C, 5) == bytes.fromhex('488a489848')
    assert get(127, 0xE40F, 1) == b'\x40'
    for entry, before in ((0xAE00, '08488a489848'), (0xAE0A, '08488a489848'),
                          (0xA87F, '08488a489848'), (0xA696, '08482010a7')):
        assert get(65, entry, len(bytes.fromhex(before))) == bytes.fromhex(before)
    return result


def watch(raw):
    known = prefixes(raw)
    keys = ','.join('["%s"]=true' % key for key in sorted(known))
    return r'''
qm={physical_footer_watch=true,tail_first=0x1fe4,tail_past=0x1ff0,
    constructor_calls={},scope_writes={constructor=0,retire=0,foreground=0,busyNMI=0,normalNMI=0},
    nmi={total=0,busy=0,normal=0,valid_pair=0,busy_valid_pair=0,maximum_depth=0},
    seen_prefixes={},music_RAM_maps={},live_tail_writes=0,nmi_header_changes=0,violations={}}
local footerKnown={KEYS}
local footerScopes={}
local footerNMIs={}
local function footerByte(bank,offset)
 return emu.read(bank*8192+offset,emu.memType.nesWorkRam)
end
local function footerPrefix(bank)
 local t={}
 for i=0,3 do t[#t+1]=string.format('%02x',footerByte(bank,0x1fe0+i))end
 return table.concat(t)
end
local function footerHeader(bank)
 local t={}
 for i=0,15 do t[#t+1]=string.format('%02x',footerByte(bank,0x1fe0+i))end
 return table.concat(t)
end
local function footerSeen()
 local a,b=footerPrefix(2),footerPrefix(3)
 if footerKnown[a]then qm.seen_prefixes[a]=(qm.seen_prefixes[a]or 0)+1 end
 if footerKnown[b]then qm.seen_prefixes[b]=(qm.seen_prefixes[b]or 0)+1 end
 return a==b and footerKnown[a],a,b
end
local function footerViolation(kind,bank,at,value,prefix)
 qm.violations[#qm.violations+1]={kind=kind,bank=bank,offset=at,value=value,prefix=prefix,
   pc=emu.getState()['cpu.pc'],nmi_depth=#footerNMIs}
 assert(false,'Paired header lifetime: '..kind)
end
local function footerPhase()
 local n=footerNMIs[#footerNMIs]
 if n then return n.busy and 'busyNMI'or 'normalNMI'end
 local s=footerScopes[#footerScopes]
 return s and s.kind or 'foreground'
end
for _,bankValue in ipairs({2,3})do
 local bank=bankValue
 emu.addMemoryCallback(guarded(function(at,value)
  local phase=footerPhase()
  qm.scope_writes[phase]=qm.scope_writes[phase]+1
  local key=footerPrefix(bank)
  if footerKnown[key]then
   qm.live_tail_writes=qm.live_tail_writes+1
   footerViolation('live immutable tail writer',bank,at%8192,value,key)
  end
 end),emu.callbackType.write,bank*8192+0x1fe4,bank*8192+0x1fef,
   emu.cpuType.nes,emu.memType.nesWorkRam)
end
for _,entry in ipairs({{0xae00,0xaee1,'constructor'}, {0xae0a,0xaee1,'retire'},
                       {0xa87f,0xa9f0,'constructor'}, {0xa696,0xa6da,'constructor'}})do
 local start,done,kind=entry[1],entry[2],entry[3]
 emu.addMemoryCallback(guarded(function(pc)
  if bankAt(pc)~=65 then return end
  if start==0xa696 and not(r(0x6002)==16 and(r(0x730b)&0x60==0x20 or r(0x730b)&0x60==0x40))then return end
  local st=emu.getState()
  footerScopes[#footerScopes+1]={done=done,sp=st['cpu.sp'],kind=kind}
  local key=string.format('%04x',start)
  qm.constructor_calls[key]=(qm.constructor_calls[key]or 0)+1
 end),emu.callbackType.exec,start)
end
for _,doneValue in ipairs({0xaee1,0xa9f0,0xa6da})do
 local done=doneValue
 emu.addMemoryCallback(guarded(function(pc)
  if bankAt(pc)~=65 then return end
  local s=footerScopes[#footerScopes]
  if s and s.done==done and s.sp==emu.getState()['cpu.sp']then table.remove(footerScopes)end
 end),emu.callbackType.exec,done)
end
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)~=127 then return end
 local busy=r(0x139)&0x80~=0
 local valid=footerSeen()
 local n={busy=busy,valid={},headers={}}
 for bank=2,3 do
  n.valid[bank]=footerKnown[footerPrefix(bank)]or false
  n.headers[bank]=footerHeader(bank)
 end
 footerNMIs[#footerNMIs+1]=n
 qm.nmi.total=qm.nmi.total+1
 qm.nmi[busy and 'busy'or 'normal']=qm.nmi[busy and 'busy'or 'normal']+1
 if valid then
  qm.nmi.valid_pair=qm.nmi.valid_pair+1
  if busy then qm.nmi.busy_valid_pair=qm.nmi.busy_valid_pair+1 end
 end
 qm.nmi.maximum_depth=math.max(qm.nmi.maximum_depth,#footerNMIs)
end),emu.callbackType.exec,0xe33c)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)~=127 then return end
 local n=footerNMIs[#footerNMIs]
 assert(n,'Observed NMI return without entry')
 for bank=2,3 do
  if n.valid[bank]and footerHeader(bank)~=n.headers[bank]then
   qm.nmi_header_changes=qm.nmi_header_changes+1
   footerViolation('NMI changed valid header',bank,0x1fe0,0,footerPrefix(bank))
  end
 end
 table.remove(footerNMIs)
end),emu.callbackType.exec,0xe40f)
emu.addMemoryCallback(guarded(function(pc)
 if bankAt(pc)==126 and r(0x771)==1 and r(0x773)==3 then footerSeen()end
end),emu.callbackType.exec,0x82d9)
emu.addMemoryCallback(guarded(function(at,value)
 if value<8 then
  local key=string.format('%04x:%d:%s',at,value,footerPhase())
  qm.music_RAM_maps[key]=(qm.music_RAM_maps[key]or 0)+1
 end
end),emu.callbackType.write,0x5113,0x5117)
'''.replace('KEYS', keys)


def controller(raw, row, room=0x25):
    import trace_gb_audio_1214 as T
    with patch.object(T.Q, 'WATCH', watch(raw)):
        return T.Q.controller(raw, row, room)


def validate(observation):
    q = observation['qm']
    assert q['physical_footer_watch']
    assert q['live_tail_writes'] == q['nmi_header_changes'] == 0
    assert not q['violations'] and q['nmi']['valid_pair'] > 0
    assert q['seen_prefixes']
    return q


def self_test(raw):
    import trace_gb_audio_1214 as T
    lua = T.Q.R.PREV.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(r'''
CB={};P={};CPU={['cpu.pc']=0,['cpu.sp']=224};MEM={}
emu={memType={nesWorkRam=1},cpuType={nes=1},callbackType={write=1,exec=2}}
emu.read=function(a)return P[a]or 0 end
emu.getState=function()return CPU end
emu.addMemoryCallback=function(f,k,a,b,c,m)CB[#CB+1]={f=f,k=k,a=a,b=b or a,m=m}end
guarded=function(f)return f end
r=function(a)return MEM[a]or 0 end
bankAt=function(a)return a>=0xe000 and 127 or a==0x82d9 and 126 or 65 end
fire=function(k,a,v,m)
 CPU['cpu.pc']=a
 for _,q in ipairs(CB)do if q.k==k and q.m==m and q.a<=a and a<=q.b then q.f(a,v)end end
end
''')
    lua.execute(watch(raw))
    lua.globals().HEADER = bytes.fromhex(next(iter(prefixes(raw).values()))['header']).hex()
    lua.execute(r'''
for bank=2,3 do for i=0,15 do P[bank*8192+0x1fe0+i]=tonumber(HEADER:sub(2*i+1,2*i+2),16)end end
MEM[0x139]=255;fire(2,0xe33c);fire(1,0x5116,6);fire(2,0xe40f)
assert(qm.nmi.busy_valid_pair==1 and qm.nmi.valid_pair==1)
assert(qm.live_tail_writes==0 and qm.nmi_header_changes==0)
-- The mutable mailboxes and a different physical bank have no callback.
fire(1,2*8192+0x1fd0,1,1);fire(1,6*8192+0x1fe4,1,1)
assert(qm.live_tail_writes==0)
local ok=pcall(function()fire(1,2*8192+0x1fe4,17,1)end)
assert(not ok and qm.live_tail_writes==1 and #qm.violations==1)
P[2*8192+0x1fe0]=0;fire(1,2*8192+0x1fe4,17,1)
assert(qm.live_tail_writes==1 and qm.scope_writes.foreground==2)
''')
    return dict(passed=True, prefixes=prefixes(raw), physical_banks=[2, 3],
                omitted_tail=[0x1FE4, 0x1FF0], source_SHA256=H(Path(__file__).read_bytes()),
                Lua_syntax_and_observer_callbacks=True, emulator_run=False,
                scope='Observer registration/normal initialized marker checks only; root must execute generated controller and retain actual NMI counts. No timing or native result claimed.')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    raw = Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result = dict(image_SHA256=H(raw), **self_test(raw))
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / 'receipt.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(passed=True, image_SHA256=H(raw), prefixes=len(result['prefixes']))))


if __name__ == '__main__': main()
