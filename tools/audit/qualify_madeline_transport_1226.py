"""In-memory actor transport/continuation and interrupt qualification.

Uses the real installed SMC and MMC5 mappings. No emulator, ROM/receipt file,
capture, new storage claim or installer. The prospective7FFC/80 carrier is
an input to this fixture; its lifecycle proof belongs to root/names.
"""
from hashlib import sha256
from pathlib import Path
from collections import Counter

import component_madeline_actor_1226 as Actor
import compact_madeline_names_1226 as Names
import component_jukebox_1226 as Juke
import qualify_jukebox_interrupts_1226 as Model
import pack_madeline_music_1226 as Music
import check_celeste_original_api_1212 as Original

H=lambda value:sha256(value).hexdigest()
FLAG=0x7ffc
MASK=128
STOP=0x5b00
HOST_GRAPHICS=0xbcd7
HOST_UI=0xbd25
HOST_COLORS=0xbd10
FIELDS=dict(engine=0x0f,crouch=0x717,state=0x5c02,wall=0x5c05,dash=0x5c08,
    speed=0x46,keys=0x55a,absolute=0x702,moving=0x45,facing=0x53e,
    yspeed=0x8e,water=0x706,jump_time=0x5c0e,ctrl=0x710,timer=0x77e,timer_set=0x70f)

