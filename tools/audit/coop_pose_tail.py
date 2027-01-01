"""Keep the shared partner renderer in A109 through the coin and shot dispatch."""
import coop_survivor_draw as prev
from coop_survivor_draw import H,at,assemble,QA,read
from coop_pose_space import farcall,RESTORE_C

# Pit still has a direct AC55 entry. The shared renderer always loads
# its own count from ($09),Y. Publish the Pit origin in its continuation
# instead of sending an extra copy of the old value through SafecallA.
def compose(parent):
    assert H(parent)==prev.CHILD
    image=bytearray(parent)
    def get(bank,pc,end):
        return parent[at(bank,pc):at(bank,end)]
    def put(bank,pc,end,data):
        assert len(data)==end-pc,(hex(pc),end-pc,len(data))
        image[at(bank,pc):at(bank,end)]=data

    # Native, SMB2 and special Diskarmor draw paths formerly returned
    # to A895 with no work left except another FarCall to A109:A970.
    # They now enter by JMP. The retained-frame path still uses A895.
    for pc,dest in [(0xa892,0xa8a7),(0xaae7,0xaaed),(0xab9f,0xac7e)]:
        assert get(120,pc,pc+3)==assemble(f'jsr ${dest:04x}',pc)
        put(120,pc,pc+1,b'\x4c')
    bridge=assemble('pla\nsta $016a\n'+farcall(0xacb6,109,tail=True),0xac91)
    assert 0xac91+len(bridge)==0xaca4
    put(120,0xac91,0xaca4,bridge)
    continuation=assemble('lda $04\nldy #$18\nsty $04',0xaca4)
    continuation+=get(120,0xaca9,0xacd4)+get(120,0xacd8,0xaceb)
    put(120,0xaca4,0xaceb,continuation.ljust(0x47,b'\xea'))

    # CMP #F0 sets carry for every available slot. Neither palette
    # load nor ORA modifies it. Shorten the jump and keep the original
    # cheap foreign/retained return, moving the Pit gate back one byte.
    from coop_pose_space import common_source
    common=common_source()
    assert get(109,0xac55,0xacb7)==assemble(common,0xac55)
    put(109,0xac55,0xacb6,assemble(common.replace('jmp @paletteReady','bcs @paletteReady'),0xac55))
    assert get(109,0xab95,0xab98)==assemble('jsr $acb7',0xab95)
    put(109,0xab95,0xab98,assemble('jsr $acc1',0xab95))
    front=get(109,0xacb7,0xacc2)
    front+=get(109,0xacc2,0xace9)
    front+=assemble(farcall(0xaca4,120)+RESTORE_C,0xacf3)
    assert front[-7:]==assemble('sta $7da1\nsta $5116\nrts',0xad03)
    assert front[-1:]==get(109,0xad09,0xad0a)
    put(109,0xacc1,0xad09,front[:-1])
    # Restore the original C bank before any pickup or weapon callback.
    put(109,0xacb6,0xacc1,assemble("""
pha
jsr $ac55
pla
jsr $ad03
jmp $a970
""",0xacb6))
    # A step of +13 modulo 24 is -11. The old carry entering
    # the empty/occupied callbacks is overwritten by CPY/CPX.
    assert get(4,0xa040,0xa049)==bytes.fromhex('18690dc9189002e918')
    put(4,0xa040,0xa047,assemble('sec\nsbc #$0b\nbcs $a047\nadc #$18',0xa040))
    put(4,0xa047,0xa058,assemble('beq $a05a\ntay\nldx $06e1,y\nbeq $a052\njsr $a177\ndec $0b\nbpl $a040\nbmi $a077',0xa047))
    put(4,0xa05f,0xa061,assemble('beq $a052',0xa05f))
    # Enter the vertical helper by tail jump. Its old SEC is dead
    # because CMP #E0 overwrites carry before the first consumer.
    assert get(43,0xa8f4,0xa8f7)==assemble('jsr $a9ea',0xa8f4)
    put(43,0xa8f4,0xa8f7,assemble('jmp $a9ea',0xa8f4))
    assert get(43,0xa9ff,0xaa05)==assemble('sec\nrts\nsta $5db9\nrts',0xa9ff)
    put(43,0xa9ff,0xaa02,assemble('jmp $a8f7',0xa9ff))
    put(43,0xaa02,0xaa05,bytes([234])*3)
    put(43,0xa901,0xa905,assemble('sta $5db9\nrts',0xa901))
    put(43,0xa9bb,0xa9be,assemble('jmp $a901',0xa9bb))
    return bytes(image)

def build():
    return compose(prev.build())

