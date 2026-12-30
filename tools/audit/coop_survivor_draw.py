"""Reuse the partner's real renderer when the script moves an exhausted lead."""
import coop_card_fast as prev
from coop_card_fast import H,at,assemble,QA,read

# The live renderer enters A203 with A already saved. Only P1 slot zero
# uses this path. Preserve the original CHR request even for a hidden actor.
SLOT="""
ldy #$00
ldx $06e1
beq $a232
lda $b7cd,x
cpx #$91
bcc @compare
lda $e05e,x
cpx #$e9
bne @compare
lda $6b08
compare:
cmp $0147
beq @visible
sta $0147
inc $0146
visible:
lda $075f
and $0767
bmi $a232
jsr $a3f1
"""
# PRG78 C7DC and C7EA share the two contact tests previously inlined in
# PRG43. Save the native scratch and C mapping, keep the block index X.
# Keep the already mapped C78 until the end of vertical motion. Its
# terrain helpers touch 05..07. Restore these and the original bank
# before contact, rendering or any early return.
PHYSICS="""
lda $05
pha
lda $06
pha
lda $07
pha
jsr $a906
pla
sta $07
pla
sta $06
pla
sta $05
sec
rts
stop:
sta $5db9
rts
tail:
lda $5d9e
cmp #$e0
bcs @end
jmp $a9be
end:
rts
"""
SCRIPT="""
sta $5d9c
bit $075f
bpl @end
ldx $0f
beq @end
sta $5d9f
lda $0587
and #$20
sta $5da2
lda $0571
sta $5d9d
lda $bd
; Reset arrives with carry clear from CMP #8.
adc #$10
sta $5d9e
inc $5da3
lda $dd
pha
lda #$01
sta $dd
jsr $a9db
pla
sta $dd
end:
rts
"""

def compose(parent):
    assert H(parent)==prev.CHILD
    out=bytearray(parent)
    def put(bank,pc,end,body):
        p=at(bank,pc)
        assert len(body)<=end-pc,(hex(pc),len(body),end-pc)
        out[p:p+end-pc]=body.ljust(end-pc,b'\xea')
    put(4,0xa203,0xa232,assemble(SLOT,0xa203))
    start=0xa9ea
    code=assemble(PHYSICS,start)
    # C78:CA29 already returns C set for native movement. All other
    # branches restore the same bank after guest vertical motion.
    put(43,0xa8f2,0xa906,assemble(f"""
bcs @restore
jsr $a9ea
restore:
pla
sta $7da1
sta $5116
jmp ${start+len(code)-11:04x}
""",0xa8f2))
    entry=start+len(code)
    put(43,start,0xaa4d,code+assemble(SCRIPT,entry))
    for pc in (0xa93e,0xa97c,0xa9a8):
        assert pc+2+parent[at(43,pc+1)]==0xa9be
        put(43,pc+1,pc+2,bytes([(0xa974-pc-2)&255]))
    put(43,0xa9bb,0xa9be,assemble(f'jmp ${entry-15:04x}',0xa9bb))
    for pc in (0xa91d,0xa965,0xa996):
        put(43,pc,pc+3,assemble('jsr $c7ea' if pc==0xa996 else 'jsr $c7dc',pc))
    put(43,0xa88f,0xa893,assemble(f'jmp ${entry:04x}',0xa88f))
    return bytes(out)

def build():
    return compose(prev.build())

