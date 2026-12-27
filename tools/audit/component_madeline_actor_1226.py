"""Pure Madeline identity/render source component; no installer or files.

All origins are root-supplied scoped children. Physics stays literal. The
worker uses an immutable copied mapper, never an A98 data read through A81.
Source art comes only from the user's supplied original cartridge.
"""
from hashlib import sha256
import component_madeline_art_1226 as Art
import plan_celeste_dmc_entry_1225 as Asm

PIN = Art.PIN
H = lambda data: sha256(data).hexdigest()
NEXT = (1, 5, 3, 4, 7, 6, 2, 0, 9, 0)
POSE_FRAMES = {12:'walk1',13:'walk2',14:'walk3',15:'skid',16:'rise',17:'dash',20:'fall',21:'wall',23:'idle',24:'walk4'}
REQUIRED = ('worker','bridge','gate','commit','cycle','pose','frames')
WORKER = '''
Entry:
 bcc Pose
 cmp #2
 beq Commit
 bcc Low
 jmp Palette
Low:
 cmp #1
 beq Encoded
Extent:
 jsr Active
 beq Three
 lda #4
 rts
Three:
 lda #3
 rts
Active:
 lda $7307
 cmp #8
 beq Browser
 lda $5fe5
 and #$80
 rts
Browser:
 lda $73c9
 cmp #1
 bne No
 lda #1
 rts
No:
 lda #0
 rts
Encoded:
 jsr Active
 beq Hair
 tya
 ora #$80
 rts
Hair:
 tya
 rts
Commit:
 jsr Encoded
 sta $5c1b
 rts
Palette:
 jsr Active
 beq PrimaryColors
 lda #$37
 sta $04b3,x
 lda #$21
 bne Color3
PrimaryColors:
 lda #$27
 sta $04b3,x
 lda #1
Color3:
 sta $04b4,x
 rts
Pose:
 jsr Active
 bne Madeline
 lda #2
 rts
Madeline:
 cpx #23
 beq Ready
 cpx #22
 beq Fall
 lda $5c08
 bne Dash
 lda $5c02
 cmp #2
 beq Fall
 cmp #3
 beq Wall
 cmp #1
 bne Ground
 lda $5c05
 bne Wall
 ldx #16
 bne Ready
Ground:
 cpx #15
 bne Ready
 lda $0710
 cmp #3
 bne Ready
 ldx #24
 bne Ready
Fall:
 ldx #20
 bne Ready
Wall:
 ldx #21
 bne Ready
Dash:
 ldx #17
Ready:
 stx $5c1d
 lda #0
 rts
'''
CYCLE = '''
 ldx $730a
 cpx #4
 bne Ordinary
 lda $5fe5
 eor #$80
 sta $5fe5
 bpl Ordinary
 lda #4
 clc
 rts
Ordinary:
 lda #$ce
 sta $016c
 lda #$ad
 sta $016d
 lda #$fc
 jmp $015a
'''

def farcall(bank, pc, *, jump=False):
    assert 0 <= bank < 128 and 0xa000 <= pc < 0xc000
    return bytes((0x8d,0x6a,1,0xa9,pc&255,0x8d,0x6c,1,0xa9,pc>>8,0x8d,0x6d,1,0xa9,bank|128,0x4c if jump else 0x20,0x5a,1))

