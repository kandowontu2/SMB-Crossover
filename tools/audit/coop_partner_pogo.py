"""Send successful partner cane landings through Scrooge's own pogo handler."""
from unittest.mock import patch
from itertools import product
import coop_partner_pace as previous
import coop_giant_contact as contacts
from coop_giant_contact import assemble,at,H,read,QA
from coop_partner_charge import pair


def source():
    s=contacts.source().replace('lda #$b1\nsta $016c\nlda #$b0','lda #$b7\nsta $016c\nlda #$a8')
    # Both head and resetV have a single caller. Inline them without
    # moving the public AA4D entry or the AC0B continuation.
    s=s.replace('jsr @head',s.split('head:\n')[1].split('short:\nrts')[0].split('lda $5d9e\n')[1]+'short:')
    s=s[:s.index('\nhead:')]+s[s.index('\nfeet:'):]
    s=s.replace('jsr @resetV',s.split('resetV:\n')[1].split('\nrts')[0])
    s=s[:s.index('\nresetV:')]+s[s.index('\nface:'):]
    s=s.replace('contact:\nldx $5dab','.org aa4d\ncontact:\nldx $5dab')
    # Demotions and shell stomps use -4, defeated enemies use -3.
    # Send either through the same flag consumed by PRG120 on that tick.
    # Direct shell kicks and side damage bypass this code.
    s=s.replace('lda #$fd\nsta $5d9f\ntya','tya').replace('sbc #$04\nbcs @award',
        'sbc #$04\nldy #$fd\nbcs @landed')
    return s.replace('ldy #$fc\nsty $5d9f\naward:', '''ldy #$fc
landed:
sty $5d9f
ldy $0768
cpy #$15
bne @award
inc $5da4
award:''')


def compose(parent):
    assert H(parent)==previous.CHILD
    out=bytearray(parent)
    old=assemble(contacts.source(),0xa880)
    new=assemble(source(),0xa880)
    assert len(new)<=len(old)==1156
    p=at(43,0xa880)
    assert new[844:907]==old[844:907]==bytes([234])*63
    for k,v in enumerate(new):
        if 844<=k<907:continue
        if k+0xa880 not in (0xa9d2,0xa9d7):assert parent[p+k]==old[k]
        out[p+k]=v
    return bytes(out)

def build():
    return compose(previous.build())

CHILD='9e9cff978e3a32a093d11a5aeb9d15ce82e7a82db58cef457ae02717ef0da52f'


def collisions(image):
    from py65.devices.mpu6502 import MPU
    from coop_second_guest import POGO
    m=bytearray(65536)
    cpu=MPU(memory=m)
    banks={}
    for b in (43,120):
        p=at(b,0xa000)
        banks[b]=image[p:p+8192]
    assert banks[120][0xceb:].startswith(assemble(POGO,0xaceb))
    def call(b,entry):
        m[0xa000:0xc000]=banks[b]
        cpu.pc,cpu.sp,cpu.p=entry,244,32
        cpu.stPushWord(0x7fff)
        for _ in range(400):
            if cpu.pc==0x8000:break
            cpu.step()
        assert cpu.pc==0x8000 and cpu.sp==244
    count=0
    for slot,enemy,pad,wet,hero,side in product(range(6),(0,6,8,14,10),(0,4,64,68),(0,1),(21,5,209),(False,True)):
        m[:0x800]=bytes(0x800)
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x5d9d:0x5da0]=bytes((96,172,4))
        m[0x768],m[0xdd],m[0x706],m[0x5daa]=hero,pad,wet,2
        m[0x10+slot],m[0x17+slot],m[0xa5+slot]=1,enemy,1
        m[0x76+slot],m[0xbe+slot]=(106,172) if side else (96,184)
        call(43,0xaa4d)
        call(120,0xaceb)
        assert m[0x5da4]==0
        if enemy==10 or side:
            assert m[0x5daa]==1 and m[0x5d9f]==4
        else:
            pogo=hero==21 and pad==68 and not wet
            assert m[0x5d9f]==(250 if pogo else 253 if enemy==8 else 252)
            assert m[0x5daa]==2 and m[0x10d+slot]>0
        count+=1
    return count


def verify(label,lead,sha,velocity):
    data=read('rygar-'+label+'-'+lead.lower().replace(' ','-'))
    assert data['passed'] and data['candidate_SHA256']==sha
    assert lead in data['rows']
    rows=data['trace']
    hit=next(r for r in rows if r[7]==4)
    assert hit[4]==velocity and hit[12]&68==68 and abs(hit[5])<=12
    assert all(r[11]==21 and r[13:]==rows[0][13:] for r in rows)
    assert any(0<r[4]<=6 and r[7]==0 and r[12]&68==68 for r in rows if 0<hit[0]-r[0]<6)
    rise=hit[3]-min(r[3] for r in rows if hit[0]<r[0]<hit[0]+32)
    return dict(update=hit[0],rise=rise,velocity=velocity-256)


