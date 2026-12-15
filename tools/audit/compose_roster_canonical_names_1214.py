"""Reuse actual101 menu names for native HUD and two-player text producers.

The native A1 palette path is retained exactly. A0/A2/A3 use the existing
canonical QueueSelectName strings; no duplicate roster-name table is added.
Root owns Mesen, composition with portraits and delivery.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import audit_lives_roster_names_1214 as Inventory
import qualify_empty_actor_music_m0_1214 as Fixture
import compose_shared_attribute_render_1214 as Render
from check_tmnt_render_oa import address

H=lambda value:sha256(value).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
ROM=Inventory.ROM
PARENT='a9d81864da88692eb58f1c594ba3ec6f93c75850082c7f8675ed22e6e52949d8'
PREFIX,ENTRY,WORKER=0xb12e,0xb1dc,0xa2c8
PREFIX_END,WORKER_END=PREFIX+49,WORKER+247
AUX,AUX_END=0xbefa,0xbfba
off=lambda bank,pc:16+bank*8192+(pc&8191)
OLD_ENTRY=bytes.fromhex('4c29b8')
OLD_PREFIX=bytes.fromhex('160a1b12182424160e100a160a171c0a161e1c24240b121515242424151217142424241c12161817242419121d24242424')
OLD_WORKER=bytes.fromhex('c900d05f488a48ad0260c913d009ade65f1869104c0ea3c90dd00fade95ff005a9144c0ea3a90f4c0ea3c900f032c901d009aedd73f00fa90ed00bc903d007ae056cf002a90d85030a0a0a38e5038503a00698186503aabd2ca399ba048810f268aa6860')+bytes.fromhex('160a1b12182424160e100a160a171c0a161e1c24240b121515242424151217142424241c12161817242419121d242424241b22100a1b2424151e12101224240b0a1c1c2424241b221e242424241c181911120a241c0c1b1818100e150a170c0e2424191b181d18242414121b0b222424150e18242424241b0a19112424241612140e2424240d181724242424160e1d0a242424')
assert len(OLD_PREFIX)==49 and len(OLD_WORKER)==247
assert H(OLD_WORKER)=='a832e62dc226ae540f88898deb338b4d9ffc69c630c4064ef89e3053b9409efb'

SELECTOR='''
 php
 cmp #1
 beq Original
 cmp #4
 bcs Original
 plp
 php
 pha
 txa
 pha
 tya
 pha
 txa
 jsr $b829
 pla
 tay
 pla
 tax
 pla
 plp
 sta $016a
 lda #$2c
 sta $016c
 lda #$a3
 sta $016d
 lda #$c2
 jmp $015a
Original:
 plp
 jmp $b829
'''

SOURCE='''
 php
 cmp #0
 beq Active
 pha
 lda $077b
 bne TwoPlayers
 pla
 plp
 rts
TwoPlayers:
 pla
Active:
 pha
 txa
 pha
 tya
 pha
 lda $5c19
 pha
 ldx #4
SaveArena:
 lda $5dc7,x
 pha
 dex
 bpl SaveArena
 sty $04ae
 lda #$fa
 sta $016c
 lda #$be
 sta $016d
 lda #$ef
 jsr $015a
Named:
 ldx #0
RestoreArena:
 pla
 sta $5dc7,x
 inx
 cpx #5
 bcc RestoreArena
 pla
 sta $5c19
 tsx
 lda $0101,x
 sta $0a
 lda $0103,x
 sta $09
 lda $04ae
 sta $03
 ldx $0a
 lda $09
 beq TopHigh
 lda #$21
 bne High
TopHigh:
 lda #$20
High:
 sta $04af,x
 lda $09
 beq TopLow
 lda #$c8
 bne Low
TopLow:
 lda #$41
Low:
 sta $04b0,x
 lda #17
 sta $04b1,x
 ldy $03
 lda #$24
 sta $04af,y
 iny
 lda #0
 sta $04af,y
 sty $04ae
 pla
 tay
 pla
 tax
 pla
 plp
 rts
'''

AUX_SOURCE='''
 lda $6002
 cmp #41
 beq Special
 cmp #42
 beq Special
 lda #$79
 sta $016c
 lda #$b9
 sta $016d
 lda #$cc
 jsr $015a
 bcc NativeName
 lda #$a0
 sta $016c
 lda #$bb
 sta $016d
 lda #$cc
 jsr $015a
 rts
NativeName:
 lda #$b9
 sta $016c
 lda #$ac
 sta $016d
 lda #$c2
 jsr $015a
 rts
Special:
 cmp #41
 bne GetSuBank
 lda #$c2
 bne BankReady
GetSuBank:
 lda #$db
BankReady:
 sta $04
 lda $7da1
 pha
 lda $04
 sta $7da1
 sta $5116
 ldx $04ae
 txa
 clc
 adc #19
 sta $03
 lda #$24
 ldy #16
Blank16:
 sta $04b2,x
 inx
 dey
 bne Blank16
 txa
 sec
 sbc #10
 tax
 lda $6002
 cmp #41
 beq Mini
 ldy #0
GetSuCopy:
 lda $d018,y
 sta $04af,x
 inx
 iny
 cpy #10
 bne GetSuCopy
 jmp Done
Mini:
 ldy #9
MiniCopy:
 lda $c595,y
 sta $04af,x
 inx
 dey
 bpl MiniCopy
Done:
 lda $03
 sta $04ae
 pla
 sta $7da1
 sta $5116
 rts
'''


def program():
    selector,sl=Render.Base.Asm.assemble(SELECTOR,PREFIX)
    worker,wl=Render.Base.Asm.assemble(SOURCE,WORKER+100)
    auxiliary,al=Render.Base.Asm.assemble(AUX_SOURCE,AUX)
    assert len(selector)<=49 and len(worker)<=147 and len(auxiliary)<=192,(len(selector),len(worker),len(auxiliary))
    # Keep every original selection/restore/Done PC and all non-name effects.
    # Last copy iteration had Y=0, so ADC R0 always left C=V=0; DEY left Y=FF.
    leaf=OLD_WORKER[:80]+bytes.fromhex('a0ffb8184c28a3')+b'\xea'*9+OLD_WORKER[96:100]
    assert len(leaf)==100
    return selector.ljust(49,b'\xea'),leaf+worker.ljust(147,b'\xea'),auxiliary.ljust(192,b'\xff'),dict(selector_bytes=len(selector),worker_bytes=len(worker),auxiliary_bytes=len(auxiliary),Proto_leaf='Original100B footprint/nonnameABI;7glyph copy retired',selector_labels=sl,worker_labels=wl,auxiliary_labels=al)


def transform(raw,reverse=False):
    raw=bytes(raw);assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    selector,worker,auxiliary,_=program();result=bytearray(raw)
    for bank,pc,before,after in((3,PREFIX,OLD_PREFIX,selector),(3,ENTRY,OLD_ENTRY,bytes((0x4c,PREFIX&255,PREFIX>>8))),(66,WORKER,OLD_WORKER,worker),(111,AUX,b'\xff'*192,auxiliary)):
        if reverse:before,after=after,before
        at=off(bank,pc);assert raw[at:at+len(before)]==before,('Exact name-owned preimage',bank,hex(pc))
        result[at:at+len(before)]=after
    # Preserve the native A1 entry/fallback frame, owner palettes and text data.
    assert raw[off(3,ENTRY+3):off(3,ENTRY+18)]==bytes.fromhex('a9e68d6c01a9b08d6d01a9c14c5a01')
    assert raw[off(3,0xb829):off(3,0xb839)]==bytes.fromhex('8d6a01ad0260492af0034cdfb14cdeb3')
    assert raw[off(66,0xacb9):off(66,0xacb9)+10]==bytes.fromhex('ad0260c921f0128d6a01')
    assert raw[off(66,0xa595):off(66,0xa595)+10]==bytes.fromhex('18121b0a162412171216'),'Actual existing reversed Mini name datum'
    assert raw[off(91,0xb018):off(91,0xb018)+10]==glyphs('GETSU FUMA'),'Actual existing GetSu canonical name datum'
    grant=json.loads((ROOT/'docs/qa/ui-prg111-grant-1214.json').read_text())
    assert grant['granted']and any(owner['start']==AUX and owner['end_exclusive']==AUX_END for owner in grant['owners'])
    assert result[1048592:]==raw[1048592:]
    return bytes(result)


def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)


def lease(raw):
    """Original read-only49-byte table: source, emitted owner and actual calls."""
    source=ROOT/'src/characters.s';text=source.read_text()
    references=[]
    for path in (ROOT/'src').rglob('*'):
        if path.is_file()and path.suffix in('.s','.inc'):
            for line,body in enumerate(path.read_text(errors='replace').splitlines(),1):
                if 'CharacterNamesPrefix'in body:references.append((str(path.relative_to(ROOT)),line,body.strip()))
    assert references==[('src\\characters.s',216,'CharacterNamesPrefix:'),('src\\characters.s',328,'lda CharacterNamesPrefix,x')],references
    owner=text[text.index(' .proc CrossoverPatchStatusName'):text.index('.segment "PLAYER"',text.index(' .proc CrossoverPatchStatusName'))]
    assert owner.count('lda CharacterNamesPrefix,x')==1 and owner.index(' .else')<owner.index('lda CharacterNamesPrefix,x')
    assert raw[off(3,PREFIX):off(3,PREFIX_END)]==OLD_PREFIX
    # The admitted expanded producer has no remaining direct table reader.
    expected=bytes.fromhex('bd2eb1')
    assert raw[16+3*8192:16+4*8192].count(expected)==0
    # The separate Proto table remains a private operand of this exact worker.
    assert OLD_WORKER[:100].count(bytes.fromhex('bd2ca3'))==1
    assert not any('ProtoStatusName::Names'in p.read_text(errors='replace')for p in(ROOT/'src').rglob('*')if p.is_file()and p.suffix in('.s','.inc'))
    return dict(passed=True,normal_initialized_producer_domain=True,
        table_half_open=[PREFIX,PREFIX_END],table_SHA256=H(OLD_PREFIX),source_references=references,
        only_named_reader_is_nonexpanded_branch=True,expanded_entry_exact=raw[off(3,ENTRY):off(3,ENTRY)+18].hex(),
        direct_original_reader_occurrences_in_current_PRG3=0,
        private_Proto_function_half_open=[WORKER,WORKER_END],private_Proto_SHA256=H(OLD_WORKER),
        source_SHA256=H(source.read_bytes()),scope='Current expanded native status/name owners. Runtime table-read oracle and actual101 callers are recorded by matrix; no arbitrary corrupted code/data pointers.')


def packets(data):
    result=[];p=0
    while p+3<=len(data)and data[p]:
        hi,lo,control=data[p:p+3];n=control&63;size=1 if control&64 else n
        assert n and p+3+size<len(data),('Malformed native text packet',p,data.hex())
        result.append((hi*256+lo,control,bytes(data[p+3:p+3+size])));p+=3+size
    assert p<len(data)and data[p]==0
    return result,p


def pixels(commands):
    result={}
    for at,control,values in commands:
        n=control&63;step=32 if control&128 else 1
        for i in range(n):result[(at+i*step)&0x3fff]=values[0]if control&64 else values[i]
    return result


def glyphs(text):return bytes(ord(c)-55 if'A'<=c<='Z'else int(c)if'0'<=c<='9'else 36 for c in text)


def words(values):return ''.join(str(v)if v<10 else chr(v+55)if v<36 else' 'if v==36 else f'<{v:02X}>'for v in values)


def leaf_proof(raw,image):
    """Exact old Proto non-name ABI, including all architectural flag inputs."""
    CPU=Fixture.N.NesMPU
    class Flat(list):
        def __init__(self,data):super().__init__(data);self.writes=[]
        def __setitem__(self,at,value):
            assert isinstance(at,int);self.writes.append(at);return super().__setitem__(at,value)
    template=[0]*65536
    template[0xa000:0xc000]=raw[16+66*8192:16+67*8192]
    old=Flat(template);new=Flat(template)
    list.__setitem__(new,slice(WORKER,WORKER_END),image[off(66,WORKER):off(66,WORKER_END)])
    profiles=[(selected,0,0,0,0)for selected in range(256)]+[(19,variant,0,0,0)for variant in range(1,4)]+[(13,0,1,0,0),(1,0,0,1,0),(3,0,0,0,1)]
    fields=(0x6002,0x5fe6,0x5fe9,0x73dd,0x6c05)
    cases=0
    def run(memory,message,flags):
        list.__setitem__(memory,3,55);memory.writes=[]
        c=CPU(memory=memory,pc=WORKER);c.a,c.x,c.y,c.p,c.sp=message,73,91,flags,224;c.stPushWord(0x5aff)
        for _ in range(600):
            if(c.pc,c.sp)==(0x5b00,224):break
            c.step()
        else:raise AssertionError(('Proto leaf bound',hex(c.pc)))
        addresses=set(memory.writes)-set(range(0x04ba,0x04c1))-set(range(0x100,0x1e1))
        return Fixture.T.regs(c),[(at,memory[at])for at in sorted(addresses)]
    for profile in profiles:
        for memory in(old,new):
            for at,value in zip(fields,profile):list.__setitem__(memory,at,value)
        for flags in range(256):
            if flags&0x30!=0x30:continue
            assert run(old,0,flags)==run(new,0,flags),('Proto non-name ABI',profile,flags);cases+=1
    for message in(1,2,3,4,255):
        for flags in range(256):
            if flags&0x30!=0x30:continue
            assert run(old,message,flags)==run(new,message,flags),('Proto nonzero transparency',message,flags);cases+=1
    return dict(passed=True,cases=cases,all256_selected_bytes=True,all64_architectural_flags=True,
        special_Tn_Kb_Proto_Bill_selectors=True,AXYP_SP_R0_and_every_nonname_write_exact=True,
        changed_behavior='Only original7glyph writes omitted; final canonical packet covers their physical pixels.',
        original100_SHA256=H(OLD_WORKER[:100]),new100_SHA256=H(image[off(66,WORKER):off(66,WORKER)+100]))


def matrix(raw,image):
    T,N=Fixture.T,Fixture.N;producer=Inventory.Current.Cadence.Previous
    bundle=producer.Authority.scoped_load(producer.Authority.AUTHORITY)
    originals=dict(bundle,raw=raw);changed=dict(bundle,raw=image)
    inventory=Inventory.review(raw);rows=[];maximum=0;minimum=255;prefix_reads=[]
    queue=address(bundle,'VRAM_Buffer1');offset=address(bundle,'VRAM_Buffer1_Offset')
    def excluded(at):return 3<=at<11 or 0x100<=at<0x1e1 or 0x2000<=at<0x5c00 or at==offset or queue<=at<queue+85
    def persistent(m):
        native=Fixture.T.peek(m,0,0x8000)
        return(bytes(value for at,value in enumerate(native)if not excluded(at)),tuple(map(bytes,m.ram)),
            tuple(m.rawtags),m.low_bank,tuple(m.chr_latches),m.upper,m.ppu_addr,m.toggle,m.buffer,m.ppuctrl,tuple(m.protection))
    class Bus(Fixture.P.Bus64):
        def __init__(self,*args,**kwargs):self.read_watch=False;self.prefix_reads=[];super().__init__(*args,**kwargs)
        def __getitem__(self,at):
            if self.read_watch and isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==0x83 and(PREFIX&8191)<=(at&8191)<(PREFIX_END&8191):
                old=self.audit_fetch
                if not old or not old[0]<=at<old[1]:self.prefix_reads.append((at,old))
            return super().__getitem__(at)
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'NesMPU',Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Fixture.CurrentAuditCPU),patch.object(producer.Census.I.UI.N,'Bus',Bus),patch.object(producer.Census.I.UI.F,'NesMPU',Fixture.CurrentAuditCPU):
        for row in inventory['rows']:
            seed=producer.Census.I.UI.seed(originals,row['slot'])
            for _ in range(row['select_cycle']):producer.Census.I.UI.key(seed,32)
            assert N.get(seed,'SelectedCharacter')==row['raw']
            cases=[]
            for message,players,current in((0,0,0),(0,1,0),(0,1,1),(1,0,0),(2,0,0),(2,1,0),(2,1,1),(3,0,0),(3,1,0),(3,1,1)):
                pair=[]
                for candidate in(False,True):
                    m=N.fork(seed);m.bundle=changed if candidate else originals
                    N.put(m,OperMode=1,CrossoverMenuState=0,NumberOfPlayers=players,CurrentPlayer=current,FamilyMainCommit=1,NmiDisable=255,
                        VRAM_Buffer1_Offset=0,WorldNumber=0,LevelNumber=0,NumberofLives=2)
                    m.read_watch=True;result=N.invoke(m,'WriteGameText',a=message);m.read_watch=False
                    packet=bytes(m[address(m.bundle,'VRAM_Buffer1')+i]for i in range(85));commands,end=packets(packet)
                    pair.append((m,result,commands,end,pixels(commands),persistent(m)))
                    if not candidate:prefix_reads.extend(m.prefix_reads)
                before,after=pair
                active=message==0 or message in(2,3)and players
                if active:
                    at=0x2041 if message==0 else 0x21c8
                    expected=after[2][-1][2]
                    assert len(expected)==17 and expected[-1]==36 and words(expected).strip()==row['name'],(row['name'],message,players,current,'Canonical rendered name',after[2])
                    assert after[2][-1]==(at,17,expected),(row['name'],'Final canonical command',after[2])
                    assert after[3]<=84 and N.get(after[0],'VRAM_Buffer1_Offset')==after[3]
                    if message==0:
                        assert all(after[4][p]==before[4][p]for p in range(0x2052,0x205d)),'WORLD TIME unchanged'
                    name_packets={0x2043,0x2041}if message==0 else {0x21cd,0x21c8}
                    assert [p for p in before[2]if p[0]not in name_packets]==[p for p in after[2]if p[0]not in name_packets],(row['name'],message,'All non-name commands/palettes retained',before[2],after[2])
                    maximum=max(maximum,after[3]+1)
                else:
                    assert before[2:5]==after[2:5],(row['name'],message,'Retained nonname/palette path')
                assert before[5]==after[5],(row['name'],message,'Unrelated persistent native/8WRAM/mapper/PPU state', [i for i,(a,b)in enumerate(zip(before[5],after[5]))if a!=b],[(hex(at),a,b)for at,(a,b)in enumerate(zip(T.peek(before[0],0,0x8000),T.peek(after[0],0,0x8000)))if a!=b and not excluded(at)][:24])
                minimum=min(minimum,after[1]['minimum_SP'])
                cases.append(dict(message=message,players=players,current=current,canonical=active,queue_bytes_including_terminator=after[3]+1,minimum_SP=after[1]['minimum_SP']))
            rows.append(dict(name=row['name'],cases=cases))
            print('CANONICAL_NAME '+json.dumps(dict(name=row['name'],cases=len(cases),completed=len(rows)),separators=(',',':')),flush=True)
    assert not prefix_reads,('Retired table actual data consumer',prefix_reads[:8])
    return dict(passed=True,rows=rows,identities=len(rows),actual_native_text_cases=sum(len(r['cases'])for r in rows),
        maximum_queue_bytes_including_terminator=maximum,minimum_SP=minimum,old_prefix_data_reads=0,
        no_duplicate_name_strings=True,top_layout='2041, existing canonical16 with menu centering/padding plus explicit seventeenth blank',
        scope='Actual native WriteGameText callers over all101 menu-selected identities, normalA0/A1 and one/two-player A2/A3. Whole scene/owner late-appends and interrupt proof separate.')


def warm(raw,image,previous,checkpoint,names=None):
    """Real archive/menu/Start/initialized Main, then repeated typed text calls."""
    T,N=Fixture.T,Fixture.N
    roster=Inventory.Current.Cadence.Previous.roster(raw)
    q=previous or dict(passed=False,rows=[])
    done={row['name']for row in q['rows']}
    queue=address(Inventory.Current.Cadence.Previous.Authority.scoped_load(Inventory.Current.Cadence.Previous.Authority.AUTHORITY),'VRAM_Buffer1')
    offset=queue-1
    def view(m):
        native=T.peek(m,0,0x8000)
        return(bytes(value for at,value in enumerate(native)if not(3<=at<11 or 0x100<=at<0x1e1 or 0x2000<=at<0x5c00 or at==offset or queue<=at<queue+85)),
            tuple(map(bytes,m.ram)),tuple(m.rawtags),m.low_bank,tuple(m.chr_latches),m.upper,m.ppu_addr,m.toggle,m.buffer,m.ppuctrl)
    with T.context(),patch.object(T.W,'ControllerBus',Fixture.P.Bus64),patch.object(N,'NesMPU',Fixture.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Fixture.CurrentAuditCPU),patch.object(T.B.Profile,'normal_nmi',Fixture.P.normal_nmi):
        for name,row in roster.items():
            if name in done or names and name not in names:continue
            seed=T.Q.P.start(raw,name)
            assert N.get(seed,'CrossoverMenuIndex')==row['slot'],('Genuine initialized slot retained',name,N.get(seed,'CrossoverMenuIndex'),row['slot'])
            actual=N.get(seed,'SelectedCharacter');cases=[]
            for message in(0,1,0,1):
                pair=[]
                for candidate in(False,True):
                    m=N.fork(seed);m.bundle=dict(m.bundle,raw=image if candidate else raw)
                    N.put(m,FamilyMainCommit=1,NmiDisable=255,VRAM_Buffer1_Offset=0,NumberOfPlayers=0,CurrentPlayer=0)
                    N.invoke(m,'WriteGameText',a=message)
                    commands,end=packets(T.peek(m,queue,queue+85));pair.append((m,commands,end,view(m)))
                before,after=pair
                assert before[3]==after[3],(name,message,'Genuine warm nonname state')
                if message==0:
                    command=after[1][-1]
                    assert command[0:2]==(0x2041,17)and command[2][-1]==36 and words(command[2]).strip()==name,(name,actual,'Warm canonical name',after[1])
                    assert[p for p in before[1]if p[0]!=0x2043]==[p for p in after[1]if p[0]not in(0x2043,0x2041)],(name,'Warm nonname/palette commands')
                else:assert before[1:3]==after[1:3],(name,'Warm A1 exact')
                cases.append(dict(message=message,queue_bytes=after[2]+1))
                # Repeats use the genuine initialized state with this layer's
                # prior text call, including retained cold/warm ownership.
                seed=after[0];seed.bundle=dict(seed.bundle,raw=raw)
            q['rows'].append(dict(name=name,actual_initialized_raw=actual,retained_slot=row['slot'],cases=cases));done.add(name)
            checkpoint(q)
            print('CANONICAL_WARM '+json.dumps(dict(name=name,completed=len(done),expected=len(roster)),separators=(',',':')),flush=True)
    q.update(passed=done==set(roster),identities=len(done),actual_warm_calls=sum(len(r['cases'])for r in q['rows']),
        source_scope='Genuine current archive/menu/Start/initialized gameplay Main, then repeated typed nativeA0/A1 with real loaded actor/music state. Native actor/gameplay progression is root scope.')
    checkpoint(q);return q


def interrupts(raw,image,previous,checkpoint,names=None):
    """Actual first-lives A0 CPU/stack/maps; real vectors at changed heads."""
    T,N=Fixture.T,Fixture.N
    roster=Inventory.Current.Cadence.Previous.roster(raw)
    q=previous or dict(passed=False,rows=[]);done={r['name']for r in q['rows']}
    active={};captured={};recording=True
    def changed(point):
        tag,pc=point
        return tag==0x83 and PREFIX<=pc<PREFIX_END or tag==0xc2 and(WORKER+80<=pc<WORKER+96 or WORKER+100<=pc<WORKER_END)or tag==0xef and AUX<=pc<AUX_END
    class Bus(Fixture.P.Bus64):
        def __init__(self,*args,**kwargs):self.apu_watch=False;self.apu=[];super().__init__(*args,**kwargs)
        def __setitem__(self,at,value):
            if self.apu_watch and isinstance(at,int)and(0x4000<=at<=0x4017 or 0x5000<=at<=0x5015):self.apu.append((at,value&255))
            return super().__setitem__(at,value)
    def clone(c):
        z=N.NesMPU(memory=N.fork(c.memory),pc=c.pc);z.a,z.x,z.y,z.p,z.sp=c.a,c.x,c.y,c.p,c.sp;return z
    class CPU(Fixture.CurrentAuditCPU):
        def step(self):
            key=id(self.memory);point=T.point(self)
            if recording and key not in captured and point==(0x83,ENTRY)and self.a==0 and N.get(self.memory,'OperMode')==1:
                assert N.get(self.memory,'NmiDisable')&128 and N.get(self.memory,'FamilyMainCommit')==1
                T.clear(self.memory)
                returnword=self.memory[0x101+self.sp]+256*self.memory[0x102+self.sp]
                active[key]=dict(entry=clone(self),stop=((returnword+1)&65535,self.sp+2),cuts={},deep={})
                captured[key]=active[key]
            state=active.get(key)
            if recording and state is not None:
                if(self.pc,self.sp)==state['stop']:del active[key]
                else:
                    if changed(point)and point not in state['cuts']:state['cuts'][point]=clone(self)
                    mapping=tuple(self.memory.rawtags)
                    if mapping not in state['deep']or self.sp<state['deep'][mapping].sp:state['deep'][mapping]=clone(self)
            return super().step()
    def vector(c,kind):
        m=c.memory;T.clear(m);m.apu=[];m.apu_watch=True
        before=T.regs(c);live=T.peek(m,0x101+c.sp,0x200);smc=T.peek(m,0x15a,0x17b)
        text=T.peek(m,0x04af,0x0504)
        local=bytes(m[i]for i in(*range(3,11),0x5c19,*range(0x5dc7,0x5dcc)))
        getattr(c,kind)()
        for steps in range(300000):
            if(c.pc,c.sp)==(before[-1],before[-2]):break
            assert m[c.pc],('Actual name vector BRK',kind,T.point(c),c.sp)
            c.step()
        else:raise AssertionError(('Actual name vector bound',kind,T.point(c)))
        m.apu_watch=False
        assert T.regs(c)==before and T.peek(m,0x101+c.sp,0x200)==live,('Actual name raw/live frame',kind,before,T.regs(c))
        assert T.peek(m,0x15a,0x17b)==smc,('Actual name all33 SMC',kind,before)
        assert bytes(m[i]for i in(*range(3,11),0x5c19,*range(0x5dc7,0x5dcc)))==local,('Actual name live locals',kind,before)
        assert T.peek(m,0x04af,0x0504)==text,('Busy name text retained',kind,before)
        return tuple(m.apu),steps
    def finish(c,stop):
        for _ in range(300000):
            if(c.pc,c.sp)==stop:return T.peek(c.memory,0x04af,0x0504)
            assert c.memory[c.pc],('Name continuation BRK',T.point(c),c.sp)
            c.step()
        raise AssertionError(('Name continuation bound',T.point(c)))
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Fixture.P.normal_nmi):
        for name in roster:
            if name in done or names and name not in names:continue
            active.clear();captured.clear();recording=True
            seed=T.Q.P.start(image,name);recording=False
            states=list(captured.values());assert len(states)==1,(name,'One genuine first-lives A0 context',len(states))
            state=states[0];cuts=list(state['cuts'].values())+list(state['deep'].values())
            counts=Counter();minimum=min(c.sp for c in cuts)
            for pattern,queues in(('current',{}),('mixed_native_SFX',dict(Square1SoundQueue=128,Square2SoundQueue=32,NoiseSoundQueue=2))):
                plain=clone(state['entry']);N.put(plain.memory,**queues);expected_text=finish(plain,state['stop'])
                reference={}
                for kind in('nmi','irq'):
                    ref=clone(state['entry']);N.put(ref.memory,**queues)
                    if kind=='irq'and ref.p&4:continue
                    reference[kind]=vector(ref,kind)[0]
                for original in cuts:
                    for kind in('nmi','irq'):
                        if kind=='irq'and original.p&4:continue
                        c=clone(original);N.put(c.memory,**queues)
                        apu,_=vector(c,kind)
                        assert apu==reference[kind],(name,pattern,kind,T.point(original),'Ordered APU differs across name lifetime')
                        assert finish(c,state['stop'])==expected_text,(name,pattern,kind,T.point(original),'Complete name/palette continuation differs')
                        # The true screen producer is forced blank/busy: ISR
                        # must retain each partial/final foreground text byte.
                        counts[kind]+=1
            row=dict(name=name,passed=True,cuts=len(cuts),vectors=dict(counts),genuine_entry_SP=state['entry'].sp,minimum_foreground_SP=minimum,
                genuine_NmiDisable=N.get(state['entry'].memory,'NmiDisable'),genuine_FamilyMainCommit=N.get(state['entry'].memory,'FamilyMainCommit'),
                actual_changed_heads=len(state['cuts']),actual_mapping_deep_points=len(state['deep']))
            q['rows'].append(row);done.add(name);checkpoint(q)
            print('CANONICAL_ISR '+json.dumps(dict(name=name,completed=len(done),cuts=len(cuts),vectors=dict(counts),entry_SP=row['genuine_entry_SP'],minimum_SP=minimum),separators=(',',':')),flush=True)
    q.update(passed=done==set(roster),identities=len(done),vectors=dict(sum((Counter(r['vectors'])for r in q['rows']),Counter())),
        scope='Real first-lives A0 entry from actual current Main; real vectors at every reached changed head and deepest observed map tuple. Raw/live frames, all33SMC, liveR0..7/Arena/count and ordered current/mixedSFX APU intents. No imported all-score-state theorem.')
    checkpoint(q);return q


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--stage',choices=('layout','leaf','matrix','warm','interrupts'),default='layout');parser.add_argument('--names',nargs='*');args=parser.parse_args()
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw
    path=args.output/'receipt.json';outer=json.loads(path.read_bytes());old=outer.get('roster_canonical_names_1214',{})
    q=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),source_only=True,ROM_files=0,Mesen=False,
        program=program()[3],lease=lease(raw),changed_half_open=[[off(3,PREFIX),off(3,PREFIX_END)],[off(3,ENTRY),off(3,ENTRY)+3],[off(66,WORKER),off(66,WORKER_END)],[off(111,AUX),off(111,AUX_END)]],
        inverse_exact=True,CHR_unchanged=image[1048592:]==raw[1048592:],stages=old.get('stages',{})if old.get('parent_SHA256')==H(raw)and old.get('candidate_SHA256')==H(image)and old.get('source_SHA256')==H(Path(__file__).read_bytes())else{},qualified=False)
    outer['roster_canonical_names_1214']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    if args.stage=='leaf':q['stages']['leaf']=leaf_proof(raw,image);save()
    if args.stage=='matrix':q['stages']['matrix']=matrix(raw,image);save()
    if args.stage in('warm','interrupts'):
        def checkpoint(stage):q['stages'][args.stage]=stage;save()
        function=warm if args.stage=='warm'else interrupts
        q['stages'][args.stage]=function(raw,image,q['stages'].get(args.stage),checkpoint,args.names);save()
    print('CANONICAL_NAME_STAGE '+json.dumps(dict(stage=args.stage,parent=q['parent_SHA256'],candidate=q['candidate_SHA256'],program=q['program']),separators=(',',':')),flush=True)


if __name__=='__main__':main()
