"""Private controller-driven MMC5 co-op experiment. Never install this overlay."""
from hashlib import sha256
from unittest.mock import patch
import json
from pathlib import Path
import qualify_deferred_music_native_1226 as native

def check_transitions(image):
    """Stop just before P2 physics or at the return to the native renderer."""
    from py65.devices.mpu6502 import MPU
    base=16+43*8192
    code=image[base+0x880:base+0xe36]
    step=0xa880+code.index(bytes.fromhex('ad 9d 5d 18 6d a1 5d'))
    for state in range(13):
        for form in range(3):
            cpu=MPU()
            m=cpu.memory
            m[0xa880:0xae36]=code
            m[0x15a]=0x60
            m[0x767]=m[0x5d9c]=0xc2
            m[15],m[0x5d9d],m[0x5d9e],m[0x5daa]=state,96,112,form
            cpu.pc=0xa880
            cpu.stPushWord(0x7fff)
            for _ in range(256):
                if cpu.pc in (step,0x8000):break
                cpu.step()
            if state in (6,8,9,10,11,12):
                assert cpu.pc==step and m[0x5d9c:0x5d9f]==[194,96,112] and m[0x5daa]==form
            else:
                assert cpu.pc==0x8000 and m[0x5d9c]==0
                m[15]=8
                m[0x571],m[0xbd]=40,48
                m[0x5dac]=4
                cpu.pc=0xa880
                cpu.stPushWord(0x7fff)
                for _ in range(300):
                    if cpu.pc==step:break
                    cpu.step()
                assert cpu.pc==step and m[0x5d9c:0x5d9f]==[194,64,64]
                assert m[0x5daa]==form and m[0x5dac]==0
    return 39

def check_rejoin(image):
    """Cover wrapped lead heights and all partner sizes at camera catch-up."""
    from py65.devices.mpu6502 import MPU
    cpu=MPU()
    m=cpu.memory
    start=16+43*8192
    code=image[start:start+8192]
    m[0xa000:0xc000]=code
    entry=0xa000+code.index(bytes.fromhex('ae71058e9d5da5bd'))
    for form in range(3):
        for y in range(256):
            m[0x571],m[0xbd],m[0x5daa]=96,y,form
            m[0x5d9f],m[0x5db9]=251,60
            cpu.pc=entry
            cpu.stPushWord(0x7fff)
            for _ in range(20):
                cpu.step()
                if cpu.pc==0x8000:break
            assert cpu.pc==0x8000 and cpu.sp==255
            assert m[0x5d9d:0x5da0]==[96,max(16,(y+16)&255),0]
            assert m[0x5daa]==form and m[0x5db9]==0
    return 768

def check_swimming(image):
    """Exercise P2 through the renderer handoff in a synthetic empty room."""
    from py65.devices.mpu6502 import MPU
    base=16+43*8192
    cases=0
    from coop_menu_matrix import PARTNERS
    for partner in sorted(set(PARTNERS.values())):
        for form in range(3):
            for phase in range(4):
                cpu=MPU()
                m=cpu.memory
                m[0xc000:0xe000]=image[16+78*8192:16+79*8192]
                m[0xa880:0xae36]=image[base+0x880:base+0xe36]
                m[15],m[0x768],m[0x706]=8,partner,1
                m[0x5d9c:0x5da0]=[194,96,144,1]
                m[0x5daa],m[0x5da3]=form,phase
                def tick(pad):
                    m[0xdd],m[0xdc]=pad,pad^128
                    cpu.pc=0xa880
                    for _ in range(1200):
                        if cpu.pc==0x15a:break
                        cpu.step()
                    assert cpu.pc==0x15a and m[0xdc]==pad^128
                    return m[0x5d9e]
                assert tick(0)==145
                assert tick(128)<145
                for _ in range(18):tick(128)
                assert m[0x5d9f]==1
                y=tick(0)
                assert tick(128)<y
                for i in range(80):tick((i%2)*128)
                assert m[0x5d9e]==0
                m[0x706]=0
                m[0x5d9e]=144
                m[0x5d9f]=1
                assert tick(0)>144 and tick(128)>145
                cases+=1
    return cases