def qualify():
    import json
    import coop_contact_checks as checks
    from coop_edn8_pair import PIN
    parent=previous.build()
    image=compose(parent)
    assert H(image)==CHILD and H(parent)==read('pace-gate')['candidate_SHA256']
    original=verify('pre-pogo','MARIO',previous.CHILD,252)
    cases={lead:verify('pogo',lead,CHILD,250) for lead in ('MARIO','LUIGI','SCROOGE MCDUCK')}
    assert original['update']==cases['MARIO']['update']
    assert min(v['rise'] for v in cases.values())>original['rise']
    for pose in ('standing','duck'):
        row=read('rygar-pogo-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        assert row['trace']==read('rygar-pace-'+pose)['trace']
        assert row['rows']['LEONARDO']['receipt']['native_lag_NMI']<=7
    stage=read('pogo-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in ('MARIO','LUIGI'):
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    report=dict(candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        private_only=True,prior=original,openings=cases,stomp_matrix=collisions(image),
        combat=checks.check(image,contact_pc=0xaa4d,contact_only=True),
        boundaries=contacts.boundaries(image),timers=contacts.star.timers(image),
        movement=contacts.star.compare(parent,image),
        scope='P2 Scrooge Down+B on successful stomps. No new enemy eligibility or block interaction. No physical hardware test.')
    (QA/'coop-pogo-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    return image


def install():
    from pathlib import Path
    from coop_edn8_pair import PIN
    from coop_expanded_gate import TARGET
    image=qualify()
    assert H(TARGET.with_suffix('.rbf').read_bytes())==PIN
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (previous.CHILD,CHILD)
    if TARGET.read_bytes()!=image:
        TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    print(TARGET,H(image))

def play(image,lead='MARIO',gap=72,*,label='pogo',bounce=True):
    original=pair.route
    def route(text):
        text=original(text)
        a=text.index(' for i=1,12 do')
        b=text.index(' qm.pair_selection=',a)
        text=text[:a]+"""
 if r(0x7309)==0 then edge(4) end
 assert(r(0x7309)==8 and r(0x6002)==12 and r(0x73df)==0)
"""+text[b:]
        text=text.replace('right=p==1,up=p==8','right=p==1,up=p==8,down=p==4')
        a=text.index(' emu.setInput({b=n>=35')
        b=text.index('end),emu.eventType.inputPolled)',a)
        text=text[:a]+"""
 local x=r(0x5d9d)+r(0x71d)*256+r(0x71f)
 local px=r(0x75)+r(0x5c)*256
 local dist,st,ey=999,255,255
 for k=0,4 do
  if r(16+k)==1 and r(23+k)==6 then
   local d=r(0x76+k)+256*r(0x5d+k)-x
   if math.abs(d)<math.abs(dist) then dist,st,ey=d,r(31+k),r(0xbe+k) end
  end
 end
 if not qm.jumpAt and dist<GAP and dist>0 then qm.jumpAt=n end
 local dt=n-(qm.jumpAt or 999)
 local pogo=BOUNCE and dt>=23 and dt<74
 emu.setInput({right=n>14 and px<130},0,0)
 emu.setInput({right=n>26 and dt<54 and dist>1,a=dt>=0 and dt<12,down=pogo,b=pogo},1,1)
 if n>=30 and qm.last~=n and (n%10==0 or dt>=0 and dt<95) then
  qm.last=n
  qm.test=qm.test or {}
  table.insert(qm.test,{n,dt,x,r(0x5d9e),r(0x5d9f),dist,ey,st,r(0x5da4),r(0x5dab),r(0x5daa),r(0x768),r(0xdd),r(0x766),r(0x75b)})
 end
 """.replace('GAP',str(gap)).replace('BOUNCE',str(bounce).lower())+text[b:]
        if lead=='SCROOGE MCDUCK':
            text=text.replace('px<130','px<170')
        return text.replace('>=186','>=355').replace('#audio.frames<=192','#audio.frames<=450')
    key=label+'-'+lead.lower().replace(' ','-')
    with patch.object(pair,'route',route):
        pair.native(lambda:image,lead,key)
    t=read('rygar-'+key)['trace']
    print([(n,dt,x,y,v,d,ey,st) for n,dt,x,y,v,d,ey,st,*_ in t if dt%5==0 or 44<=dt<=55],flush=True)
