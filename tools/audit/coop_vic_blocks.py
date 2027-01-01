"""Use the shared RAM12 partner impact service on a Vic shot's last tick."""
from unittest.mock import patch
import coop_ship_blocks as prev
from coop_ship_blocks import QA,at,H,assemble,read
from coop_expansion import call

PARENT=prev.CHILD
CHILD='1a7deb7e2f205afc87cc76f08ebe1b0a0fdf78c779192efa2cb7f5c07421a268'

def compose(parent):
    assert H(parent)==PARENT
    out=bytearray(parent)
    start=at(75,0xa670)
    assert parent[start-3:start+35]==bytes.fromhex('4c93a6')+35*b'\xea'
    # A75 is executing while C13 holds the actor pool. The native movement
    # path jumps over this interval. Preserve the slot across the callback.
    code=assemble("""
sta $dd80,x
txa
pha
lda $dd00,x
sta $016a
ldy $dd40,x
"""+call(12,0xb58f,False)+"""
pla
tax
rts
""",0xa670)
    assert len(code)<=35
    out[start:start+len(code)]=code
    hook=at(75,0xa730)
    assert parent[hook:hook+4]==bytes.fromhex('9d80dd60')
    out[hook:hook+3]=bytes.fromhex('4c70a6')
    return bytes(out)


def route(image,prefix='vic-impact'):
    import coop_mini_walk as mini
    observe=mini.observe
    def vic(rom,name,key,transform,**kw):
        def track(t,h):
            t=transform(t,h)
            start=t.index('local function pool()')
            end=t.index('return false',start)
            return t[:start]+"""
local function pool()
 for k=3,11 do
  if emu.read(13*8192+0x1d80+k,emu.memType.nesWorkRam)~=0 then return true end
 end
 """+t[end:]
        return observe(rom,name,key,transform=track,**kw)
    with patch.object(mini,'observe',vic):
        prev.route(image,0,prefix)
    for idx in (1,2,3):
        prev.route(image,idx,prefix)

def build():
    image=compose(prev.build())
    assert H(image)==CHILD
    return image


def verify(image,prefix='vic-impact',expected=CHILD):
    from coop_ship_fraction import SHIPS
    assert H(image)==expected
    result={}
    for idx,name in enumerate(SHIPS):
        item=read(prefix+str(idx))
        assert item['candidate_SHA256']==expected and item['name']==name
        checks=item['checks']
        rows=checks['motion']
        assert all(r[10:13]==[0,0,0] for r in rows)
        assert rows[-1][5:8]==[196,0,196]
        assert rows[-1][13]==46 and rows[-1][15]<136
        hits=[next(r for r in rows if r[k]==35) for k in (5,6,7)]
        assert hits[0][0]<hits[1][0]<hits[2][0]
        result[name]=dict(script=checks['script'],emulator=checks['emulator'],hits=hits,final=rows[-1])
    assert len(result)==4
    return result


def install():
    from coop_expanded_gate import TARGET
    from coop_edn8_pair import PIN
    import coop_ship_clone as clone
    import coop_ship_fraction as base
    from pathlib import Path
    import json
    parent=TARGET.read_bytes()
    image=compose(parent)
    ships=verify(image)
    report=dict(private_only=True,parent_SHA256=PARENT,candidate_SHA256=CHILD,mapper_SHA256=PIN,
        ships=ships,fields=read('ship-blocks-gate')['fields'],
        scope='Mesen 1-1 with Mario leading. Unupgraded shots on three blocks. No hardware or capsule drop validation.',
        paired_cpu=clone.qualify(base.build(),linked=image),point_cases=prev.shot_checks(image))
    assert TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics' and not TARGET.is_symlink()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert TARGET.read_bytes()==parent
    TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    (QA/'coop-vic-blocks-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(H(image),list(ships))
