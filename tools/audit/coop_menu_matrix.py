"""Run the private menu's assembled input, status and commit routines.

Inject named roster tuples at the cursor boundary. Simulate only the FarCall
transport, not the menu decisions. Controller and music tests stay separate.
"""
from hashlib import sha256
from pathlib import Path
import json
from py65.devices.mpu6502 import MPU
from coop_smb2 import NAMES

PARTNERS = {
    'KIRBY':33,
    'CELESTE MARIO':18,'MADELINE':20,
    'LEONARDO':53,'RAPHAEL':55,'MICHELANGELO':61,'DONATELLO':63,'SUNNY':16,'POPO':29,'NANA':31,
    **{name:209+2*i for i,name in enumerate(NAMES)},
    'FF FIGHTER':145,'FF WHITE MAGE':147,'FF BLACK MAGE':149,'FF THIEF':151,
    'MARIO':0, 'LUIGI':8, 'TOAD':10, 'PEACH':12, 'MARIO THE TANK':14, 'MEGA MAN':1,
    'PROTO MAN':129, 'SAMUS ARAN':135, 'BILL RIZER':131, 'LANCE BEAN':133,
    'LINK':5, 'ZELDA II LINK':7, 'SIMON BELMONT':13, 'PIT':9, 'GB PIT':9,
    'RYGAR':137, 'SCROOGE MCDUCK':21, 'BASS':139, 'RYU HAYABUSA':141,
    'SOPHIA III':143, 'CHIP':3, 'DALE':11,'MIKE JONES':17,'JAY MCCRAY':49,'STEVE HERMANN':81,
}

def check(image, rows, *, pending_status=False):
    assert len(rows)==102 and PARTNERS.keys()<=rows.keys()
    pages={i:image[16+i*8192:16+(i+1)*8192] for i in (109,120,125)}
    cpu=MPU(memory=bytearray(65536))
    m=cpu.memory
    # Slot, raw identity and the alternates that P2 can change with Select.
    saved=(0x7309,0x730b,0x6002,0x730a,0x73dd,0x6c05,0x73f8,0x5eaf,0x73df,*range(0x5fe0,0x5ff0),0x7ffc)
    # Preserve other slots' dormant flags. Only clear the target slot's
    # selector fields and the values we explicitly exercise restoring.
    selectors={slot:set(saved) for slot in range(32)}
    for row in rows.values():
        selectors[row['slot']].update(v['address'] for v in row['checks'])
    def select(row):
        for a in selectors[row['slot']]:m[a]=0
        if row['slot']==15:m[0x730b]={'JAY MCCRAY':32,'STEVE HERMANN':64}.get(row['name'],0)
        m[0x7309],m[0x6002]=row['slot'],row['raw']
        for v in row['checks']:m[v['address']]=v['value']
    def tick(first,second):
        m[0xdc],m[0xdd]=first,second
        m[0xa000:0xc000]=pages[125]
        cpu.pc=0xaa9a
        cpu.stPushWord(0x7fff)
        trace=[]
        for _ in range(420):
            trace.append(hex(cpu.pc))
            assert cpu.pc,(m[0x6002],trace[-25:])
            if cpu.pc==0x8000:
                assert cpu.sp==255
                return
            if cpu.pc==0x15a:
                tag=cpu.a&127
                target=m[0x16c]+256*m[0x16d]
                assert (tag,target) in ((109,0xa880),(120,0xab50))
                m[0xa000:0xc000]=pages[tag]
                cpu.a=m[0x16a]
                cpu.pc=target
                if tag==120:
                    # SAVE_LEAD returns via the resident trampoline.
                    ret=cpu.stPopWord()+1
                    cpu.stPushWord(0x7ffe)
            elif cpu.pc==0x7fff:
                m[0xa000:0xc000]=pages[109]
                cpu.pc=ret
            else:cpu.step()
        raise AssertionError(hex(cpu.pc))

    accepted=locked=0
    duplicates=[]
    selectable={*range(16),*range(18,25)}
    for name,lead in rows.items():
        m[:0x8000]=bytes(0x8000)
        select(lead)
        m[0x7307],m[0x76a]=2,1
        identity=bytes(m[a] for a in saved)
        tick(0,0x90)
        assert m[0x76a]==1 and not m[0x7308],name
        tick(0x80,0x10)
        assert m[0x76a]==2 and not m[0x7308],name
        tick(0,0x10)
        assert m[0x76a]==2 and not m[0x7308],name
        snapshot=m[:0x8000]
        for other,partner in rows.items():
            m[:0x8000]=snapshot
            select(partner)
            m[0x4ae]=0
            tick(0,0)
            ok=other in PARTNERS
            assert m[0x766]==(2 if ok else 130) and m[0x4ae]==12,(name,other,m[0x766])
            assert m[0x4b3]==2 and m[0x4b7:0x4bb]==bytes.fromhex('18142424' if ok else '15180c14')
            tick(0x90,0)
            assert m[0x76a]==2 and not m[0x7308],(name,other)
            tick(0,0x20)
            assert m[0x7308]==(32 if partner['slot'] in selectable else 0),(name,other)
            tick(0,0)
            ready=m[:0x8000]
            for button in (0x10,0x80):
                m[:0x8000]=ready
                if pending_status:
                    # P2 confirms before the previous status packet drains.
                    m[0x4ae]=12
                    m[0x766]=1 if button==16 else 130
                tick(0,button)
                if not ok:
                    assert m[0x76a]==2 and not m[0x7308],(name,other)
                    continue
                assert m[0x76a]==3 and m[0x767]==194 and m[0x768]==PARTNERS[other],(name,other,m[0x768])
                assert m[0x766]==2,(name,other,'partner reserves',m[0x766])
                assert m[0x7308]==button and bytes(m[a] for a in saved)==identity,(name,other)
                if other in ('PIT','GB PIT'):assert m[0x76b]==int(other=='GB PIT')
            accepted+=int(ok)
            if name==other and ok:duplicates.append(name)
            locked+=int(not ok)
    assert accepted==len(rows)*len(PARTNERS) and locked+accepted==len(rows)**2
    assert set(duplicates)==set(PARTNERS)
    return dict(candidate_SHA256=sha256(image).hexdigest(),leads=len(rows),duplicate_picks=duplicates,
                partners=PARTNERS,accepted=accepted,locked=locked,confirmation_inputs=['Start','A'],
                select_enabled_slots=sorted(selectable),
                scope='Injected roster tuples. Assembled menu including controller ownership and P1 identity restore. FarCall transport simulated. No gameplay or audio playback.')

if __name__=='__main__':
    import coop_alias_checks as audit
    import roster_madeline_1226 as roster
    original=audit.N.Lives.T.B.ROM.read_bytes()
    from coop_kirby_flight import install
    current=bytearray(audit.M.compose(audit.K.probe(original)))
    install(current)
    image=Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes').read_bytes()
    assert image==current
    result=check(image,roster.roster(audit.C.source_parent(original)))
    print(result)
    Path('docs/qa/coop-menu-matrix.json').write_text(json.dumps(result,indent=2)+'\n')
