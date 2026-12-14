"""Identify the actual foreground and preview music routing on the current ROM."""
import json,sys
import run_quick_host_1213 as Q

B,H=Q.B,Q.H
OUT=Q.C.ROOT/'build/goku-route-1213'
HOOKS='''
local function logG(kind,v)
 if r(0x771)~=1 or r(0x773)~=3 or #gk>=50 then return end
 local pc=emu.getState()['cpu.pc']
 local q=emu.convertAddress(pc)
 gk[#gk+1]=string.format('%s %02X %d:%04X raw%d fm%02X xg%02X rg%02X',kind,v,q and q.address//8192 or -1,pc,r(0x6002),r(0x5fe5),r(0x6f37),r(0x727d))
end
for _,a in ipairs({0xf05d,0x915b,0x99fe,0x916c,0xc4b4,0xc854,0xcbc5,0xdfe8})do
 emu.addMemoryCallback(guarded(function(pc) logG('exec',0) end),emu.callbackType.exec,a)
end
emu.addMemoryCallback(guarded(function(a,v)logG('map'..string.format('%x',a),v)end),emu.callbackType.write,0x5114,0x5117)
'''
def main(dk=False):
    raw=B.ROM.read_bytes()
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and (B.SHARED/'candidate.nes').read_bytes()==raw
    assert not B.check(B.ROM)['matching_patch_files']
    roster=Q.R.PREV.roster(raw)
    rows={}
    try:
        for name in (('DONKEY KONG','DONKEY KONG JR') if dk else ('GOKU','ARTHUR')):
            text=Q.R.Open.controller(raw,roster[name])
            for a,b in [('local function finish(ok,why)','local gk={}\nlocal function finish(ok,why)'),
                        ('audio=audio,phases=phases,','audio=audio,gk=gk,phases=phases,'),
                        ('local function frames(n)',HOOKS+'\nlocal function frames(n)')]:
                if dk:b=b.replace('0xf05d,','0xf0d8,0xf05d,').replace('#gk>=50','#gk>=105')
                text=Q.R.one(text,a,b)
            script.write_text(text,encoding='utf8')
            result=B.Native.run(script,B.ROM,B.SHARED/'capture',H(raw),120,long_no_capture=True)
            obs=result['receipt']
            assert result['passed'] and not result['images'] and not result['outputs_written'],obs.get('reason')
            rows[name]=obs['gk']
            print(name,[r for r in rows[name] if r.startswith('exec')][:9],flush=True)
    finally:script.write_bytes(idle)
    out=Q.C.ROOT/'build/dk-route-1213' if dk else OUT
    out.mkdir(exist_ok=True,parents=True)
    (out/'route.json').write_text(json.dumps(rows,indent=2)+'\n')

if __name__=='__main__':main('--dk' in sys.argv)