def terrain(parent,image):
    from itertools import product
    from coop_lead_checks import machine,execute
    cpus=[machine(rom,43,206) for rom in (parent,image)]
    cases=delta=0
    for head,x,y,cam,tile in product((False,True),(0,4,13,14,117,227,240),
            (0,15,16,31,32,33,64,175,192,207,208,224,239,240,255),
            (0,9,247),(0,0xc2,0xc3,0x51,0xff)):
        results=[]
        for k,c in enumerate(cpus):
            m=c.memory
            m[0x5d9d],m[0x5d9e],m[0x5dab]=x,y,64
            m[0x71f],m[0x71d]=cam,1
            m[5:8]=[85,17,42]
            m[0x300:0x4a0]=bytes([tile,0])*208
            c.pc=(0xc7ea if head else 0xc7dc) if k else (0xa9f8 if head else 0xa9ea)
            c.sp,c.x,c.a,c.p=255,31,y,32
            c.stPushWord(0x7fff)
            cycles=execute(c)['cycles']
            assert m[0x7da1]==m.maps[2]==206
            # Callers consume Z and, only on a solid ceiling, A and X.
            results.append((c.p&2,None if c.p&2 or not head else (c.a,c.x)))
            if k:delta=max(delta,cycles-first)
            else:first=cycles
            m.writes.clear()
            m.reads.clear()
        assert results[0]==results[1],(head,x,y,cam,tile,results)
        cases+=1
    return dict(cases=cases,max_added_cycles=delta)

def physics(parent,image):
    from itertools import product
    from coop_lead_checks import machine
    cpus=[machine(rom,43,206) for rom in (parent,image)]
    count=worst=0
    for y,vy,phase,tile,swim,big,pad in product(
            (0,16,65,128,192,223),(249,255,0,1,6),range(4),
            (0,0x51,0xc2),(0,1),(0,1),(0,128)):
        states=[]
        for c in cpus:
            m=c.memory
            m[0x5d9c:0x5dbd]=bytes(33)
            m[0x5d9d],m[0x5d9e],m[0x5d9f]=117,y,vy
            m[0x5da3],m[0x5dbc],m[0x706],m[0xdd]=phase,big,swim,pad
            m[5:8]=[77,33,88]
            m[9]=0
            m[0x300:0x4a0]=bytes([tile])*416
            m[0x7da1]=206
            m.map(2,206)
            c.pc,c.sp,c.p=0xa8f2,219,32
            c.stPushWord(0x7ffe)
            c.stPush(147)
            start=c.processorCycles
            for _ in range(800):
                if c.pc in (0x7fff,0xa9be):break
                c.step()
            else:raise AssertionError(hex(c.pc))
            assert m.maps[2]==m[0x7da1]==147 and m[5:8]==[77,33,88]
            states.append((c.pc,c.sp,m[9],m[0x5d9c:0x5da5],m[0x5da8:0x5dbd]))
            m.reads.clear()
            m.writes.clear()
            if c is cpus[0]:base=c.processorCycles-start
            else:worst=max(worst,c.processorCycles-start-base)
        assert states[0]==states[1],(y,vy,phase,tile,swim,big,pad,states)
        count+=1
    return dict(cases=count,max_added_cycles=worst)

def scripted(image):
    from check_coop_lives_pair import Bus,MPU,registry,PARTNERS
    from coop_lead_checks import far,execute
    names=registry(True)
    count=0
    for name in sorted((*PARTNERS,*names)):
        for engine in (2,3,4,5,7):
            m=Bus(image)
            c=m.cpu=MPU(memory=m)
            m[0x768]=PARTNERS.get(name,35)
            m[0x76b]=names.index(name) if name in names else int(name=='GB PIT')
            m[0x767],m[0x75f],m[0x766]=194,255,0
            m[15],m[0x571],m[0xbd],m[0xdd]=engine,116,160,197
            m[0x587]=32 if engine in (2,3) else 0
            m[0x200:0x300]=bytes((248,0,0,0))*64
            m[0x771],m[0x773]=1,3
            far(c,43,0xa880)
            execute(c)
            assert m.maps==[254,239,206,255] and m[0xdd]==197
            assert (m[0x75f],m[0x766],m[15])==(255,0,engine)
            assert (m[0x5d9c],m[0x5d9d],m[0x5d9e])==(0,116,176)
            assert min(m[0x200:0x300:4])<224,(name,engine)
            count+=1
    return count

CHILD='3a37fc7413b77c8eb77da41123d406ae659fc9ac125e7673cd3e077412aa967d'

