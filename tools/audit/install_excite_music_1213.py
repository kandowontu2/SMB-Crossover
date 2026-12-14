"""Deliver only a qualified menu and five-room Excitebike candidate."""
import json
from run_excite_music_1213 import B,C,H,run

def verify_chip(image):
    import component_chip_variant_music_1212 as chip
    p=chip.component()
    live=[]
    def match(bank,pc,data):
        start=C.off(bank,pc)
        assert image[start:start+len(data)]==data,(bank,hex(pc))
        live.append([bank,pc,len(data),H(data)])
    match(115,0xa176,p['host']['images']['ENTRY'])
    match(101,0xddc7,p['host']['images']['HOST'])
    for name,key in chip.Old.Chip.SEGMENTS.items():
        if key not in p['core']['images']:continue
        pc=chip.Old.Chip.Core.LAYOUT[name][0]
        match(100 if pc<0xc000 else 101,pc,p['core']['images'][key])
    plan=json.loads((C.ROOT/'reference/new-roster-audio/playlist-plan.json').read_bytes())['chip']
    nsf=(C.ROOT/plan['source']).read_bytes()
    assert H(nsf)==plan['source_sha256']
    match(100,0xa300,nsf[0x180:0x1e80])
    match(101,0xc000,nsf[0x1e80:0x3030])
    return live

def original_streams(image):
    out=bytearray(image)
    docs=C.ROOT/'docs/qa'
    records=json.loads((docs/'music-storage-capacity-next-v2-1204.json').read_bytes())['records']
    packing=json.loads((docs/'kirby-bank-lease-review-1211.json').read_bytes())['packing']
    for r in packing['placements']:
        i=r['id']
        if i in (29,47,44):continue
        old=records[i]
        d=C.off(38,0xc0fc)+i
        start=C.off(image[d],image[d+66]+256*image[d+132])
        a,z=r['new_span']
        # Encoding length is recovered by consuming exactly the source output count.
        before=C.Bias.convert(image[start:start+z-a],old['decoded_bytes'],2,exact=False)[0]
        assert H(before)==old['encoded_SHA256'] and len(before)==z-a
        out[a:z]=before
    return out

def inverse(image,journal,parent=C.PARENT):
    out=original_streams(image)
    for offset,before in journal:
        before=bytes.fromhex(before)
        out[offset:offset+len(before)]=before
    assert H(out)==parent
    return bytes(out)

def main():
    guard=B.check(B.ROM)
    raw=B.ROM.read_bytes()
    image,exports=C.build(raw)
    chip=verify_chip(image)
    pin=H(image)
    q=json.loads((C.OUT/'candidate.json').read_bytes())
    assert H(raw)==C.PARENT and q['candidate']==pin and not q['installed']
    assert pin=='826a467f0a5020c0fe042ab17189c3aa529bec69b72bb43d895ffcee98bc5425'
    assert H((C.OUT.parent/'excite-music-1213/a57.json').read_bytes())=='ba9e0f61f89692d505851b2ebc6382fc0e7eb4b371f9b641d5a2582f3b90eab5'
    controls=json.loads((C.OUT/'controls.json').read_bytes())
    regression=json.loads((C.OUT/'regression.json').read_bytes())
    assert regression['passed'] and regression['parent']==C.PARENT and regression['candidate']==pin
    assert len(regression['rows'])==50 and not regression['differences']
    assert controls['candidate']==pin and len(controls['rooms'])==8
    assert all(not r['driver']['ticks'] for r in controls['rooms'])
    assert len(q['menu'])==14 and len(q['rooms'])==5
    assert len({r['driver']['hash'] for r in q['rooms']})==5
    assert not guard['matching_patch_files']
    journal=[]
    restored=original_streams(image)
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=restored[i]]
        if not delta:continue
        assert bank in (38,47,99,101)
        a=b=delta[0]
        for pos in delta[1:]:
            if pos>b+12:
                journal.append([a,raw[a:b+1].hex()])
                a=pos
            b=pos
        journal.append([a,raw[a:b+1].hex()])
    assert inverse(image,journal,C.PARENT)==raw
    shared=B.SHARED/'candidate.nes'
    script=B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.')
    assert shared.read_bytes()==B.ROM.read_bytes()==raw and B.check(B.ROM)==guard
    try:
        B.ROM.write_bytes(image)
        shared.write_bytes(image)
        after=B.check(B.ROM)
        assert after['ROM_sha256']==pin and not after['matching_patch_files']
        actual=run(image,exports,True)
        assert actual['menu']==q['menu']
        assert actual['rooms']==[r for r in q['rooms'] if r['role']==0]
        assert shared.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes()==idle and B.check(B.ROM)==after
        result=dict(passed=True,parent=H(raw),installed=pin,pre_guard=guard,post_guard=after,chip_live=chip,
                    controls=controls["rooms"],undo=journal,menu=actual['menu'],installed_rooms=actual['rooms'],rooms=q['rooms'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==guard and script.read_bytes()==idle
        raise

if __name__=='__main__':
    main()
