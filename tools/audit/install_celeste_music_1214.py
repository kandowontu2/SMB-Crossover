"""Install the verified candidate and reproduce 1-1 from Downloads."""
from run_celeste_rooms_1214 import R,S,run,build,OUT,json
from component_celeste_dmc_1214 import BASE
from compose_celeste_host_1214 import P
ROM,ROOT,H=S.ROM,S.ROOT,S.H
def recover(image):
    out=bytearray(image)
    for p,start in S.STARTS.items():
        a=S.CHR+p*1024
        out[a+start:a+1024]=bytes(1024-start)
    out[S.EXT:S.EXT+512]=bytes(512)
    pos=S.M.off(125,BASE)
    out[pos:pos+448]=(ROOT/'audio/bass/water-shield.dmc').read_bytes()[0x580:0x740]
    return out
def inverse(image,journal):
    data=recover(image)
    for addr,before in journal:data[addr:addr+len(before)//2]=bytes.fromhex(before)
    assert H(data)==S.PIN
    return bytes(data)
def main():
    raw=ROM.read_bytes()
    assert H(raw)==S.PIN
    image,z=build(raw)
    pin=H(image)
    def proof(name):
        r=json.loads((ROOT/f'docs/qa/{name}-1214.json').read_bytes())
        assert r['candidate']==pin,name
        return r
    assert proof('split-test')['passed']
    assert proof('celeste-gate')['pause']==103
    assert len(proof('celeste-frames')['rows'])==14
    rows=proof('celeste-cues')['rows']
    assert len(rows)==14 and all(not r['driver']['lost'] and not r['driver']['muted'] for r in rows)
    assert sum(r['driver']['samples'] for r in rows)>0
    rooms=proof('celeste-rooms')['rows']
    assert len({r['driver']['hash'] for r in rooms})==5
    regression=proof('celeste-regression')
    assert regression['passed'] and regression['differences']==[] and len(regression['rows'])==66
    journal=[]
    out=recover(image)
    for bank in range(128):
        base=16+bank*8192
        diff=[i for i in range(base,base+8192)if out[i]!=raw[i]]
        if not diff:continue
        assert bank in (5,14,43,63,66,99,109,110,119,120,125,127),bank
        a=b=diff[0]
        for i in diff[1:]:
            if i>b+3:
                journal.append([a,raw[a:b+1].hex()])
                a=i
            b=i
        journal.append([a,raw[a:b+1].hex()])
    assert inverse(image,journal)==raw
    guard=P.B.check(ROM)
    target=P.B.SHARED/'candidate.nes'
    script=P.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and not guard['matching_patch_files']
    assert target.read_bytes()==ROM.read_bytes()==raw
    try:
        ROM.write_bytes(image)
        target.write_bytes(image)
        after=P.B.check(ROM)
        assert after['ROM_sha256']==pin and not after['matching_patch_files']
        actual=run(image,z,installed=True)
        assert actual==rooms[:1] and script.read_bytes()==idle
        assert target.read_bytes()==ROM.read_bytes()==image
        receipt=dict(installed=pin,parent=S.PIN,pre_guard=guard,post_guard=after,undo=journal,
                     installed_rooms=actual,passed=True,scope='Installed 1-1 opening. Candidate area fixtures, music cues and prior menu traces. Adapted DPCM kit.')
        (OUT/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        ROM.write_bytes(raw)
        target.write_bytes(raw)
        assert P.B.check(ROM)==guard
        raise
if __name__=='__main__':main()
