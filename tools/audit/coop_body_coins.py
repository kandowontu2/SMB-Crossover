"""P2 coin reach after draw scratch is no longer available."""
from coop_partner_height import at, H, assemble, MPU
import coop_partner_height as height
import coop_pit_lift as pit

BASE='a138d1ce7e279e1317cfe6f8a53b6bb1888710b91046ff47a802b2304d9e670e'

FIRST="""
jsr $a985
jsr $acb7
lda $0774
beq @ready
rts
ready:
lda $5d9d
clc
adc #$08
adc $071f
ldy $071d
bcc @column
iny
column:
lsr a
lsr a
lsr a
lsr a
tax
tya
lsr a
txa
bcc @save
adc #$cf
save:
sta $09
lda #$03
sta $0a
ldx $5daa
lda $0768
sec
sbc #$12
jmp $ac0b
"""

SECOND="""
; Only IDs 18 and 20 produce 0 or 2 after subtracting 18.
and #$fd
bne @normal
ldx #$00
normal:
lda $5d9e
sec
sbc #$18
cmp #$d0
bcs @skip
and #$f0
row:
tay
lda ($09),y
jsr $9d83
bcs @credit
cpx #$01
bcc @skip
ldx #$00
tya
sbc #$10
bcs @row
rts
credit:
sty $05
lda $0d
pha
jsr $9d2b
pla
sta $0d
skip:
rts
"""


def apply(parent):
    from coop_pair_shots import COINS
    assert H(parent)==BASE
    image=bytearray(parent)
    original=assemble(COINS.replace('jsr $ac55','jsr $acb7'),0xab92)
    for pc, size, source in ((0xab92,58,FIRST),(0xac0b,51,SECOND)):
        pos=at(109,pc)
        assert image[pos:pos+size]==original[pc-0xab92:pc-0xab92+size]
        new=assemble(source,pc)
        assert len(new)<=size
        image[pos:pos+size]=new.ljust(size,b'\xea')
    return bytes(image)


def compose():
    from coop_expanded_checks import assemble as build
    from coop_fleet import apply as ships
    from coop_quick_isolation import apply as isolate
    solo,source,_,rows,expanded,info=build()
    initial,info=isolate(*ships(expanded,info))
    return apply(height.apply(pit.apply(initial))), info, initial, solo, source, rows


