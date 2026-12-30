"""Publish Kamikaze's actual small body page without changing Giant's fallback."""
from hashlib import sha256
from pathlib import Path
import coop_partner_pages as prior
from coop_partner_pages import H,read,runs,QA,CHR,PAGES
from coop_giant_mixed import at

NAME='KAMIKAZE MARIO'


def compose(parent):
    assert H(parent)==prior.CHILD
    out=bytearray(parent)
    prefix=CHR+PAGES[0]*1024
    records=CHR+PAGES[1]*1024+470
    assert parent[prefix+646:prefix+656]==bytes.fromhex('81d6a50004080c101000')
    assert parent[records:records+20]==bytes.fromhex('120102001201060412010a0812010e0c12011614')
    # The Giant static pointer and Kamikaze's animated base both target A5D6.
    # Relocate only Giant's copy to the end of its own seventh page.
    meta=CHR+212*1024
    src=prior.previous.base.SOURCE.replace('bcc @stock\nlda $075f','bcc @stock\njsr @sweep\nlda $075f')+prior.previous.SWEEP
    code=prior.previous.assemble(src,0xb940)
    assert len(code)<=700 and parent[meta+320:meta+1024]==code.ljust(704,b'\xff')
    out[meta+1020:meta+1024]=parent[records:records+4]
    lo,hi=prefix+326+23,prefix+381+23
    assert (parent[lo],parent[hi])==(0xd6,0x25)
    out[lo],out[hi]=0xfc,0x3b
    for p in range(records,records+20,4):
        out[p:p+2]=bytes((698&255,129))
    tag=at(84,0xbeec)+4
    scene=Path('tools/reference/mega_giant_mario_selection_1110.s').read_bytes()
    body=parent[CHR+214*1024:CHR+215*1024]
    def signature(data):
        return sha256(data[meta:meta+1024]+body[:512]+bytes([255])*128+body[640:]+scene).digest()[:8]
    assert parent[tag:tag+8]==signature(parent)
    out[tag:tag+8]=signature(out)
    return bytes(out)


def build():
    return candidate(prior.build())


def native(image):
    def track(text,marker):
        return prior.banks(text,marker).replace(marker,marker+"""
   local slots=0
   local face=r(0x5da2)&64
   local baseTile=-1
   for j=0x210,0x2fc,4 do
    local t=r(j+1)
    if r(j)<224 and t&193==193 then
     local col=(t>>1)&1
     assert(r(j+2)==1+face and r(j)==r(0x5d9e))
     assert(r(j+3)==r(0x5d9d)+8*(col~(face>>6)))
     assert(baseTile==-1 or baseTile==t&60)
     baseTile=t&60
     slots=slots|(1<<col)
    end
   end
   assert(slots==3)
""").replace('r(0x73e7),r(0x14e)','r(0x73e7),r(0x14e),baseTile,face')
    for same in (True,False):
        tag='skin-'+('double' if same else 'mario')
        runs.mini.observe(image,NAME,tag,mirror=same,transform=track,expected_pages=[698])
        print(read(tag)['checks']['motion'][:4],flush=True)


from unittest.mock import patch
from contextlib import contextmanager
import coop_full_selector as selector
import coop_selector_compact as compact
import coop_expanded_checks as checks


@contextmanager
def extended():
    spans=selector.RUNS[:-1]+((0x73dd,4),)
    fields=tuple(a+i for a,n in spans for i in range(n))+selector.SINGLE
    assert len(set(fields))==len(fields)==32
    with patch.object(selector,'RUNS',spans),patch.object(selector,'SAVED',fields):
        yield


def code(rows,names,start):
    src=compact.source(rows,names)
    # Keep the resolved row in Y across status without borrowing B81F.
    # Input edge processing leaves Y intact through the final table lookup.
    assert src.count('sty $b81f')==src.count('ldy $b81f')==1
    src=src.replace('sty $b81f\njsr @status','tya\npha\njsr @status\npla\ntay').replace('ldy $b81f\n','')
    return bytes(selector.assemble(src,start))


