"""Keep Mini's P2 collision height small at every power level."""
import coop_giant_native_sweep as prev
from coop_giant_native_sweep import H,QA,at,read,assemble
from coop_expansion import CHR,PAGES

def compose(parent):
    assert H(parent)==prev.CHILD
    # The shared shot launcher now samples B before testing fire power
    # for both guests. Kamikaze no longer needs to preload the B latch.
    # Leave its original land and water dispatch at A7C4 untouched.
    start=CHR+PAGES[1]*1024+0x3ad
    old=bytes.fromhex('e017f036e014f0034cb9c4adaa5dc902f005a9408db65d')
    assert parent[start:start+len(old)]==old
    new=assemble("""
cpx #$17
beq $a7e7
cpx #$14
beq $a7c4
cpx #$1b
bne @shared
lda #$00
sta $5dbc
shared:
jmp $c4b9
""",0xa7ad)
    assert len(new)<=len(old)
    return parent[:start]+new.ljust(len(old),b'\xea')+parent[start+len(old):]

def build():
    return compose(prev.build())

CHILD='edac78348d3817dd6da920c1d9f15eb8f3445d3b21cbb0f229f05e34644cf6b8'

def qualify():
    import json
    from coop_edn8_pair import PIN
    from coop_guest_growth import adjacent
    from coop_costume_fire import transitions
    image=build()
    assert H(image)==CHILD and read('sweep-gate')['candidate_SHA256']==prev.CHILD
    for tag,rom in [('stock',image),('height',adjacent(image))]:
        rec=read('progress-mini-'+tag)
        assert rec['candidate_SHA256']==H(rom)
        rows=rec['checks']['motion']
        assert all(r[4]==0 for r in rows)
        assert any(r[0]==650 and r[1:4]==[368,160,1] for r in rows)
        if tag=='stock':
            assert rows[-1][3]==1 and not any(r[12] or r[13] for r in rows)
        else:
            assert any(r[3]==2 and r[12] and r[13] for r in rows)
            assert rows[-1][12:14]==[0,0]
    count=transitions(image)
    assert count==1296
    report=dict(candidate_SHA256=CHILD,parent_SHA256=prev.CHILD,mapper_SHA256=PIN,
                private_only=True,kamikaze_frames=count,
                scope='P2 Mini mushroom and ceiling on stock 1-1. Flower and two shots on test-only adjacent item block.',fixture_SHA256=H(adjacent(image)))
    (QA/'coop-miniheight-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image

def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (prev.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