class CPU(Original.CPU):
    """Native CPU plus the supplied audio core's documented illegal opcodes."""
    def step(self):
        m=self.memory;m.clock=self.processorCycles
        m.point=((m.maps[(self.pc-0x8000)//8192]&127)if self.pc>=0x8000 else-1,self.pc)
        assert m[self.pc],('Native BRK',m.point,self.sp)
        return super().step()

def machine(m,pc,*,sp=0xd7,p=0x20,a=0x39,x=0x57,y=0xa3):
    c=CPU(memory=m,pc=pc);c.a,c.x,c.y,c.p,c.sp=a,x,y,p,sp
    return c

def stage(raw):
    """Real staged actor with new audio packet; no carrier allocation claim."""
    assert H(raw)==Actor.PIN
    image=raw
    for planner in(Actor.Art.plan,Actor.Art.compact_graphics_plan):
        records,_=planner(raw);image=Actor.Art.apply(image,records)
    records,names=Names.plan(raw,flag_address=FLAG,flag_mask=MASK)
    image=Names.apply(image,records)
    records,juke=Juke.plan(raw,promoted_aliases=(1,))
    image=Juke.apply(image,records)
    places={r['name']:r['A_half_open']for r in juke['placements']}
    origins=dict(worker=(81,names['conditional_spare_A_half_open'][0]),
        bridge=(98,0xb9b3),gate=(98,0xb9c5),commit=(98,0xb9cf),
        cycle=(98,places['SERVICES'][1]),pose=(98,places['MAIN'][1]),frames=(98,0xbd68))
    records,actor=Actor.plan(raw,image,_donor(),origins=origins,
        flag_address=FLAG,flag_mask=MASK,carrier_evidence={'qualified':False,'fixture_only':True})
    candidate=Actor.Art.apply(image,records)
    reference,donor,*_=Music.C.inputs()
    banks,music,_,_=Music.build(raw,donor,reference,flag_address=FLAG,flag_mask=MASK)
    import component_celeste_trill_1226 as Packet
    image,_=Packet.pack(image,banks);candidate,_=Packet.pack(candidate,banks)
    return image,candidate,dict(actor=actor,music=music,origins=origins)

def _donor():
    return Path("C:/NES/the stash/Celeste Mario's Zap & Dash Deluxe.nes").read_bytes()

def seed(image,*,active=False,mode=0,hero=66,profile=None,cache=0,offset=0,stock=1,boot=None):
    m=Model.Bus(image)
    if boot:
        for bank,values in enumerate(boot,4):m.ram[bank][:]=values
    audio,_=Music.P.decode_candidate(image)
    m.ram[5][:],m.ram[6][:]=audio
    m.ram[4][0x1ff0]=90
    m.maps[1],m.maps[2],m.maps[3]=0xd1,0xe2,0xfd
    values={0x145:0xd1,0x7da1:0xe2,0x6002:0,0x730a:4,FLAG:128 if active else 0,
        0x7307:mode,0x73c9:hero,0x771:0 if mode==8 else 1,0x5ffd:1,0x5ff9:0xce,
        0x5ffa:2,0x75f:2,0x753:1,0x754:0,0x5ffb:32,0x764:0,0x5ffc:0,
        0x5c0b:stock,0x5c1b:cache,0x4ae:offset,0x4af:0,0x571:0x48,
        0x139:255,0x0101:0,0x0102:0,0x07c7:0,0x6e1:1,0x7382:0}
    defaults=dict(engine=8,crouch=0,state=0,wall=0,dash=0,speed=0,keys=0,absolute=0,
        moving=1,facing=1,yspeed=0,water=0,jump_time=0,ctrl=0,timer=1,timer_set=6)
    defaults.update(profile or{})
    values.update((FIELDS[n],v)for n,v in defaults.items())
    for address,value in values.items():m[address]=value
    m.clear();return m

def call(m,pc,*,sp=0xd7,p=0x20,watch=None):
    old_A=m.maps[1],m[0x145]
    c=machine(m,pc,sp=sp,p=p);c.stPushWord(STOP-1)
    result=Model.until(c,(STOP,sp),bound=100000,watch=watch)
    assert(m.maps[1],m[0x145])==old_A,('A mapping not restored',m.maps,m[0x145],old_A)
    assert m.maps[2]==m[0x7da1]
    return c,result

def snapshot(m,c):
    """Foreground rendering outputs, excluding declared SMC dead temporaries."""
    return dict(regs=Model.regs(c),pose=m[0x5c1d],bank=m[0x5c1e],
        pointer=[m[0x6b06],m[0x6b07]],chr=m[0x6b08],
        anim=[m[a]for a in(0x710,0x77e,0x75a,0x5c1f)],
        palette=m[0x5c1b],queue=bytes(m[a]for a in range(0x4ae,0x503)).hex(),
        chr_shadow=bytes(m[a]for a in range(0x147,0x14f)).hex(),
        chr_modes=bytes(m[a]for a in range(0x73e0,0x73ef)).hex(),
        maps=list(m.maps),low=m.low)

PROFILES=(('idle',{}),('walk1',dict(speed=1,absolute=8,ctrl=0)),
    ('walk2',dict(speed=1,absolute=8,ctrl=1)),('walk3',dict(speed=1,absolute=8,ctrl=2)),
    ('walk4',dict(speed=1,absolute=8,ctrl=3)),
    ('advance',dict(speed=1,absolute=8,ctrl=2,timer=0)),
    ('skid',dict(speed=12,absolute=12,moving=2,ctrl=0)),
    ('rise',dict(state=1)),('fall',dict(state=2,ctrl=2)),
    ('wall',dict(state=1,wall=1)),('dash',dict(state=6,dash=5,speed=12)),
    ('climb',dict(state=3,yspeed=1)),('death',dict(engine=11)),('crouch',dict(crouch=1)))
EXPECTED=dict(idle=23,walk1=12,walk2=13,walk3=14,walk4=24,advance=24,
    skid=15,rise=16,fall=20,wall=21,dash=17,climb=21,death=20,crouch=23)

def continuations(base,candidate,*,entry_sps=tuple(range(0xc0,0xf1)),retain_rows=False):
    rows=[];minimum=255
    for sp in entry_sps:
        for facing in(1,2):
            for name,changes in PROFILES:
                changes=dict(changes,facing=facing)
                if name=='skid':changes['moving']=3-facing
                # First compare exact primary public graphics/Ensure/Draw
                # continuations, including the real nested SMC transport.
                old=seed(base,profile=changes);new=seed(candidate,profile=changes)
                a,ar=call(old,HOST_GRAPHICS,sp=sp);b,br=call(new,HOST_GRAPHICS,sp=sp)
                assert snapshot(old,a)==snapshot(new,b),('Primary graphics',name,sp,facing,snapshot(old,a),snapshot(new,b))
                minimum=min(minimum,ar['minimum_SP'],br['minimum_SP'])
                for mode,hero,flag in((0,66,True),(8,1,False),(8,66,True)):
                    m=seed(candidate,active=flag,mode=mode,hero=hero,profile=changes)
                    c,result=call(m,HOST_GRAPHICS,sp=sp)
                    active=hero==1 if mode==8 else flag
                    assert m[0x5c1e]==(0 if active else 2)
                    assert m[0x6b08]==((740 if active else 742)&255)
                    assert m[0x5c1d]in(Actor.POSE_FRAMES if active else range(12,24))
                    if active:assert m[0x5c1d]==EXPECTED[name],('Actual pose state',name,m[0x5c1d],EXPECTED[name])
                    minimum=min(minimum,result['minimum_SP'])
                    rows.append(dict(case=name,SP=sp,face=facing,mode=mode,hero=hero,
                        flag=flag,pose=m[0x5c1d],minimum_SP=result['minimum_SP']))
    palettes=0
    for sp in entry_sps:
        for stock in(0,1):
            hair=2 if stock==0 else 1
            for offset in(0,72,77,78,83):
                for cached in(0,hair,128|hair):
                    old=seed(base,cache=cached,offset=offset,stock=stock)
                    new=seed(candidate,cache=cached,offset=offset,stock=stock)
                    a,ar=call(old,HOST_UI,sp=sp);b,br=call(new,HOST_UI,sp=sp)
                    assert snapshot(old,a)==snapshot(new,b),('Primary UI',sp,stock,offset,cached,snapshot(old,a),snapshot(new,b))
                    palettes+=1;minimum=min(minimum,ar['minimum_SP'],br['minimum_SP'])
            m=seed(candidate,active=True,cache=0,offset=0,stock=stock)
            c,r=call(m,HOST_UI,sp=sp)
            assert m[0x5c1b]==128|hair and m[0x4ae]>0
            packet=bytes(m[a]for a in range(0x4af,0x4af+m[0x4ae]+1))
            assert bytes((0x3f,0x11,3,0x16 if stock else 0x21,0x37,0x21))in packet
            m[0x4ae]=0;m[0x4af]=0
            call(m,HOST_UI,sp=sp)
            assert m[0x4ae]==0,('Same-identity palette cache retry',sp,stock,m[0x4ae])
            m[FLAG]=0
            call(m,HOST_UI,sp=sp)
            assert m[0x5c1b]==hair
            old=seed(base,stock=stock,cache=hair);new=seed(candidate,stock=stock,cache=hair)
            a,ar=call(old,HOST_COLORS,sp=sp);b,br=call(new,HOST_COLORS,sp=sp)
            assert snapshot(old,a)==snapshot(new,b),('Primary area/colors',sp,stock)
            minimum=min(minimum,ar['minimum_SP'],br['minimum_SP'])
    cycle_cases=0
    for sp in entry_sps:
        for variant in(*range(10),10,255):
            for byte in(2,130):
                m=seed(candidate);m.maps[1]=m[0x145]=0xcc
                m[0x730a],m[FLAG]=variant,byte
                c,result=call(m,0xba98,sp=sp)
                flag=byte^(128 if variant==4 else 0)
                expected=4 if variant==4 and flag&128 else Actor.NEXT[variant if variant<10 else 4]
                assert m[0x730a]==expected and m[FLAG]==flag
                assert c.a==expected and c.p&1
                minimum=min(minimum,result['minimum_SP']);cycle_cases+=1
    return dict(passed=True,graphics_cases=len(rows),palette_primary_cases=palettes,
        primary_graphics_comparisons=len(entry_sps)*2*len(PROFILES),
        real_cycle_cases=cycle_cases,actual_area_colors_cases=len(entry_sps)*2,
        entry_SP_sweep=list(entry_sps),minimum_SP=minimum,rows=rows if retain_rows else [],
        pose_profile_names=[name for name,_ in PROFILES],
        actual_SMC=True,actual_CmEnsure=True,actual_CmGraphics_CmDraw=True,actual_CmHostUi=True,
        primary_public_state_exact=True,carrier_qualified=False,
        SP_scope='Exact listed source-call SP values, default every integer C0..F0. Not a fresh native Main SP measurement.')

def vector(seed_cpu,kind):
    """Execute genuine native vector code and verify the interrupted frame."""
    m=seed_cpu.memory.fork()
    c=machine(m,seed_cpu.pc,a=seed_cpu.a,x=seed_cpu.x,y=seed_cpu.y,p=seed_cpu.p,sp=seed_cpu.sp)
    before=Model.regs(c)
    live=bytes(m[a]for a in range(0x101+c.sp,0x200))
    smc=bytes(m[0x15a:0x17b]);maps=tuple(m.maps);low=m.low
    shadows=(m[0x145],m[0x7da1])
    c.nmi()if kind=='NMI'else c.irq()
    audio=Counter()
    def watch(q):
        if q.pc==0xaa23 and q.memory.maps[1]==0x85:audio['SoundEngine']+=1
        if q.pc==0xdb00 and q.memory.maps[2]==6:audio['CelesteHost']+=1
        if q.pc==0xc129 and q.memory.maps[2]==6:audio['CelestePlay']+=1
    result=Model.until(c,(seed_cpu.pc,seed_cpu.sp),bound=300000,watch=watch)
    assert result['steps']>0,('Interrupt did not enter vector',kind,seed_cpu.p)
    assert Model.regs(c)==before,('Interrupt register restoration',kind,before,Model.regs(c))
    assert bytes(m[a]for a in range(0x101+c.sp,0x200))==live
    assert bytes(m[0x15a:0x17b])==smc,('Interrupt SMC restoration',kind,m.point)
    transient=seed_cpu.pc<0x8000 and maps[1]!=shadows[0]
    assert tuple(m.maps[i]for i in(0,2,3))==tuple(maps[i]for i in(0,2,3))
    assert m.maps[1]in((maps[1],shadows[0])if transient else(maps[1],))
    assert m.low==low and(m[0x145],m[0x7da1])==shadows
    return c,dict(result,preexisting_A_mapping_transient=transient,
        A_mapping_completed_early=m.maps[1]!=maps[1],audio_entries=dict(audio))

def _new_point(c,metadata):
    if 0x15a<=c.pc<0x17b:return(-1,c.pc)
    if c.pc<0x8000:return None
    bank=c.memory.maps[(c.pc-0x8000)//8192]&127
    for name,origin in metadata['origins'].items():
        if name=='frames':continue
        size=metadata['actor']['sizes'][name]
        if bank==origin[0]and origin[1]<=c.pc<origin[1]+size:return(bank,c.pc)
    if bank==98 and Actor.Art.GRAPHICS<=c.pc<Actor.Art.GRAPHICS+160:return(bank,c.pc)
    if bank==98 and any(a<=c.pc<b for a,b in((0xb9d8,0xb9db),(0xba60,0xba66),(0xba6d,0xba70),(0xba8a,0xba94))):return(bank,c.pc)
    return None

def instruction_cuts(candidate,metadata,*,entry_sp=0xc0,boot=None):
    """Interrupt reached actor instructions and resume the real foreground."""
    rows=[];covered=set();minimum=255;events=Counter();audio=Counter()
    cases=[('graphics_'+name,HOST_GRAPHICS,dict(profile=values,active=True))for name,values in PROFILES]
    cases += [('graphics_primary',HOST_GRAPHICS,dict(active=False)),
        ('graphics_hero1',HOST_GRAPHICS,dict(mode=8,hero=1,active=False)),
        ('graphics_hero66',HOST_GRAPHICS,dict(mode=8,hero=66,active=True)),
        ('ui_miss',HOST_UI,dict(active=True,cache=0)),
        ('ui_hit',HOST_UI,dict(active=True,cache=129)),
        ('ui_full',HOST_UI,dict(active=True,cache=0,offset=78)),
        ('ui_primary',HOST_UI,dict(active=False,cache=0)),
        ('colors_active',HOST_COLORS,dict(active=True,cache=129)),
        ('cycle_set',0xba98,dict(active=False)),('cycle_clear',0xba98,dict(active=True))]
    for label,entry,options in cases:
        m=seed(candidate,boot=boot,**options)
        if label.startswith('cycle_'):m.maps[1]=m[0x145]=0xcc
        return_A=m.maps[1]
        # A pending area cue exercises the actual initialized audio host on
        # the interrupt, not an unmounted decoder or a fake RTS audio leaf.
        m[0x101]=1;m[0x102]=0;m[0x71d]=0
        cut_outputs=[]
        def watch(c):
            nonlocal minimum
            point=_new_point(c,metadata)
            if point is None:return
            for kind in('IRQ','NMI'):
                key=(point,c.sp,kind)
                if key in covered:continue
                covered.add(key)
                q,intr=vector(c,kind)
                audio.update(intr['audio_entries'])
                events['A_transient_cuts']+=intr['preexisting_A_mapping_transient']
                events['A_completed_early']+=intr['A_mapping_completed_early']
                resumed=Model.until(q,(STOP,entry_sp),bound=100000)
                assert q.memory.maps[1]==return_A and q.memory[0x145]==return_A
                cut_outputs.append((point,kind,snapshot(q.memory,q)))
                minimum=min(minimum,intr['minimum_SP'],resumed['minimum_SP'])
        c,result=call(m,entry,sp=entry_sp,p=0x30,watch=watch)
        expected=snapshot(m,c)
        # IRQ/NMI legitimately clock audio and frame state; the foreground
        # graphics/UI publication itself must still complete exactly.
        for point,kind,got in cut_outputs:
            assert got==expected,('Interrupted foreground continuation',label,point,kind,got,expected)
        rows.append(dict(case=label,cuts=len(cut_outputs),minimum_SP=result['minimum_SP']))
    return dict(passed=True,cuts=len(covered),unique_instruction_points=len({p for p,_,_ in covered}),
        instruction_SP_pairs=len({(p,sp)for p,sp,_ in covered}),
        kinds=dict(Counter(kind for _,_,kind in covered)),minimum_SP=minimum,entry_SP=entry_sp,
        rows=rows,real_vectors=True,actual_audio=True,SMC_live_stack_maps_AXYP_restored=True,
        audio_entries=dict(audio),mapping_transient_counts=dict(events),
        foreground_outputs_exact_after_resume=True,carrier_qualified=False,
        SMC_transient_scope='At a preexisting CurrentBank/physical-A mismatch inside RAM SMC, NMI may complete the intended mapping early. Other mappings/shadows and the resumed foreground publication remain exact.',
        scope='Reached new source instruction cuts with actual vector/AudioUpdate execution on a warm eight-bank model. No physical timing, raster or native run.')

def qualify(raw,*,interrupts=True):
    modules=(Actor,Names,Juke,Music)
    sources={Path(module.__file__).name:H(Path(module.__file__).read_bytes())for module in modules}
    base,candidate,metadata=stage(raw)
    normal=continuations(base,candidate)
    cuts=None
    if interrupts:
        import study_cf_main_hot_lag_1214 as Hot
        boot,bootstrap=Hot.boot_banks(candidate)
        cuts=instruction_cuts(candidate,metadata,boot=boot)
        cuts['bootstrap']=bootstrap
    assert sources=={Path(module.__file__).name:H(Path(module.__file__).read_bytes())for module in modules},'Source changed during qualification'
    return dict(passed=True,source_only=True,Mesen=False,files_written=0,source_bindings=sources,
        qualifier_SHA256=H(Path(__file__).read_bytes()),
        parent_SHA256=H(raw),candidate_SHA256=H(candidate),
        flag_address=FLAG,flag_mask=MASK,carrier_qualified=False,
        continuations=normal,instruction_cuts=cuts)

if __name__=='__main__':
    import json
    raw=Path.home().joinpath('Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    result=qualify(raw)
    result['continuations'].pop('rows',None)
    if result['instruction_cuts']:result['instruction_cuts'].pop('rows',None)
    print(json.dumps(result,separators=(',',':')))