def program(origins,*,flag_address,flag_mask=128):
    """Assemble actual code and report sizes before any placement grant."""
    assert set(origins) == set(REQUIRED)
    assert 0<=flag_address<=65535
    assert flag_mask in(1,2,4,8,16,32,64,128)
    origins = {name:tuple(value) for name,value in origins.items()}
    assert origins['worker'][0] == 81
    assert all(origins[n][0] == 98 for n in REQUIRED if n != 'worker')
    sections = []
    def add(name, blob, kind='code'):
        bank,pc = origins[name]
        assert 0xa000 <= pc < pc+len(blob) <= 0xc000
        sections.append(dict(name=name,bank=bank,PC=pc,bytes=bytes(blob),kind=kind))
    worker_source=WORKER.replace('$5fe5','$%04x'%flag_address).replace('and #$80','and #$%02x'%flag_mask)
    worker,labels = Asm.assemble(worker_source, origins['worker'][1]); add('worker',worker)
    add('bridge',farcall(*origins['worker'],jump=True))
    bridge = origins['bridge'][1]
    gate,_ = Asm.assemble('lda #1\nsec\njsr Bridge\ncmp $5c1b\nrts',origins['gate'][1],dict(Bridge=bridge));add('gate',gate)
    commit,_ = Asm.assemble('lda #2\nsec\njmp Bridge',origins['commit'][1],dict(Bridge=bridge));add('commit',commit)
    cycle_source=CYCLE.replace('$5fe5','$%04x'%flag_address).replace('eor #$80','eor #$%02x'%flag_mask).replace('bpl Ordinary','and #$%02x\n beq Ordinary'%flag_mask)
    cycle,_ = Asm.assemble(cycle_source,origins['cycle'][1]);add('cycle',cycle)
    pose,_ = Asm.assemble('clc\njmp Bridge',origins['pose'][1],dict(Bridge=bridge));add('pose',pose)
    add('frames',bytes(18),'data-placeholder')
    text = Art.COMPACT_GRAPHICS.replace('WalkCount:\n lda #3\nAnimated:', 'WalkCount:\n lda #0\n sec\n jsr $%04x\nAnimated:'%bridge)
    assert text != Art.COMPACT_GRAPHICS
    graphics,glabels = Art.assemble_graphics(text)
    old,_ = Art.assemble_graphics();assert len(graphics)==len(old)+4
    sections.append(dict(name='graphics',bank=98,PC=Art.GRAPHICS,bytes=graphics,kind='code'))
    occupied = set()
    for row in sections:
        cells={(row['bank'],p) for p in range(row['PC'],row['PC']+len(row['bytes']))}
        assert not occupied.intersection(cells),('Overlapping explicit origins',row['name'])
        occupied.update(cells)
    return dict(sections=sections,worker_labels=labels,graphics_labels=glabels,
        sizes={r['name']:len(r['bytes']) for r in sections},origins=origins,flag_address=flag_address,flag_mask=flag_mask,graphics_growth=4,source_only=True,installed=False)

def _record(raw,bank,pc,after,role):
    start=Art.prg(bank,pc);after=bytes(after)
    return dict(offset=start,before=bytes(raw[start:start+len(after)]),after=after,role=role)

def plan(original,composed,donor,*,origins,flag_address,flag_mask=128,carrier_evidence=None):
    """Return exact records after art/graphics/jukebox/names composition.

    Only the chosen worker span is written, never its parent720-byte names
    envelope. Origin grants and interrupt/native checks remain root-owned.
    """
    original,composed,donor=bytes(original),bytes(composed),bytes(donor)
    assert H(original)==PIN and len(original)==len(composed)
    physics=Art.at(original,98,0xb000,Art.GRAPHICS-0xb000)
    assert Art.at(composed,98,0xb000,len(physics))==physics
    assert Art.at(composed,124,0xadce,26)==Art.at(original,124,0xadce,26)
    assert Art.at(original,124,0xadde,10)==bytes(NEXT)
    assert Art.at(composed,76,0xba98,18)==farcall(124,0xadce)
    callers=Art._farcall_leads(original,124,0xadce)
    assert [(r['bank'],r['bank_offset'])for r in callers]==[(76,0x1a9b)]
    assert Art.at(composed,98,0xbdd8,34)==bytes.fromhex('bde0bdaa8e1d5c60')+Art.SMALL_MAP
    assert Art.at(composed,98,Art.SELECT,9)==bytes.fromhex('20d8bdbdbebd8d1e5c')
    assert Art.at(composed,98,0xba60,6)==bytes.fromhex('98cd1b5cf03b')
    assert Art.at(composed,98,0xba6d,3)==bytes.fromhex('8c1b5c')
    assert Art.at(composed,98,0xba8a,10)==bytes.fromhex('a9279db304a9019db404')
    assert Art.at(composed,98,Art.BANKS+12,12)==bytes((2,))*12
    old,_=Art.assemble_graphics()
    assert Art.at(composed,98,Art.GRAPHICS,Art.SELECT-Art.GRAPHICS)==old.ljust(Art.SELECT-Art.GRAPHICS,b'\xea')
    obj=program(origins,flag_address=flag_address,flag_mask=flag_mask)
    obj['carrier_evidence']=carrier_evidence
    worker=next(r for r in obj['sections']if r['name']=='worker')
    assert Art.at(composed,81,worker['PC'],len(worker['bytes']))==b'\xea'*len(worker['bytes']), 'Compose padded names child first'
    placements={}
    for index,name in POSE_FRAMES.items():
        if index==24:placements[name]=(28,30)
        else:
            page,_,record=Art._pose(composed,index,'R')
            assert page==742 and len(record)==9
            placements[name]=tuple(record[1::4])
    data=Art.madeline_data(donor,placements=placements)
    frame_pc=origins['frames'][1]
    frame_blob=data['records']['walk4']['R']+data['records']['walk4']['L']
    records=[]
    for row in obj['sections']:
        blob=frame_blob if row['name']=='frames'else row['bytes']
        records.append(_record(composed,row['bank'],row['PC'],blob,'Madeline actor '+row['name']))
    return _finish_plan(original,composed,records,obj,data,callers,physics)