def isolate(image,rows,meta):
    start=meta['menu']
    old=compact.code(rows,meta['names'],start)
    with extended():
        new=code(rows,meta['names'],start)
    assert start+len(old)==0xafdf and len(new)<=len(old)
    pos=CHR+PAGES[3]*1024+start-0xac00
    assert image[pos:pos+len(old)]==old
    return image[:pos]+new.ljust(len(old),b'\xea')+image[pos+len(old):]


def candidate(parent):
    _,_,_,rows,_,meta=checks.assemble()
    return isolate(compose(parent),rows,meta)

CHILD='b80b81f9cfc0d09814916e9e535e55a26818ed79477e9263784cdc2e2de6f733'


def matrix(image):
    _,src,_,rows,_,meta=checks.assemble()
    with extended(),patch.object(selector,'code',code):
        profiles=selector.snapshots(src,rows)
        # Supply different marker values even when two menu variants have
        # the same graphics mode, exposing any leaked high bits on commit.
        slot=selector.SAVED.index(0x73e0)
        for j,(name,data) in enumerate(profiles.items()):
            profiles[name]=data[:slot]+bytes([128+j])+data[slot+1:]
        report=selector.matrix(rows,profiles,meta['names'],meta['menu'])
        report['gateway']=checks.check_menu(image,rows,profiles,meta['names'])
    return report


def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prior.build()
    image=candidate(parent)
    assert H(image)==CHILD and H(parent)==read('banks-gate')['candidate_SHA256']
    menu=matrix(image)
    assert menu['pairs']==10404 and menu['duplicates']==102 and menu['saved_bytes']==32
    draw=prior.render_checks(parent,image,skin=True)
    assert draw==5940
    mount=checks.check_mount(image,extra_page=212)
    assert prior.previous.base.check_draw(image)[0]==1920
    before=read('actual-kamikaze-mario')
    assert before['candidate_SHA256']==prior.CHILD
    assert before['checks']['motion'][0][1]=='698,18,132,18,128,18'
    pairs={}
    for slug,lead,partner in [('double',698,698),('mario',14,698),('sonic',14,224),('super-sonic',14,226)]:
        data=read('skin-'+slug)
        assert data['candidate_SHA256']==CHILD
        q=data['checks']
        assert q['bodyChecks']>=100 and q['cookie']==165 and q['readback']==6144
        rows=[list(map(int,r[1].split(','))) for r in q['motion']]
        assert rows and all(r[:2]==[lead,partner] for r in rows)
        if partner==698:
            assert {r[6] for r in rows}=={0,4,8,12,20}
            assert {r[7] for r in rows}=={0,64}
        pairs[slug]=dict(lead=lead,partner=partner,redraws=q['bodyChecks'])
    for slug in ('mario','mega-giant-mario'):
        data=read('skin-giant-'+slug)
        assert data['candidate_SHA256']==CHILD
        q=data['checks']
        assert q['bodyChecks']==len(q['motion'])>=70
        assert all(r[2] and r[3] and r[6]>=3 for r in q['motion'])
    for pose in ('standing','duck'):
        row=read('rygar-skin-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-banks-'+pose)['trace']
    stage=read('skin-stage')
    assert stage['candidate_SHA256']==CHILD and stage['passed']
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    result=dict(candidate_SHA256=CHILD,parent_SHA256=prior.CHILD,mapper_SHA256=PIN,
        private_only=True,menu=menu,mount=mount,draw_cases=draw,giant_cases=1920,
        physical_pages=pairs,scope='P1 graphics mode saved at selection. Kamikaze small poses. Giant fallback moved to RAM12 BBFC..BBFF. Simulation for full menu, sampled Mesen runs, no hardware test.')
    (QA/'coop-skin-gate.json').write_text(json.dumps(result,indent=2)+'\n')
    return image


def install():
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (prior.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