def run(fire=False,both=False,impact=False,natural=False,guests=False,luigi=False,mega=False,camera=False,stage=False,alt=None,delay=0,shell=False,mirror=False,tour=False,physics=False,partner_scan=False,flight=False,spectator=False,expansion=False,fleet=False,expanded_lead=None):
    if expanded_lead is not None:
        assert fleet=='quick' and expansion and not mirror
        assert expansion in ('DONKEY KONG','VIC VIPER','MEGA GIANT MARIO','MINI MARIO') and not stage
    if fleet:assert expansion
    if stage=='rescue':assert fleet and mirror and expansion is True and not natural
    lead_out=natural in ('lead-continue','lead-watch','lead-scroll')
    if lead_out:assert spectator or expansion
    custom=isinstance(expansion,str)
    fire=fire or impact
    fire=fire or both
    receipt="coop-four-shots.json" if both else "coop-fire-fixture.json" if fire else "coop-private-probe.json"
    if impact:receipt="coop-shot-impact.json"
    if natural:receipt="coop-natural.json"
    if natural=='life':receipt='coop-extra-life.json'
    if natural=='life-p1':receipt='coop-extra-life-p1.json'
    if natural=='rejoin':receipt='coop-rejoin.json'
    if natural=='lead-loss':receipt='coop-lead-loss.json'
    if natural=='wipe':receipt='coop-wipe.json'
    if natural in ('borrow','lead-borrow','continue'):receipt='coop-'+natural+'.json'
    if shell:receipt="coop-shell-native.json"
    if shell=='spiny':receipt="coop-spiny-native.json"
    if guests:receipt="coop-guests-luigi.json" if luigi else "coop-guests.json"
    if guests and guests[0]!='MEGA MAN':receipt='coop-expanded-luigi.json' if luigi else 'coop-expanded.json'
    if guests:
        from coop_guests import ROW2,LAND,FOURTH,SPECIAL,VEHICLES
        if guests[0] in VEHICLES:receipt='coop-vehicles-luigi.json' if luigi else 'coop-vehicles.json'
        if guests[0] in SPECIAL:receipt='coop-special-luigi.json' if luigi else 'coop-special.json'
        for i,group in enumerate(FOURTH):
            if guests[0] in group:
                receipt=f"coop-fourth-{i}-{'luigi' if luigi else 'mario'}.json"
        if guests[0] in LAND:receipt='coop-land-luigi.json' if luigi else 'coop-land.json'
        if guests[0]=='GRANT':receipt='coop-cadence.json'
        if guests[0]=='ZELDA II LINK':receipt='coop-mount-luigi.json' if luigi else 'coop-mount.json'
        if guests[0]=='SMB3 MARIO':receipt='coop-smb3-luigi.json' if luigi else 'coop-smb3.json'
        if guests[0] in ROW2:receipt='coop-row2-luigi.json' if luigi else 'coop-row2.json'
        if guests[0]=='ROLL':receipt='coop-roll-luigi.json' if luigi else 'coop-roll.json'
        if guests[0] in ('TOAD','PEACH'):receipt='coop-mushroom-luigi.json' if luigi else 'coop-mushroom.json'
    if tour:
        assert guests and not (luigi or mega or stage or alt or fire)
        receipt='coop-cursor.json'
    if mega:receipt="coop-p2-mega.json"
    from coop_turtles import TURTLES
    from coop_ice import ICE
    from coop_ff import CLASSES
    from coop_smb2 import MODES
    if mega in CLASSES+MODES+TURTLES+ICE:receipt=f'coop-p2-{mega}.json'
    if fire and guests:receipt='coop-vehicles-fire.json' if guests==VEHICLES else 'coop-dkjr-fire.json'
    if mega=='proto':receipt="coop-p2-proto.json"
    if mega=='pit':receipt="coop-p2-pit.json"
    if mega=='rygar':receipt='coop-p2-rygar.json'
    if mega=='gbpit':receipt="coop-p2-gbpit.json"
    if mega=='jspair':
        guests=('JAY MCCRAY','STEVE HERMANN')
        receipt='coop-js-pair.json'
    if mega=='cdpair':
        guests=('CHIP','DALE')
        receipt='coop-cd-pair.json'
    if mega=='pitpair':
        guests=('PIT','GB PIT')
        receipt='coop-pit-pair.json'
    if mega=='kirby':receipt='coop-p2-kirby.json'
    if mega=='kirbypair':
        guests=('KIRBY','META KNIGHT')
        receipt='coop-kirby-pair.json'
    if mega=='samus':receipt="coop-p2-samus.json"
    if mega in ('bill','lance','bass','ryu','sophia','scrooge','chip','dale','mike','jay','steve'):receipt=f"coop-p2-{mega}.json"
    if mega=='contra':
        guests=('BILL RIZER','LANCE BEAN')
        receipt="coop-contra-pair.json"
    if mega=='helmet':receipt="coop-p2-helmet.json"
    if camera:receipt="coop-camera-reverse.json" if camera=="reverse" else "coop-camera.json"
    if camera=='sky':receipt='coop-sky.json'
    if camera=='ships':
        assert guests==VEHICLES
        receipt='coop-camera-ships.json'
    if alt:receipt=f"coop-p2-{alt}.json"
    if stage:receipt="coop-stage-powered.json" if stage=='powered' else "coop-stage.json"
    extra_stage=None
    if stage is True and alt in ('link','z2','simon'):
        import coop_blade_stage as extra_stage
    if stage is True and mega in ('mega','proto'):
        import coop_buster_stage as extra_stage
    if extra_stage:
        receipt=f'coop-stage-{alt or mega}.json'
    elif stage and alt:
        assert stage is True and alt in ('toad','peach','tank','sunny','celeste','madeline')
        receipt=f'coop-stage-{alt}.json'
    elif stage and mega:
        assert stage is True and mega in CLASSES+MODES+TURTLES+ICE+('kirby','pit','gbpit','rygar','bass','ryu','sophia','scrooge','chip','dale','mike','jay','steve','samus','bill','lance')
        receipt=f'coop-stage-{mega}.json'
    twins=mirror and alt in ('celeste','madeline')
    if twins:
        assert not stage
        receipt=f'coop-twins-{alt}.json'
    elif mirror and natural:
        receipt=receipt.replace('.json','-mirror.json')
    elif mirror:
        assert not any((fire,natural,guests,luigi,mega,camera,alt,delay,shell)) and stage in (False,True,'rescue')
        receipt='coop-mirror-stage.json' if stage else 'coop-mirror.json'
        if stage=='rescue':receipt='coop-rescue-stage.json'
    if delay:
        assert guests==('SUNNY',) and luigi and delay in (1,7,19)
        receipt=f'coop-sunny-wait-{delay}.json'
    parent=native.Lives.T.B.ROM.read_bytes()
    import restore_dk_cursor as C
    roster_base=C.source_parent(parent)
    from coop_mario_kernel import probe
    from coop_pair_menu import compose
    image=compose(probe(parent))
    if expansion:
        from coop_expansion import compose as expand
        from coop_kirby_flight import install as inflate
        from roster_madeline_1226 import roster
        assert not any((spectator,fire,shell,stage=='powered',mega=='helmet'))
        if flight:assert flight=='up' and mega in ('kirby','kirbypair') and not stage
        if custom:assert not any((natural,tour,guests,alt,mega,camera,physics)) and stage in (False,True)
        rows=roster(roster_base)
        active=bytearray(image)
        inflate(active)
        image,extended=expand(bytes(active),rows,full=True)
        if fleet:
            from coop_fleet import apply
            image,extended=apply(image,extended)
            if fleet in ('quick','body'):
                from coop_quick_isolation import apply as isolate
                image,extended=isolate(image,extended)
                if fleet=='body':
                    import coop_body_coins as body
                    image=body.apply(body.height.apply(body.pit.apply(image)))
                    assert body.H(image)==body.CHILD
                    extended=dict(extended,parent=body.BASE,candidate_SHA256=body.CHILD)
        if lead_out:
            from coop_rejoin import fixture
            image=fixture(image,'continue')
            receipt='coop-'+natural+('-mirror' if mirror else '')+'.json'
    if spectator:
        assert not (shell or fire or flight or stage=='powered' or mega=='helmet')
        from coop_kirby_flight import install as inflate
        from coop_lead_spectator import install as lead
        active=bytearray(image)
        inflate(active)
        lead(active)
        image=bytes(active)
        if lead_out:
            from coop_rejoin import fixture
            image=fixture(image,'continue')
            receipt='coop-'+natural+('-mirror' if mirror else '')+'.json'
        receipt=receipt.replace('coop-','coop-spectator-',1)
    if natural in ('borrow','lead-borrow','continue'):
        from coop_rejoin import fixture
        image=fixture(image,natural)
    if natural in ('life','life-p1'):
        # Test-only immediate at MushFlowerBlock. Retain native actor setup.
        seed=bytes.fromhex('a9 00 2c a9 02 2c a9 03')
        assert image.count(seed)==1,image.count(seed)
        image=image.replace(seed,b'\xa9\x03'+seed[2:])
    if camera in ('carry','pairlift','rightlift','droplift'):
        from coop_lift_checks import fixture
        image=fixture(image,camera)
        receipt='coop-'+camera+'.json'
    if stage=='coins':
        receipt='coop-coins.json'
        start=bytes.fromhex('50 21 07 81 47 24 57 00 63 01')
        assert image.count(start)==1
        image=image.replace(start,bytes.fromhex('50 21 5a 42 47 a4')+start[6:])
    if camera=='warp':
        receipt='coop-warp.json' if guests==('KIRBY',) else 'coop-warp-ships.json'
        areas=bytes.fromhex('25 29 c0 26 60 28 29 01 27 62')
        assert image.count(areas)==1
        image=image.replace(areas,areas[2:3]+areas[1:])
    if stage=='swim':
        receipt='coop-swim.json'
        areas=bytes.fromhex('25 29 c0 26 60 28 29 01 27 62')
        assert image.count(areas)==1,image.count(areas)
        image=image.replace(areas,areas[7:8]+areas[1:])
    assert check_transitions(image)==39
    if shell:
        import coop_mario_kernel as kernel
        # Change only the opening walker ID. Preserve the entire contact
        # routine and let the engine own movement, kick and revival.
        seed="""ldx #$04
fixture:
lda $10,x
beq @advance
lda $17,x
cmp #$06
bne @advance
lda #$00
sta $17,x
advance:
dex
bpl @fixture
"""
        if shell=='spiny':
            seed=seed.replace('lda #$00','lda #$12')
        # Only the two brothers run this fixture. Borrow the idle Pit reader.
        def replace_reader(rom):
            from coop_pose_space import layout
            offset=16+109*8192+0xcb7
            old=layout()['Pit_front'][2]
            code=kernel.assemble(seed+'rts',0xacb7)
            assert rom[offset:offset+len(old)]==old and len(code)<=len(old)
            return rom[:offset]+code+rom[offset+len(code):]
        image=replace_reader(image)
    if stage=='powered':
        import coop_mario_kernel as kernel
        altered=kernel.SOURCE.replace('reset:\n','reset:\ncmp #$04\nbne @ordinary\nlsr a\nsta $5daa\nordinary:\n',1)
        with patch.object(kernel,'SOURCE',ranged_fixture(alt,mega,altered)):
            image=compose(probe(parent))
    if fire or mega=='helmet':
        image=starting_form(parent,alt,mega,both)
    if physics:
        import coop_land_native
        receipt='coop-physics-walk.json' if physics=='walk' else 'coop-physics-native.json'
    original=native.Lives.controller
    if partner_scan:
        assert guests and not any((fire,mega,luigi,camera,stage,alt,shell,tour,physics))
        receipt='coop-partner-scan.json'
    if flight and not expansion:
        from coop_kirby_flight import install
        active=bytearray(image)
        install(active)
        image=bytes(active)
        if flight=='up':assert mega in ('kirby','kirbypair') and not stage
        receipt=receipt.replace('coop-','coop-'+('up-' if flight=='up' else 'flight-'),1)
    if expansion:
        if flight=='up':receipt=receipt.replace('coop-','coop-up-',1)
        receipt='coop-expanded-pilot.json' if custom else receipt.replace('coop-','coop-all-',1)
        if custom and stage:receipt='coop-all-traverse-'+expansion.lower().replace(' ','-')+'.json'
        if fleet:receipt=receipt.replace('coop-all-', 'coop-fleet-')
        if fleet=='body':
            assert not custom
            receipt=receipt.replace('coop-fleet-', 'coop-body-')
        if fleet=='quick':
            receipt=receipt.replace('coop-fleet-','coop-quick-')
            if custom:receipt='coop-expanded-pilot.json'
    def controller(*args,**kwargs):
        text=original(*args,**kwargs)
        if natural in ('lead-borrow','continue') or lead_out:
            seed="r(0x75f)==2 and r(0x754)==5"
            assert text.count(seed)==1
            text=text.replace(seed,"r(0x75f)==0 and r(0x754)==5")
        p2=8 if args[1]['raw']==0 else 0
        if mirror:p2=args[1]['raw']
        text=text.replace('#qm.stage_Main_costs>=4','#qm.stage_Main_costs>=186')
        # The inherited solo profile ends at 32, 64 or 96 depending on the lead.
        # Only the joint stage observer may finish after capturing the lives card.
        for ticks in (32,64,96):
            text=text.replace(f"if ticks>={ticks} then",f"if ticks>={ticks} and not qm.lives_captured then")
        marker='lifeArmed=true\n press(16);menuDone=true'
        assert marker in text
        text=text.replace(marker,"""pairPad=16
 press(16)
 for n=1,6 do coroutine.yield() end
 assert(r(0x076a)==2 and r(0x7307)==2,'Held P2 start must not confirm')
 pairPad=0
 press(1)
 assert(r(0x7309)==0,'P1 input during P2 selection')
 for cycle=1,12 do
  pairPad=32
  for n=1,4 do coroutine.yield() end
  pairPad=0
  for n=1,12 do coroutine.yield() end
  if r(0x6002)==P2_RAW and r(0x730a)==P2_RAW//8 then break end
 end
 assert(r(0x6002)==P2_RAW,'P2 alternate selection')
 qm.pair_selection={p1=r(0x0767),p2=r(0x6002),variant=r(0x730a)}
 lifeArmed=true
 pairPad=16
 for n=1,4 do coroutine.yield() end
 pairPad=0
 menuDone=true""".replace("P2_RAW",str(p2)))
        text=text+"""
emu.addMemoryCallback(guarded(function(a,v)
 qm.phaseWrites=qm.phaseWrites or {}
 if (v~=0 or #qm.phaseWrites>0) and #qm.phaseWrites<16 then table.insert(qm.phaseWrites,{frame,v,emu.getState()["cpu.pc"]}) end
end),emu.callbackType.write,0x076a)
emu.addMemoryCallback(guarded(function(a,v)
 if a==0x5120 then qm.bank0=v elseif a==0x5127 then qm.bank7=v end
end),emu.callbackType.write,0x5120,0x5127)
emu.addEventCallback(guarded(function()
 if not qm.stage_Main_costs then
  local p=pairPad or (r(0x7307)==0 and pad or 0)
  emu.setInput({start=p==16,select=p==32},1,1)
  return
 end
 local n=#qm.stage_Main_costs
 emu.setInput({right=(n>=50 and n<64) or (n>=120 and n<161),a=n==55 or (n>=142 and n<158)},0,0)
 emu.setInput({right=n>=70 and n<103,a=n>=80 and n<93,left=n>=121 and n<140},1,1)
 if n%10==0 then
  local s=''
  for _,i in ipairs({15,0x75,0xbd,0xdc,0xdd,0x71f,0x5d9c,0x5d9d,0x5d9e,0x5d9f,0x5da0,0x5da1}) do s=s..string.format('%02x ',r(i)) end
  if n>=30 then assert(qm.bank7==(r(0x768)==8 and 132 or 14) and qm.bank0==(r(0x6002)==8 and 132 or 14),"Independent small atlas") end
  qm.phaseNow={r(0x767),r(0x768),r(0x6002),r(0x730a)}
  for i=16,23 do s=s..string.format('%02x',r(512+i)) end
  qm.dual=qm.dual or {};qm.dual[tostring(n)]=s
 end
end),emu.eventType.inputPolled)
"""
        if not any((physics,guests,stage,camera,alt,mega,natural,shell,fire)):
            text=text.replace('right=n>=70 and n<103','right=n>=70 and n<84').replace('left=n>=121 and n<140','left=n>=99 and n<139')
        if physics:text=coop_land_native.route(text,args[1]['name'],physics)
        if custom:
            from coop_expansion_native import route as expanded_route
            text=expanded_route(text,args[1],rows[expansion],extended,stage)
        if mirror and not twins and not custom:
            a=text.index(' for cycle=1,12 do')
            b=text.index(" assert(r(0x6002)==",a)
            text=text[:a]+text[b:]
            text=text.replace("  local s=''\n  for _,i", """  if n==40 or n==130 then
   local pieces={}
   for i=0x200,0x2fc,4 do
    if r(i)>=32 and r(i)<224 then
     table.insert(pieces,{r(i),r(i+1),r(i+2)&3,r(i+3)})
    end
   end
   local colors={}
   for i=0x3f11,0x3f17 do table.insert(colors,emu.read(i,emu.memType.nesPpuDebug)) end
   qm.mirror=qm.mirror or {}
   qm.mirror[tostring(n)]={pieces,colors}
  end
  local s=''
  for _,i""")
        if fire:
            text=text.replace('right=n>=70','b=(n>=31 and n<42) or n==46 or n==49,right=n>=70')

            text=text.replace('r(0x768)==8 and 132 or 14','r(0x768)==8 and 132 or 12')
            text=text.replace('if n>=30 then assert(qm.bank7==','if n>=30 and n<=60 then assert(qm.bank7==')
            text=text.replace('if n%10==0 then',"""
 if n>=30 and n<=70 then
  assert(r(0x25)==0 and r(0x26)==0 and r(0x75b)==0,'P1 shot pool or form touched')
  assert(r(0x5daa)==2,'Fire fixture active')
  local shots=0
  for i=0,1 do if r(0x5dac+i)~=0 then shots=shots+1 end end
  if n==40 then assert(shots==1,'B held spawned duplicate') end
  if n==55 then
   assert(shots==2,'Two independent shots')
   assert(r(0x5dae)~=r(0x5daf),'Separate positions')
   qm.fire={shots=shots,x1=r(0x5dae),x2=r(0x5daf),y1=r(0x5db0),y2=r(0x5db1)}
  end
 end
 if n%10==0 then""")
        if both:
            text=text.replace('right=(n>=50','b=n==32 or n==44,right=(n>=50')
            text=text.replace("r(0x25)==0 and r(0x26)==0 and r(0x75b)==0","r(0x75b)==2")
            text=text.replace('and qm.bank0==(r(0x6002)==8 and 132 or 14)','')
            text=text.replace('qm.fire={shots=shots',"""local a,b,x,y=0x25,0x26,0x7c,0x7d
   if r(0x6002)==8 then a,b,x,y=0x6c73,0x6c74,0x6c7d,0x6c7e end
   qm.p1fire={r(a),r(b),r(x),r(y)}
   assert(r(a)>0 and r(b)>0 and r(x)~=r(y),'Both P1 shots live')
   qm.fire={shots=shots""")
        if impact:
            text=text.replace('>=186','>=380').replace('#audio.frames<=192','#audio.frames<=410')
            text=text.replace('n<161','n<189').replace('b=(n>=31','b=(n>175 and n%13==0) or (n>=31')
            text=text.replace('right=n>=70 and n<103','right=(n>=145 and n<255) or n>=70 and n<103')
            text+="""
emu.addMemoryCallback(guarded(function()
 local p=emu.convertAddress(0xa880)
 if p and p.address//8192==110 then
  local x=emu.getState()['cpu.x']
  qm.p2hit={enemy=r(0x17+x),slot=x,n=#qm.stage_Main_costs}
 end
end),emu.callbackType.exec,0x9a8f)
emu.addEventCallback(guarded(function()
 if not qm.stage_Main_costs then return end
 if qm.p2hit and not qm.defeated and r(0x1f+qm.p2hit.slot)&32~=0 then qm.defeated=true end
end),emu.eventType.endFrame)
"""
        if mega and not extra_stage:
            from coop_mega_probe import route
            if mega in CLASSES:from coop_ff import route
            if mega in TURTLES:from coop_turtles import route
            if mega in ICE:from coop_ice_native import route
            if mega in MODES:from coop_smb2 import route
            if mega in ('kirby','kirbypair'):from coop_kirby_native import route
            text=route(text,args[1],mega)
            if expansion and mega in ('kirby','kirbypair'):
                # The Select alternate at this slot, Meta Knight, is now playable.
                text=text.replace("checkTurn('P2','LOCK')","checkTurn('P2','OK  ')")
            if flight=='up':
                from coop_kirby_native import flight_route
                text=flight_route(text)
        if alt and not extra_stage:
            if alt in ('link','z2','simon','cane'):
                from coop_link_probe import route
            else:
                from coop_mushroom_probe import route
            text=route(text,alt)
            if twins:
                a=text.index(' for cycle=1,12 do')
                b=text.index(' qm.pair_selection=',a)
                text=text[:a]+text[b:]
        if guests and mega not in ('contra','pitpair','cdpair','jspair','kirbypair'):
            from coop_guests import route
            text=route(text,args[1],luigi)
            if tour:
                from coop_cursor import visit
                text=visit(text)
            if fire and guests!=VEHICLES:
                assert guests==('DONKEY KONG JR',) and not luigi
                text=text.replace('r(0x768)==8 and 132 or 14','r(0x768)==8 and 132 or 12')
                text=text.replace('qm.present=(qm.present or 0)+1',"""
  qm.present=(qm.present or 0)+1
  if n>=48 and n<=56 and r(0x13c)==0 then
   assert(r(0x147)==18 and r(0x73e0)<128 and qm.bank0==14,'Fireball page')
   assert(r(0x14d)==193 and r(0x73e6)==131,'DK Jr effects changed')
   local seen=0
   for i=0x210,0x2fc,4 do
    if r(i+1)==60 or r(i+1)==62 then
     for j=0,1 do
      if r(i+3)==r(0x5dae+j) and r(i)==r(0x5db0+j) then seen=seen+1 end
     end
    end
   end
   assert(seen==2,'P2 fireball sprites '..seen)
   qm.twoVisible=n
  end""")
            if delay:
                at=16+1048576+743*1024+768
                expected=','.join(map(str,image[at:at+256]))
                text=text.replace(' qm.pair_selection=',f' qm.delay={delay}\n for n=1,qm.delay do coroutine.yield() end\n qm.pair_selection=')
                text=text.replace(' qm.verifiedMount=',f'''
 local expected={{{expected}}}
 for i=1,256 do assert(r(0x7aff+i)==expected[i],'Loader mismatch at '..i) end
 qm.validatedBytes=256
 qm.verifiedMount=''')
        if camera:
            from coop_camera import route
            if camera in ("carry","pairlift","rightlift","droplift"):from coop_lift_checks import route
            text=route(text,camera)
        if stage=='coins':
            a=text.index(' emu.setInput({right=(n>=50')
            b=text.index('end),emu.eventType.inputPolled)',a)
            text=text[:a]+"""
 emu.setInput({right=false,left=false,a=false,b=false},0,0)
 emu.setInput({right=n>=45 and n<116,left=n>=120 and n<180},1,1)
 qm.coins=qm.coins or {}
 if n%20==0 then
  table.insert(qm.coins,{n,r(0x75),r(0x5d9d),r(0x763),r(0x74b),r(0x3a5),r(0x3a6),r(0x3a7)})
 end
"""+text[b:]
        elif stage=='swim':
            text=text.replace('r(0x754)==5','r(0x754)==1 and r(0x753)==0').replace('Ordinary 1-1','2-2 water fixture')
            a=text.index(' emu.setInput({right=(n>=50')
            b=text.index('end),emu.eventType.inputPolled)',a)
            text=text[:a]+"""
 emu.setInput({a=n==35 or n==48 or n==61 or n==161},0,0)
 emu.setInput({a=n==95 or n==108 or n==121 or n==161},1,1)
 qm.swim=qm.swim or {}
 if n%10==0 then
  qm.swim[tostring(n)]={r(0x706),r(0xbd),r(0x5d9e),r(0x5d9f),r(0x5d9c)}
 end
"""+text[b:]
        elif extra_stage:
            text=extra_stage.route(text,alt) if alt else extra_stage.route(text,args[1],mega)
        elif stage and not custom:
            from coop_stage import route
            if alt:
                text=text.replace('#qm.stage_Main_costs>=225','#qm.stage_Main_costs>=186').replace('#audio.frames<=290','#audio.frames<=192')
            text=route(text,stage=='powered',alt or mega)
            if fleet and mirror and stage is True:
                # Keep the late jump for the separate recovery run.
                text=text.replace('qm.hold=x<1760 and -10 or n+12',
                                  'qm.hold=(x>=1745 and x<1765) and n+3 or -10')
                text=text.replace('b=not slow,a=n<=','b=not slow and (x<1800 or x>=1980),a=n<=')
                text=text.replace(' emu.setInput({right=not qm.startHold', '''
 if r(0x6002)==0 and x>=2270 and x<2440 and x-u>45 then qm.waitForPartner=true
 elseif x-u<30 or x>=2440 then qm.waitForPartner=false end
 emu.setInput({right=not qm.startHold''')
            if alt:text=text.replace('local page=qm.upper','local page=upper')
            if mirror:text=text.replace('x>=1880 and (x<1900','x>=1914 and (x<1950')
        if natural:
            from coop_natural import route
            if natural in ('rejoin','lead-loss','wipe','borrow','lead-borrow','continue') or lead_out:from coop_rejoin import route
            text=route(text)
            if natural=='continue':
                text=text.replace('right=n>=80 and n<340','start=n>=500 and n<504,right=n>=80 and n<340')
            if natural=='wipe':
                text=text.replace('right=n>14 and px<130,a=jump','right=(n>14 and px<130) or (n>245 and n<325)')
            if natural in ('lead-loss','lead-borrow') or lead_out:
                text=text.replace('right=n>14 and px<130,a=jump','right=n>14 and n<250').replace('right=n>=80 and n<340','right=n>=30 and n<90')
            if lead_out:
                from coop_lead_native import route as watch
                text=watch(text,natural)
            if natural in ('life','life-p1'):
                from coop_natural import life_fixture
                text=life_fixture(text)
                if natural=='life-p1':
                    text=text.replace('px<309','px<421').replace('and x<421','and x<341')
        if shell:
            from coop_shell_probe import route
            text=route(text,shell)
        text=text.replace(' pairPad=16\n press(16)',""" qm.turns={}
 local function checkTurn(owner,label)
  local s=''
  for i=0x2320,0x233f do
   local v=emu.read(i,emu.memType.nesPpuDebug)
   s=s..(v==36 and ' ' or v<10 and tostring(v) or v<36 and string.char(55+v) or '*')
  end
  table.insert(qm.turns,s)
  assert(s:sub(5,6)==owner and s:sub(26,29)==label,'Turn prompt '..s..' variant '..r(0x730a)..' cache '..r(0x766))
 end
 checkTurn('P1','OK  ')
 pairPad=16
 press(16)""")
        text=text.replace(' qm.pair_selection='," checkTurn('P2','OK  ')\n qm.pair_selection=")
        text=text.replace(' press(16);ready(function()return r(0x7307)==2',""" qm.titleHint=''
 for i=0x2248,0x2256 do
  local v=emu.read(i,emu.memType.nesPpuDebug)
  qm.titleHint=qm.titleHint..(v==36 and ' ' or v==40 and '-' or v<10 and tostring(v) or v<36 and string.char(55+v) or '*')
 end
 assert(qm.titleHint=='START  P2 CO-OP','Co-op title hint '..qm.titleHint)
 press(16);ready(function()return r(0x7307)==2""")
        assert 'qm.titleHint=' in text
        if partner_scan:
            from coop_partner_scan import observe
            text=observe(text)
        from coop_alias_checks import alias_guard
        text+=alias_guard('exec')
        # Only the paired-header build moves the lead up two rows. Keep
        # the original menu comparison, with its actual P1 nametable row.
        p=16+3*8192+0x1148
        if args[0][p:p+3]==bytes.fromhex('4c45bd'):
            for field in ('qm.lives.top_name_row','qm.stage_top_name_row'):
                lines=[line for line in text.splitlines() if field in line and '0x2040+i' in line]
                for line in lines:
                    text=text.replace(line,line.replace('0x2040+i','0x2000+i'))
        text=text.replace("'Physical bound'", "'Physical bound '..string.format('%x/%x n=%d',emu.getState()['cpu.pc'],r(0x6002),#(qm.stage_Main_costs or {}))")
        return text
    import subprocess
    launch=subprocess.Popen
    def dual(cmd,*a,**kw):
        if isinstance(cmd,list) and "--testRunner" in cmd:
            cmd=cmd[:2]+["--nes.autoConfigureInput=false","--nes.port2.type=NesController"]+cmd[2:]
        return launch(cmd,*a,**kw)
    with patch.object(subprocess,"Popen",dual),patch.object(native.Lives,'controller',controller):
        names=(('MADELINE' if alt=='madeline' else 'CELESTE MARIO'),) if twins else coop_land_native.LEADS if physics else guests or ('MARIO','LUIGI')
        if custom:
            names=(expansion if mirror else (expanded_lead or 'MARIO'),)
        result=native.verify_game(image,names=names,roster_source=roster_base,
            receipt_name=receipt)
    if custom:
        from coop_expansion_native import verify as expanded_verify
        return expanded_verify(result,expansion,extended,names[0],stage)
    if partner_scan:return result
    if lead_out:
        from coop_lead_native import verify
        return verify(result,natural,receipt)
    if physics:return coop_land_native.check(result,receipt,physics)
    if shell:
        from coop_shell_probe import check
        check(result,receipt,shell)
        return
    if stage=='coins':
        for row in result['rows'].values():
            samples=row['receipt']['qm']['coins']
            for n,x,u,count,tally,*tiles in samples:
                expected=max(0,min(3,(n-40)//20))
                assert x==40 and count==tally==expected,samples
                assert tiles==[0]*expected+[194]*(3-expected),samples
            assert samples[-1][2]<80 and samples[-4][2]>128
        result['scope']='1-1 fixture substitutes a three-coin row for the first question block. Only P2 walks through the coins and back. Verify both shared tallies and block-buffer removal.'
        result['fields']='update, P1 X, P2 X, coins, bonus tally, three metatiles'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    if stage=='swim':
        for row in result['rows'].values():
            s=row['receipt']['qm']['swim']
            for n in range(40,181,10):
                sample=s[str(n)]
                assert sample[0]==1 and sample[4]==194,sample
            for start,end,d1,d2 in ((40,70,-1,1),(90,130,1,-1),(130,160,1,1),(160,170,-1,-1)):
                before,after=s[str(start)],s[str(end)]
                assert (after[1]-before[1])*d1>0 and (after[2]-before[2])*d2>0,(before,after)
        result['scope']='Test ROM starts in 2-2 water room via one area byte. P1 alone, P2 alone, sinking and simultaneous strokes. No pipe or full clear claim.'
        result['swim_fields']='SwimmingFlag, P1 Y, P2 Y, P2 vertical speed byte, P2 active marker'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    if extra_stage:
        return extra_stage.check(result,receipt,alt or mega)
    if stage=='rescue':
        from coop_fleet_gate import recovery_check
        recovery_check(result)
        result['scope']='Both identical brother teams lose P1 once, debit a reserve, rejoin, clear 1-1 and resume as the same pair in 1-2.'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    if stage:
        from coop_stage import check
        check(result,stage=='powered',receipt,mirror,alt or mega)
        return
    if alt:
        if alt in ('link','z2','simon','cane'):
            from coop_link_probe import check
        else:
            from coop_mushroom_probe import check
        check(result,alt,receipt)
        return
    if camera:
        from coop_camera import check
        if camera in ("carry","pairlift","rightlift","droplift"):from coop_lift_checks import verify as check
        elif expansion:return check(result,camera,receipt=receipt)
        check(result,camera)
        return
    if mega:
        from coop_mega_probe import check
        if mega in CLASSES:from coop_ff import check_opening as check
        if mega in TURTLES:from coop_turtles import check_opening as check
        if mega in ICE:from coop_ice_native import check_opening as check
        if mega in MODES:from coop_smb2 import check_opening as check
        if mega in ('kirby','kirbypair'):from coop_kirby_native import check
        if flight=='up':from coop_kirby_native import check_flight as check
        check(result,mega,receipt)
        return
    if guests:
        from coop_guests import check
        if fire and guests!=VEHICLES:assert result['rows']['DONKEY KONG JR']['receipt']['qm'].get('twoVisible')
        check(result,luigi,receipt)
        if tour:
            from coop_cursor import verify
            verify(result,receipt)
        return
    if natural=='wipe':
        from coop_rejoin import verify_wipe
        return verify_wipe(result,receipt)
    if natural=='continue':
        from coop_rejoin import verify_continue
        return verify_continue(result,receipt)
    if natural in ('borrow','lead-borrow'):
        from coop_rejoin import verify_borrow
        return verify_borrow(result,receipt,lead=natural=='lead-borrow')
    if natural=='lead-loss':
        from coop_rejoin import verify
        return verify(result,receipt,lead=True)
    if natural=='rejoin':
        from coop_rejoin import verify
        return verify(result,receipt)
    if natural in ('life','life-p1'):
        from coop_natural import check_life
        return check_life(result,receipt)
    if natural:
        from coop_natural import check
        check(result)
        return
    for name,p1,p2 in [('MARIO',0,8),('LUIGI',8,0)]:
        if mirror:p2=p1
        q=result['rows'][name]['receipt']['qm']
        if mirror:
            for n in ('40','130'):
                pieces,colors=q['mirror'][n]
                assert colors[:3]!=colors[4:] and len(pieces)==4
                assert sorted((tile&1,palette) for y,tile,palette,x in pieces)==[(0,0)]*2+[(1,1)]*2
            early,late,before,after=(bytes.fromhex(q['dual'][n]) for n in ('60','100','120','150'))
            assert early[2]<176 and early[8]==192 and late[2]==176 and late[8]<192
            assert before[1]<before[7] and after[1]>after[7]+after[5]
        assert q['pair_selection']==dict(p1=p1,p2=p2,variant=p2//8),q['pair_selection']
        assert q['phaseNow']==[194,p2,p1,p1//8],q['phaseNow']
        assert bytes.fromhex(q['dual']['130'])[3:5]==bytes([1,2])
    if fire:
        assert all(v['receipt']['qm']['fire']['shots']==2 for v in result['rows'].values())
        if impact:assert all(v['receipt']['qm'].get('defeated') for v in result['rows'].values())
        result['scope']=('Both players fire. ' if both else '')+'Test-only starting P2 fire form. Real controller B holds and repeated presses in both pair orders. No natural pickup claim.'
        Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
        return
    samples=result['rows']['MARIO']['receipt']['qm']['dual']
    def at(n):
        return bytes.fromhex(samples[str(n)])
    assert at(10)[6]==0xc2 and at(20)[6]==0xc2
    assert at(60)[2]<0xb0 and at(60)[8]==0xc0
    assert at(100)[2]==0xb0 and at(100)[8]<0xc0
    assert at(130)[3:5]==bytes([1,2])
    assert at(120)[1]<at(130)[1]<at(140)[1]
    assert at(120)[7]>at(130)[7]>at(140)[7]
    assert at(150)[1]>at(150)[7] and at(150)[8]==0xc0
    assert at(180)[5]>0 and at(180)[5]+at(180)[7]==at(170)[5]+at(170)[7]
    for n in range(20,181,10):
        row=at(n)
        assert row[13]&0xc1==0xc1 and row[17]==row[13]+2
        assert row[12]==row[16]==row[8]
        assert sorted([row[15],row[19]])==[row[7],row[7]+8]
        assert row[14]&3==row[18]&3==1
    result['scope']='Private Mario pair opening only. P2 Start at title, both Mario/Luigi orders, separate jumps, opposite directions, crossing, landing and camera offset. OAM checked, no visual or full-stage certification.'
    result['sample_format']='hex engine p1x p1y pad1 pad2 scroll join p2screenX p2top p2vy p2previous lastScroll OAM16..23'
    result['synthetic_goomba_checks']=check_contacts()
    result['synthetic_swim_checks']=check_swimming(image)
    result['synthetic_rejoin_checks']=check_rejoin(image)
    result['synthetic_shell_checks']=check_shells(image)
    from coop_contact_checks import check as check_hazards
    result['synthetic_hazards']=check_hazards(image)
    result['form_checks']=check_forms(image)
    result['dual_checks_passed']=True
    if mirror:result['scope']='Matching Mario and Luigi pairs, no alternate cycling, separate jumps, opposite directions and crossing.'
    Path('docs/qa',receipt).write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('Co-op opening checks passed')

def starting_form(parent,alt=False,mega=False,both=False):
    from coop_mario_kernel import probe
    from coop_pair_menu import compose
    # Test-only starting form. Keep the actual shot worker and all inputs.
    import coop_mario_kernel as kernel
    seed='ldx #$02\nstx $5daa\n'
    if both:seed='sta $0759\n'+seed+'stx $075b\n'
    altered=kernel.SOURCE.replace('bne @clear\n','bne @clear\n'+seed,1)
    with patch.object(kernel,'SOURCE',ranged_fixture(alt,mega,altered)):
        return compose(probe(parent))

def ranged_fixture(alt,mega,source):
    """Recover space for seeded forms only in tests without melee partners."""
    assert not alt and mega in (False,'helmet')
    return source.split('swordHit:')[0]+'swordHit:\nclc\nrts\n.org ac0b'+source.split('.org ac0b')[1]

def check_shells(image):
    """Run the actual bank at the shared camera seam, with P1 on the opposite side."""
    from py65.devices.mpu6502 import MPU
    page=image[16+43*8192:16+44*8192]
    entry=0xa000+page.index(bytes.fromhex('ae ab 5d a9 00 8d ab 5d ad a8 5d f0 04 ce a8 5d 60'))
    count=0
    for slot in range(6):
        for enemy in (0,1,2,3,14,15,16):
            for left in (False,True):
                for hard in (0,1):
                    cpu=MPU()
                    m=cpu.memory
                    m[0xa000:0xc000]=page
                    m[0x76f]=hard
                    m[0x71f]=192
                    m[0x5d9d:0x5da0]=[64,181,4]
                    m[0x571]=32 if left else 96
                    m[0x10+slot],m[0x17+slot]=1,enemy
                    m[0xa5+slot],m[0xbe+slot]=1,192
                    m[0x5d+slot],m[0x76+slot]=(0,248) if left else (1,8)
                    m[0x8f+slot],m[0x603+slot]=2,128
                    def touch():
                        nonlocal count
                        cpu.pc=entry
                        cpu.stPushWord(0x7fff)
                        for _ in range(512):
                            if cpu.pc==0x8000:break
                            cpu.step()
                        else:raise AssertionError('P2 shell contact did not return')
                        assert m[0x571]==(32 if left else 96)
                        count+=1
                    touch()
                    assert m[0x5d9f]==252 and m[0x105]==4
                    assert m[0x114+slot]==(56 if left else 72)
                    if enemy>=14:
                        assert m[0x17+slot]==enemy&1 and m[0x1f+slot]==0
                        assert m[0x8f+slot]==m[0x603+slot]==0
                        assert m[0x47+slot]==(248 if left else 8)
                        assert m[0x53f+slot]==1+left
                        continue
                    assert m[0x1f+slot]==4 and m[0x793+slot]==(11 if hard else 16)
                    m[0x5d9e],m[0x5d9f],m[0x105]=192,0,0
                    touch()
                    assert m[0x1f+slot]==132 and m[0x105]==8
                    assert m[0x47+slot]==(208 if left else 48)
                    assert m[0x53f+slot]==1+left
                    touch()
                    assert not m[0x5da8]
                    m[0x47+slot]=48 if left else 208
                    m[0x5daa]=2
                    touch()
                    assert m[0x5da8]==64 and m[0x5daa]==1
                    m[0x5da8],m[0x5d9e],m[0x5d9f]=0,181,4
                    touch()
                    assert m[0x1f+slot]==4 and m[0x5d9f]==252
                    m[0x1f+slot],m[0x5d9e]=32,192
                    touch()
                    assert m[0x5daa]==1 and not m[0x5da8]
    return count

def check_contacts():
    from py65.devices.mpu6502 import MPU
    from coop_mario_kernel import SOURCE,assemble
    code=assemble('contact:'+SOURCE.split('contact:')[1],0xa800)
    for slot in range(6):
        for mode in ('stomp','side','above','foreign','old','next_page','far_right','far_left'):
            cpu=MPU()
            m=cpu.memory
            cpu.pc=0xa800
            m[cpu.pc:cpu.pc+len(code)]=code
            m[0x5d9d:0x5da0]=[64,192 if mode=='side' else 160 if mode=='above' else 181,4]
            m[0x0571],m[0xbd]=24,176
            m[0x071f]=224
            m[0x10+slot]=1
            m[0x17+slot]=9 if mode=='foreign' else 6
            m[0x1f+slot]=4 if mode=='old' else 0
            m[0x5d+slot]=2 if mode=='next_page' else 1
            m[0x76+slot]=32
            m[0xa5+slot]=1
            m[0xbe+slot]=192
            if mode in ("far_right","far_left"):
                m[0x5d9d],m[0x76+slot]=(0,255) if mode=="far_right" else (240,0)
                m[0x71f]=m[0x5d+slot]=0
            for _ in range(512):
                if m[cpu.pc]==0x60:break
                cpu.step()
            else:raise AssertionError('contact loop')
            assert (m[0x0571],m[0xbd])==(24,176)
            if mode=='stomp':
                assert m[0x1f+slot]==4 and m[0x793+slot]==16
                assert m[0x5d9f]==252 and m[0x105]==4
                assert m[0x114+slot]==64 and m[0x11b+slot]==192
            elif mode=='side':
                assert m[0x5d9d]==64 and m[0x5daa]==255 and m[0x5da8]==64 and not m[0x1f+slot]
            else:
                assert not m[0x105] and not m[0x5da8] and m[0x5d9f]==4
    return 48

def check_forms(image,all_partners=False,extended=()):
    """Run assembled contact and rendering. Stub only the Ryu-specific erase extension."""
    from coop_mario_kernel import SOURCE,assemble
    from py65.devices.mpu6502 import MPU
    contact=assemble('contact:'+SOURCE.split('contact:')[1].replace('.org ac0b',''),0xb800)
    from coop_menu_matrix import PARTNERS
    from coop_full_selector import EXTENDED
    assert not set(extended).intersection(PARTNERS)
    if extended:assert all_partners
    count=0
    for p1 in (0,1,2):
        for name in ((*PARTNERS,*extended) if all_partners else ('MARIO','LUIGI')):
            guest=PARTNERS.get(name,EXTENDED)
            variant=extended.index(name) if guest==EXTENDED else int(name=='GB PIT')
            for face in (0,64):
                for item in ((0,1,3) if all_partners else (0,1)):
                    for slot in range(6):
                        cpu=MPU()
                        m=cpu.memory
                        for bank,addr in [(126,0x8000),(109,0xa000)]:
                            start=16+8192*bank
                            m[addr:addr+8192]=image[start:start+8192]
                        m[0x9fdd]=0x60
                        m[0xb800:0xb800+len(contact)]=contact
                        m[0x75b],m[0x768],m[0x5da2]=p1,guest,face
                        m[0x76b]=variant
                        if item==3:
                            m[0x5daa]=2-p1
                            m[0x766],m[0x75f]=(0,2,127)[p1],6
                        m[0x5d9d:0x5d9f]=[64,192]
                        m[0x147]=17+p1
                        m[0x10+slot],m[0x17+slot],m[0x1f+slot]=1,46,128
                        m[0x34+slot],m[0x76+slot],m[0xa5+slot],m[0xbe+slot]=item,64,1,192
                        m[0x210:0x300]=[248]*240
                        def invoke(pc):
                            cpu.pc=pc
                            cpu.stPushWord(0x7fff)
                            for _ in range(512):
                                if cpu.pc==0x8000:return
                                cpu.step()
                            raise AssertionError(hex(cpu.pc))
                        invoke(0xb800)
                        assert m[0x5dab]==slot+1
                        invoke(0xa970+21)
                        if item==3:
                            assert m[0x5daa]==2-p1 and m[0x75b]==p1
                            assert m[0x10+slot]==0 and m[0x10d+slot]==11 and m[0x129+slot]==42
                            assert m[0x766]==(1,3,127)[p1] and m[0x75f]==6 and m[0x104]&64
                            assert m[0x768]==guest and m[0x76b]==variant
                            invoke(0xb800)
                            assert not m[0x5dab]
                            count+=1
                            continue
                        assert m[0x5daa]==item+1 and m[0x75b]==p1 and m[0x147]==17+p1
                        if guest in (0,8):
                            assert m[0x14e]==(221 if guest else 16)
                            assert m[0x210:0x220:4]==[192,192,176,176]
                            assert m[0x211:0x221:4]==([253,253,249,251] if guest else [225,227,193,195])
                        assert m[0x10+slot]==0 and m[0x104]&32 and m[0x10d+slot]==6
                        m[0x10+slot],m[0x17+slot],m[0x1f+slot]=1,6,0
                        invoke(0xb800)
                        assert m[0x5daa]==item and m[0x75b]==p1
                        assert m[0x768]==guest and m[0x76b]==variant
                        count+=1
    return count

if __name__=='__main__':
    import sys
    run('--fire' in sys.argv,'--both' in sys.argv,'--impact' in sys.argv,'--natural' in sys.argv)