def _finish_plan(original,composed,records,obj,data,callers,physics):
    origins=obj['origins']
    bridge,gate,commit,pose=(origins[n][1]for n in('bridge','gate','commit','pose'))
    records += [
        _record(composed,76,0xba98,farcall(*origins['cycle']),'Single actual Mario cycle caller'),
        _record(composed,98,Art.SELECT+3,bytes((0x20,pose&255,pose>>8)),'Already-mapped pose/bank worker'),
        _record(composed,98,0xba60,bytes((0x20,gate&255,gate>>8,0xf0,0x3c,0xea)),'Identity-sensitive palette comparison'),
        _record(composed,98,0xba6d,bytes((0x20,commit&255,commit>>8)),'Palette identity cache after queue admission'),
        _record(composed,98,0xba8a,bytes((0x38,0x20,bridge&255,bridge>>8))+b'\xea'*6,'Source colors2/3 with primary exact'),
    ]
    frame_pc=origins['frames'][1]
    for low,high,pointer in((Art.RLO,Art.RHI,frame_pc+0x2000),(Art.LLO,Art.LHI,frame_pc+9+0x2000)):
        records += [_record(composed,98,low+24,bytes((pointer&255,)),'Unused pose24 low'),
                    _record(composed,98,high+24,bytes((pointer>>8,)),'Unused pose24 high')]
    records.append(_record(composed,98,Art.BANKS+24,b'\0','Madeline-only pose24 bank'))
    start=Art.chr_at(740)
    records.append(dict(offset=start,before=composed[start:start+1024],after=data['page'],role='Ten exact reindexed Madeline frames'))
    candidate=Art.apply(composed,records)
    assert Art.apply(candidate,records,True)==composed
    assert Art.at(candidate,98,0xb000,len(physics))==physics
    assert Art.at(candidate,98,0xbdd8,34)==Art.at(original,98,0xbdd8,34)
    return records,dict(source_only=True,installed=False,allocation_granted=False,parent_SHA256=PIN,
        composed_SHA256=H(composed),candidate_SHA256=H(candidate),sizes=obj['sizes'],origins=origins,
        physics_literal=True,primary_mapper_literal=True,actual_cycle_callers=callers,original_cycle_provider_literal=True,
        flag_address=obj['flag_address'],flag_mask=obj['flag_mask'],carrier_evidence=obj['carrier_evidence'],
        primary_chr_page=742,Madeline_chr_page=740,native_art=data['receipt'],pose_frames=POSE_FRAMES,
        primary_palette=[0x16,0x27,1],Madeline_palette=[0x16,0x37,0x21],hair_colors=[0x16,0x21],identity_cache_bit=128,
        admitted_accessor='Initialized Selected0/Variant4 graphics/UI/ensure only; mode8heroes1/66; no arbitrary direct accessor entry.',
        omitted_cycle_argument_store='Old124ADCE never reads incoming A before its table LDA. Actual return consumers receive its produced A.',
        missing_pose_policy={'crouch':'idle','death':'fall','ladder climb':'wall'},
        transport='Nested foreground A98->A81 FarCall leaf, carry discriminator; no new C mapping or RAM.',
        remaining=['Root placement/reader grants','Actual caller and IRQ/NMI qualification','Native rendering/gameplay','Final delivery'])

def _invoke(memory,pc,*,a=0x53,x=0,y=0x67,flags=0x24,old_cycle=False):
    """Logical leaf oracle; FarCall hardware/interrupt behavior is separate."""
    cpu=Asm.MPU(memory=memory,pc=pc)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=a,x,y,flags,253
    memory[0x1fe:0x200]=bytes((0xff,0x7e))
    for _ in range(150):
        if cpu.pc==0x7f00:return cpu
        if old_cycle and cpu.pc==0x015a:
            assert cpu.a==0xfc and memory[0x16c:0x16e]==bytes((0xce,0xad))
            cpu.pc=0xadce
        cpu.step()
    raise AssertionError(('Actor leaf bound',hex(cpu.pc)))