def reach(image):
    """Run through the real coin predicate, stopping at credit or return."""
    from itertools import product
    from coop_fleet_gate import menu
    m=bytearray(65536)
    for bank,pc in ((109,0xa000),(126,0x8000)):
        start=at(bank,pc)
        m[pc:pc+8192]=image[start:start+8192]
    cpu=MPU(memory=m)
    assert m[0xab98:0xab9b]==bytes.fromhex('ad7407')
    count=0
    def run(ident,tier,x,y,page,scroll,delta,busy,tile):
        nonlocal count
        m[0x768],m[0x5daa],m[0x5d9d],m[0x5d9e]=ident,tier,x,y
        m[0x71d],m[0x71f],m[0x774]=page,scroll,busy
        m[0x5dbc]=255
        col=(page*256+scroll+x+8)//16
        row=(y+8)//16-2
        target=row-delta
        addr=0x300+(col//16%2)*208+col%16+target*16
        if 0<=target<13:m[addr]=tile
        cpu.pc,cpu.sp,cpu.p=0xab98,238,0x24|(count&1)
        cpu.stPushWord(0x7fff)
        for _ in range(100):
            if cpu.pc in (0x8000,0x9d2b):break
            cpu.step()
        else:raise AssertionError(hex(cpu.pc))
        hit=(not busy and 0<=row<13 and 0<=target<13 and tile in (194,195)
             and (not delta or tier!=0 and ident not in (18,20)))
        assert (cpu.pc==0x9d2b)==hit,(ident,tier,x,y,page,scroll,delta,tile,hit)
        if hit:assert m[9]+256*m[10]+m[5]==addr
        else:assert cpu.sp==238
        assert m[0x5daa]==tier and m[0x5dbc]==255
        if 0<=target<13:m[addr]=0
        count+=1
    for ident,tier,delta,tile in product(set(menu.PARTNERS.values())|{35},range(3),range(2),(194,195,84)):
        run(ident,tier,100,192,0,0,delta,0,tile)
    for ident,x,y,page,scroll,delta,busy in product((0,18,20),(0,8,240),
            (0,23,24,39,40,192,231,232,255),(0,1),(0,7,8,255),range(2),range(2)):
        run(ident,2,x,y,page,scroll,delta,busy,194)
    return count

CHILD='e50b4123c329eadd573bcc3d75a3fa784dc459c2d6d27111ba8a0f83d32444a4'


def qualify():
    import json
    from coop_expanded_gate import read, QA
    from coop_expanded_checks import check_mount, check_menu, menu, E
    from coop_fleet_gate import motion_cases, compact
    from coop_motion_checks import check_bump
    from coop_stage import check as stage
    image,info,initial,solo,source,rows=compose()
    previous=read('quick-gate')
    assert H(initial)==previous['candidate_SHA256']==pit.BASE
    assert H(solo)==previous['installed_solo_SHA256']
    assert H(image)==CHILD and image[10]==11
    assert pit.verify_image(image)==CHILD
    assert height.check(image)==(CHILD,66) and height.interactions(image)==36
    tests=dict(coin_cases=reach(image),block_arguments=check_bump(image),height_cases=66,
               interaction_cases=36,flight_variants=2)
    assert tests['coin_cases']==3438 and tests['block_arguments']==4096
    motion=motion_cases(image,info,initial)
    assert motion['unchanged_other_routes']==1372 and motion['solid_probes']==48
    print(tests,motion,flush=True)
    profiles=menu.snapshots(source,rows)
    matrix=menu.matrix(rows,profiles,info['names'],info['menu'])
    assert matrix==previous['menu'] and matrix['pairs']==10404 and matrix['blocked']==0
    packet=b''.join(image[E.CHR+p*1024:E.CHR+(p+1)*1024] for p in E.PAGES)
    assert H(packet[info['menu']-0xa000:info['draw']-0xa000])==matrix['code_SHA256']
    gateway=check_menu(image,rows,profiles,info['names'])
    assert gateway['matches']==102
    boot=check_mount(image)
    assert boot['verified']==8 and boot['alias_refusals']==8 and boot['fault_refusals']==9
    routes={}
    for partner in ('celeste','madeline','pit','gbpit'):
        key='body-stage-'+partner
        data=compact(read(key))
        assert data['candidate_SHA256']==CHILD and data['passed']
        assert set(data['rows'])=={'MARIO','LUIGI'}
        for lead,row in data['rows'].items():
            r=row['receipt']
            assert r['ROM_SHA256']==CHILD and r['controller_only'] and r['passed']
            assert not r['script_RAM_writes']
            state=r['qm']
            assert state['pole']<state['arrived']<state['finished']
            routes[lead+' + '+partner]=dict(pole=state['pole'],reentry=state['reentry'],
                lives=state['lifeChanges'],restarts=state.get('restarts',[]))
        stage(data,False,'coop-'+key+'.json',partner=partner)
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=H(initial),
        installed_solo_SHA256=H(solo),tests=tests,motion=motion,menu=matrix,
        gateway=gateway,bootstrap=boot,routes=routes,mapper_SHA256=previous['mapper_SHA256'],
        scope='Mesen controller runs to 1-2. CPU checks cover powered collision, coin reach, Pit lift and block arguments. No physical N8 or full-roster gameplay claim.')
    (QA/'coop-body-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def install():
    """Replace only the verified local two-player playtest file."""
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET, read
    report=read('body-gate')
    assert report['private_only'] and report['candidate_SHA256']==CHILD
    assert report['parent_SHA256']==pit.BASE and len(report['routes'])==8
    assert report['menu']['pairs']==10404 and not report['menu']['blocked']
    assert report['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (pit.BASE,CHILD)
    image,_,initial,solo,_,_=compose()
    assert H(initial)==pit.BASE and H(image)==CHILD
    assert H(solo)==report['installed_solo_SHA256']
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))