def compare(parent,image):
    from check_coop_lives_pair import Bus,MPU,registry,PARTNERS
    from itertools import product
    names=registry(True)
    pairs=[]
    for rom in (parent,image):
        m=Bus(rom)
        m.map(1,171)
        m[0x145]=171
        c=m.cpu=MPU(memory=m)
        pairs.append((m,c))
    speed={}
    count=0
    for name in sorted((*PARTNERS,*names)):
        gains=[]
        for left,(pad,vy,tier,retained,free) in product((0,64),(
                (0,0,0,0,60),(1,0,1,0,24),(65,0,2,0,60),(72,252,0,0,60),
                (8,0,2,0,60),(4,0,0,0,8),(2,1,2,0,2),(0,0,0,0,0),
                (64,0,1,1,60),(3,0,2,0,60))):
            states=[]
            for m,c in pairs:
                m[0x768]=PARTNERS.get(name,35)
                m[0x76b]=names.index(name) if name in names else int(name=='GB PIT')
                m[0x13c],m[0x774],m[0xe],m[0xdd]=retained,1,64,pad
                m[0x5d9c:0x5dbd]=bytes(33)
                m[0x146:0x153]=bytes(13)
                m[0x105],m[0x73e7],m[0x73ee]=0,0,0
                m[0x5d9d:0x5da0]=[112,192,vy]
                m[0x5da2],m[0x5da3],m[0x5daa]=left,12,tier
                m[0x200:0x300]=bytes([80,199,225,112])*64
                m[0x210:0x210+free*4:4]=[248]*free
                m[3:14]=bytes(range(11))
                c.pc,c.sp,c.p,c.a,c.x,c.y=0xa9db,219,32,0,0,0
                c.stPushWord(0x7fff)
                start=c.processorCycles
                for _ in range(12000):
                    if c.pc==0x8000:break
                    assert m[c.pc],(name,hex(c.pc),m.maps)
                    c.step()
                assert c.pc==0x8000 and c.sp==219 and m.maps==[254,171,206,255]
                assert m[0x7da1]==206 and m[0x145]==171
                states.append((bytes(m[0x200:0x300]),bytes(m[0x5d9c:0x5dbd]),
                    bytes(m[0x146:0x153]),m[0x105],m[0x73e7],m[0x73ee],m[0xdd]))
                if m is pairs[0][0]:cost=c.processorCycles-start
                else:gains.append(cost-(c.processorCycles-start))
                m.reads.clear()
                m.writes.clear()
            assert states[0]==states[1],(name,pad,vy,left,retained,free)
            count+=1
        if any(gains):speed[name]=sorted(set(gains))
    return dict(cases=count,cycles_saved=speed)

def opening(image,mode):
    from unittest.mock import patch
    import coop_private_probe as probe
    import coop_mega_probe as mega
    import coop_smb2 as s2
    import coop_fleet
    import json
    path=QA/('coop-postail-'+mode+'.json')
    verify=probe.native.verify_game
    def launch(candidate,**kw):
        assert H(candidate)==H(image)
        kw['receipt_name']=path.name
        return verify(candidate,**kw)
    def install(_,info):
        return image,dict(info,candidate_SHA256=H(image))
    module=s2 if mode in s2.MODES else mega
    key='check_opening' if module is s2 else 'check'
    original=getattr(module,key)
    def check(result,requested,_):
        assert result['candidate_SHA256']==H(image) and requested==mode
        original(result,requested,path.name)
        from coop_fleet_gate import compact
        proof={}
        for name,row in result['rows'].items():
            q=row['receipt']['qm']
            proof[name]=dict(samples=len(q['poses']),poses=[q['poses'][str(n)] for n in (30,50,90,130)],
                             restores=q.get('restores'),pages=q.get('pages') or q.get('classPages'))
        compact(result)
        result['opening']=proof
        path.write_text(json.dumps(result,separators=(',',':'))+'\n')
    route=mega.route
    def observe(*args):
        text=route(*args)
        if mode in ('pit','gbpit'):
            assert text.count('exec,0xacb7)')==1
            text=text.replace('exec,0xacb7)','exec,0xacc1)')
        elif mode in ('bill','lance','samus'):
            # The renderer now tails into coin dispatch in bank 109.
            assert text.count('exec,0xa892)')==1
            text=text.replace('exec,0xa892)','exec,0xa970)').replace(
                'if not previousC or emu.convertAddress(a).address//8192~=120',
                'if not previousC or emu.convertAddress(a).address//8192~=109')
        return text
    with patch.object(coop_fleet,'apply',install),patch.object(probe.native,'verify_game',launch),patch.object(module,key,check),patch.object(mega,'route',observe):
        probe.run(expansion=True,fleet='lift',mega=mode)

CHILD='8ce3750e20badf6d0ca481d41903abdf5b13b807ba212774c68c66dbdaf25e3d'

def qualify():
    import json
    from coop_edn8_pair import PIN
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('sdraw-gate')['candidate_SHA256']
    openings={}
    for mode in ('pit','gbpit','s2peach','bill','samus'):
        r=read('postail-'+mode)
        assert r['candidate_SHA256']==CHILD and r['passed']
        assert set(r['opening'])=={'MARIO','LUIGI'}
        for lead,proof in r['opening'].items():
            assert proof['samples']>=13 and len(proof['poses'])==4
            assert proof['poses'][2][7]<proof['poses'][0][7]
            if mode!='s2peach':assert proof['restores']>120
            else:assert proof['samples']==121
        openings[mode]=list(r['opening'])
    stage=read('postail-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    lag={}
    for pose in ('standing','duck'):
        now=read('rygar-postail-'+pose)
        old=read('rygar-sdraw-'+pose)
        assert now['passed'] and now['candidate_SHA256']==CHILD
        assert old['candidate_SHA256']==H(parent)
        lag[pose]=[r['rows']['LEONARDO']['receipt']['native_lag_NMI'] for r in (old,now)]
        assert lag[pose][1]<lag[pose][0]
    checks=compare(parent,image)
    assert checks['cases']==2040 and all(min(v)>=0 for v in checks['cycles_saved'].values())
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=H(parent),
        mapper_SHA256=PIN,render=checks,vertical=prev.physics(parent,image),
        order=prev.prev.order(parent,image),scripted=prev.scripted(image),openings=openings,
        rygar_lag_before_after=lag,scope='CPU cycles for representative draws. Mesen opening tests with both leads, Rygar throws and Mario/Luigi stage clears. No physical console test.')
    (QA/'coop-postail-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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