def qualify_logic(original,*,origins,flag_address,flag_mask=128):
    """Finite source leaf ABI/pose/service checks; no placement approval."""
    assert H(original)==PIN
    obj=program(origins,flag_address=flag_address,flag_mask=flag_mask)
    by_name={row['name']:row for row in obj['sections']}
    cycle=by_name['cycle'];cycle_cases=0
    for flags in(0x24,0xff):
        for variant in range(256):
            for byte in range(256):
                memory=bytearray(65536)
                memory[0xadce:0xadce+26]=Art.at(original,124,0xadce,26)
                memory[cycle['PC']:cycle['PC']+len(cycle['bytes'])]=cycle['bytes']
                memory[0x730a],memory[flag_address]=variant,byte
                cpu=_invoke(memory,cycle['PC'],flags=flags,old_cycle=True)
                expected_flag=byte^(flag_mask if variant==4 else 0)
                expected=4 if variant==4 and expected_flag&flag_mask else NEXT[variant if variant<10 else 4]
                assert memory[flag_address]==expected_flag and memory[0x730a]==expected
                assert (cpu.a,cpu.x,cpu.y,cpu.sp)==(expected,variant if variant<10 else 4,0x67,255)
                nz=(0x80 if expected&128 else 0)|(2 if expected==0 else 0)
                projected=(flags&0x4c)|nz|(1 if variant>=10 else 0)
                assert cpu.p&0xcf==projected,('Cycle ABI',variant,byte,flags,cpu.p,projected)
                cycle_cases+=1
    profiles=[(25,0,0,0,0),(23,1,4,1,0),(10,2,4,0,0),(22,1,4,1,0),
              (3,0,0,0,0),(4,1,0,0,0),(3,1,0,1,0),(8,3,0,0,0),(9,3,0,0,1),(4,1,4,0,0)]
    profiles += [(i,0,0,0,i)for i in range(4)]+[(i,2,0,0,i)for i in range(4)]
    worker=by_name['worker'];pose_cases=service_cases=0
    identities=((0,66,0),(0,66,flag_mask),(8,1,0),(8,66,flag_mask))
    for flags in range(256):
        for mode,hero,byte in identities:
            active=hero==1 if mode==8 else bool(byte&flag_mask)
            for raw,state,dash,wall,ctrl in profiles:
                mapped=Art.SMALL_MAP[raw]
                memory=bytearray(65536)
                memory[worker['PC']:worker['PC']+len(worker['bytes'])]=worker['bytes']
                memory[0x7307],memory[0x73c9],memory[flag_address]=mode,hero,byte
                memory[0x5c02],memory[0x5c08],memory[0x5c05],memory[0x710]=state,dash,wall,ctrl
                memory[0x5c1d]=mapped
                cpu=_invoke(memory,worker['PC'],x=mapped,flags=flags&~1)
                expected=mapped
                if active:
                    if mapped==23:expected=23
                    elif mapped==22:expected=20
                    elif dash:expected=17
                    elif state==2:expected=20
                    elif state==3 or state==1 and wall:expected=21
                    elif state==1:expected=16
                    elif mapped==15 and ctrl==3:expected=24
                assert (cpu.a,cpu.x,cpu.y,cpu.sp)==(0 if active else 2,expected,0x67,255)
                assert memory[0x5c1d]==expected
                assert cpu.p&0x4c==flags&0x4c
                pose_cases+=1
            for operation in(0,1,2,0x16,0x21):
                for hair in(1,2):
                    memory=bytearray(65536)
                    memory[worker['PC']:worker['PC']+len(worker['bytes'])]=worker['bytes']
                    memory[0x7307],memory[0x73c9],memory[flag_address]=mode,hero,byte
                    cpu=_invoke(memory,worker['PC'],a=operation,x=7,y=hair,flags=flags|1)
                    encoded=hair|(128 if active else 0)
                    if operation==0:assert cpu.a==(4 if active else 3)
                    elif operation==1:assert cpu.a==encoded and memory[0x5c1b]==0
                    elif operation==2:assert cpu.a==encoded and memory[0x5c1b]==encoded
                    else:
                        assert (memory[0x04ba],memory[0x04bb])==((0x37,0x21)if active else(0x27,1))
                    assert (cpu.x,cpu.y,cpu.sp)==(7,hair,255)
                    assert cpu.p&0x4c==flags&0x4c
                    service_cases+=1
    return dict(passed=True,cycle_cases=cycle_cases,pose_cases=pose_cases,service_cases=service_cases,
        sizes=obj['sizes'],transport_qualified=False,carrier_qualified=False,
        scope='Actual leaf bytes and untouched old cycle provider; all variants/carrier byte values, relevant flags, mapped normal poses and palette services. Synthetic logical FarCall tail only; no native/IRQ or carrier grant.')
