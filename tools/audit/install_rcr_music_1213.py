"""Deliver the combined River City and Battletoads music candidate."""
import json
from run_rcr_music_1213 import B,H,run as river
from run_battletoads_music_1213 import C,run as toads

def recover(image):
    from check_metroid_reclaim_1213 import W
    frozen=W.Symbols.bundle()['raw']
    out=bytearray(image)
    for bank in (14,15,16,18):
        at=16+bank*8192
        end=at+(8192 if bank in (14,18) else 4096)
        out[at:end]=frozen[at:end]
    return out

def inverse(image,journal,parent=C.PARENT):
    out=recover(image)
    for offset,before in journal:
        before=bytes.fromhex(before)
        out[offset:offset+len(before)]=before
    assert H(out)==parent
    return bytes(out)

def combined(rows):
    assert len(rows)==2
    return dict(menu=rows[0]['menu']+rows[1]['menu'],rooms=rows[0]['rooms']+rows[1]['rooms'])

def main():
    guard=B.check(B.ROM)
    raw=B.ROM.read_bytes()
    image,exports=C.build(raw)
    pin=H(image)
    checks=[json.loads((p/'candidate.json').read_bytes()) for p in (C.River.OUT,C.OUT)]
    assert H(raw)==C.PARENT and all(q['candidate']==pin and not q['installed'] for q in checks)
    q=combined(checks)
    assert H((C.OUT.parent/'metroid-low-1213/receipt.json').read_bytes())=='335e107522e0ead29045c33f34db7e55e1423b6b770a1ee5e76d1e686f5c5139'
    for family in ('rcr','toad'):
        receipt='extra' if family=='toad' else 'component'
        proof=json.loads((C.OUT.parent/f'{family}-music-1213/{receipt}.json').read_bytes())
        script='component_'+('battletoads_extra' if family=='toad' else family)+'_music_1213.py'
        assert proof['passed'] and proof['source_recipe_SHA256']==H((C.ROOT/'tools/audit'/script).read_bytes())
    assert pin=='628ad089935a946cec4f77a37324abff123339550868633cc01c9919da13124b'
    assert H((C.OUT.parent/'metroid-reclaim-1213/receipt.json').read_bytes())=='9df14238ef167b01552fe77e73125f01994ab4be745dd77057954d765f0495e8'
    controls=json.loads((C.OUT.parent/'rcr-controls-1213/comparison.json').read_bytes())
    regression=json.loads((C.OUT/'regression.json').read_bytes())
    assert regression['passed'] and regression['parent']==C.PARENT and regression['candidate']==pin
    assert len(regression['rows'])==52 and not regression['differences']
    assert controls['candidate']==pin and len(controls['rows'])==10
    assert all(not r['old'] and r['apu'] for r in controls['rows'])
    assert len(q['menu'])==56 and len(q['rooms'])==20
    for name in ('ALEX','RYAN','RASH','ZITZ'):
        assert len({r['driver']['hash'] for r in q['rooms'] if r['name']==name})==5
    for check,names,module in zip(checks,(('ALEX','RYAN'),('RASH','ZITZ')),(C.River,C)):
        signatures={}
        for r in check['rooms']:
            d=r['driver']
            assert d['requests'][-1]==module.TRACKS[names.index(r['name'])][r['role']]
            signatures[r['name'],r['role']]=d['hash']
        assert all(signatures[names[0],i]!=signatures[names[1],i] for i in range(5))
        assert len(set(signatures.values()))>=len(set(module.TRACKS[0][:5]+module.TRACKS[1][:5]))
    assert not guard['matching_patch_files']
    journal=[]
    restored=recover(image)
    for bank in range(128):
        at=16+bank*8192
        delta=[i for i in range(at,at+8192) if raw[i]!=restored[i]]
        if not delta:continue
        assert bank in (50,99)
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
        actual=combined([runner(image,exports,True) for runner in (river,toads)])
        assert actual['menu']==q['menu']
        assert actual['rooms']==[r for r in q['rooms'] if r['role']==0]
        assert shared.read_bytes()==B.ROM.read_bytes()==image
        assert script.read_bytes()==idle and B.check(B.ROM)==after
        result=dict(passed=True,parent=H(raw),installed=pin,pre_guard=guard,post_guard=after,
                    controls=controls["rows"],undo=journal,menu=actual['menu'],installed_rooms=actual['rooms'],rooms=q['rooms'])
        (C.OUT/'delivery.json').write_text(json.dumps(result)+'\n')
        print('Installed and verified',pin)
    except BaseException:
        B.ROM.write_bytes(raw)
        shared.write_bytes(raw)
        assert B.check(B.ROM)==guard and script.read_bytes()==idle
        raise

if __name__=='__main__':
    main()