def qualify():
    import json
    from coop_edn8_pair import PIN
    import coop_survivor_visual as visual
    parent=prev.build()
    image=compose(parent)
    assert H(image)==CHILD
    baseline=visual.inspect(parent,expect_fixed=False)
    current=visual.inspect(image,'sdraw')
    sample={}
    for name,trace in read('sdraw-pole')['trace'].items():
        # Filter the flag-touch sample and blank room setup. PPU OAM
        # may reflect the previous walking update by one pixel.
        rows=[r for r in trace if len(r)==16][1:]
        frames=[]
        for r in rows:
            if r[1] not in (4,5,7) or not r[12]:continue
            halves=sorted(p for p in r[12] if 193<=p[2]<242)
            assert len(halves)==2 and halves[1][0]-halves[0][0]==8
            assert r[7]-r[6]-halves[0][0] in (0,1)
            assert all(p[1]==r[8]+16 for p in halves)
            assert len(r[15])==2 and all(a&32==r[14]&32 for a in r[15])
            frames.append((r[1],halves[0][2],r[14]&32))
        assert len({t for e,t,a in frames if e==7 and not a})>=2
        assert sum(1 for e,t,a in frames if a)>0
        sample[name]=len(frames)
    pipes=read('sdraw-pipe')
    assert pipes['passed'] and pipes['candidate_SHA256']==H(visual.pole.fixture(image,'continue'))
    assert set(pipes['trace'])==set(current)
    for t in pipes['trace'].values():
        assert t[-1][9]==6 and set(range(7))<={r[9] for r in t}
    stage=read('sdraw-stage')
    assert stage['passed'] and stage['candidate_SHA256']==CHILD
    for name in current:
        q=stage['rows'][name]['receipt']['qm']
        assert q['pole']<q['finished'] and q['route'][-1][9]==194
    lag={}
    for pose in ('standing','duck'):
        row=read('rygar-sdraw-'+pose)
        assert row['passed'] and row['candidate_SHA256']==CHILD
        old=read('rygar-fastcard-'+pose)
        lag[pose]=[r['rows']['LEONARDO']['receipt']['native_lag_NMI'] for r in (old,row)]
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=H(parent),mapper_SHA256=PIN,
        previous=baseline,survivor=current,position_and_priority_samples=sample,
        slots=slots(parent,image),terrain=terrain(parent,image),vertical=physics(parent,image),
        scripts=scripted(image),rygar_lag_before_after=lag,
        scope='Mesen brother orders, seeded zero reserves on surface and shortcut, ordinary 1-1 clears and Rygar throws. Hardware OAM samples on surface only. CPU checks require visible sprite entries for 102 P2 choices in five states, not full art, animation or priority parity. No physical console test.')
    (QA/'coop-sdraw-gate.json').write_text(json.dumps(report,indent=2)+'\n')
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

def slots(parent,image):
    from itertools import product
    from coop_lead_checks import machine
    cpus=[machine(rom,4,147) for rom in (parent,image)]
    count=0
    for slot,mode,lives,match in product(range(256),(0,1,2,3,194),(0,255),(False,True)):
        results=[]
        for c in cpus:
            m=c.memory
            m[0x6e1],m[0x767],m[0x75f],m[0x6b08]=slot,mode,lives,45
            tile=m[0x6b08] if slot==233 else m[(0xe05e if slot>=145 else 0xb7cd)+slot]
            m[0x147],m[0x146]=tile if match else tile^255,4
            c.pc,c.sp,c.p=0xa203,215,32
            for _ in range(28):
                if c.pc in (0xa3f1,0xa232):break
                c.step()
            else:raise AssertionError(hex(c.pc))
            results.append((c.pc,c.x,c.y,m[0x146],m[0x147]))
        before,after=results
        assert after[1:]==before[1:] and after[0]==(0xa232 if lives==255 and mode==194 else before[0])
        count+=1
    return count
