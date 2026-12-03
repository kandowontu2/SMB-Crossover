"""Retired native stack ownership lemma for the WWF empty prefix.

No ROM/receipt writer. Cells01BE..01C5 are retired history, not promised zero
or overwritten by the measured continuation. Existing valid-frame and typed
initialized-pointer contracts remain the admission boundary.
"""
from hashlib import sha256
from pathlib import Path
import re
import ast

import check_shared_wwf_proxy_consumers_1203 as Consumers
import check_shared_wwf_proxy_isr_1203 as ISR
from sonic_sms_relocated_core_1110 import expression
import check_shared_tail_residency_1130 as Residency

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
CELLS=tuple(range(0x1be,0x1c6))
READS={'lda','ldx','ldy','adc','sbc','and','ora','eor','cmp','cpx','cpy','bit','asl','lsr','rol','ror','inc','dec'}
OPS=re.compile(r'^\s*(?:(?:[\w.@]+|::[\w.@]+|):\s*)?([a-z]{3})\s*(.*?)\s*$',re.I)
LITERAL=re.compile(r'^\$([0-9a-f]{1,4})(?:\s*,\s*([xy]))?$',re.I)
REFERENCES=('wwf_native_proxy_lab_v1.s','wwf_hogan_runtime_v13.s','wwf_roster_native_support_v1.s',
    'karnov_cache_resident_1101_v1.inc','karnov_ladder_native_1113.s',
    'contra_force_a2_router_v7.s','ff_fx_world_marker_v1.s','mini_mario_direct_native_1103.s','steve_armor_packet_1113.s',
    'mini_fireball_art_1108.s','native_enemy_offscreen_edge_1110.s','mini_native_descriptor_1110.s')


def frame_census():
    files=sorted(p for p in(ROOT/'src').rglob('*')if p.suffix in('.s','.inc'))
    files += [ROOT/'tools/reference'/name for name in REFERENCES]
    rows=[];unknown=[];direct=[];txs=[];bindings={}
    for path in files:
        text=path.read_text();key=path.relative_to(ROOT).as_posix();bindings[key]=H(path.read_bytes())
        rel={'a':None,'x':None,'y':None};constant={'a':None,'x':None,'y':None};carry=None
        for ln,line in enumerate(text.splitlines(),1):
            code=line.split(';',1)[0].strip()
            if code.startswith(('.else','.elseif','.endif')):
                rel={'a':None,'x':None,'y':None};constant={'a':None,'x':None,'y':None};carry=None
            if code.startswith(('.proc ','.macro '))or re.match(r'^(?:[\w.@]+|::[\w.@]+|):',code):
                rel={'a':None,'x':None,'y':None};constant={'a':None,'x':None,'y':None};carry=None
            m=OPS.match(code)
            if not m:
                if code and not code.startswith('.')and ':'not in code and '='not in code:
                    rel={'a':None,'x':None,'y':None};constant={'a':None,'x':None,'y':None};carry=None
                continue
            op,arg=m[1].lower(),m[2].strip().lower();literal=LITERAL.match(arg)
            if op in READS and literal:
                at=int(literal[1],16);index=literal[2]
                if at<0x2000:
                    base=at&0x7ff
                    if index is None and base in CELLS:direct.append((key,ln,op,arg))
                    if index and 0x100<=base<=0x1c5:
                        offset=rel[index]
                        row=dict(path=key,line=ln,op=op,operand=arg,index_from_live_SP=offset,
                            effective_above_live_SP=None if offset is None else base-0x100+offset)
                        if offset is not None and base-0x100+offset>=1:rows.append(row)
                        elif base<0x17b:
                            unknown.append(row)
                        else:unknown.append(row)
            if op=='tsx':rel['x']=0;constant['x']=None
            elif op in('txa','tya','tax','tay'):
                dest,src={'txa':('a','x'),'tya':('a','y'),'tax':('x','a'),'tay':('y','a')}[op]
                rel[dest]=rel[src];constant[dest]=constant[src]
            elif op in('inx','dex','iny','dey'):
                reg=op[-1];delta=1 if op.startswith('in')else-1
                if rel[reg]is not None:rel[reg]+=delta
                if constant[reg]is not None:constant[reg]=(constant[reg]+delta)&255
            elif op in('pha','php','phx','phy','pla','plp','plx','ply'):
                delta=1 if op.startswith('ph')else-1
                for reg in rel:
                    if rel[reg]is not None:rel[reg]+=delta
                if op=='pla':rel['a']=constant['a']=None
                if op=='plx':rel['x']=constant['x']=None
                if op=='ply':rel['y']=constant['y']=None
                if op=='plp':carry=None
            elif op=='clc':carry=0
            elif op=='sec':carry=1
            elif op=='adc'and arg.startswith('#'):
                try:value=int(arg[1:].replace('$','0x'),0)
                except ValueError:value=None
                if value is not None and carry==0:
                    if rel['a']is not None:rel['a']+=value
                    if constant['a']is not None:constant['a']=(constant['a']+value)&255
                else:rel['a']=constant['a']=None
                carry=None
            elif op in('lda','ldx','ldy'):
                reg=op[-1];rel[reg]=None
                try:constant[reg]=int(arg[1:].replace('$','0x'),0)if arg.startswith('#')else None
                except ValueError:constant[reg]=None
            elif op=='txs':
                txs.append(dict(path=key,line=ln,X_from_live_SP=rel['x'],constant_X=constant['x']))
            elif op in('jsr','rts','rti','jmp'):
                rel={'a':None,'x':None,'y':None};constant={'a':None,'x':None,'y':None};carry=None
            elif op in('and','ora','eor','sbc','asl','lsr','rol','ror'):
                if op in('and','ora','eor','sbc')or not arg or arg=='a':rel['a']=constant['a']=None
                if op in('sbc','asl','lsr','rol','ror'):carry=None
            elif op=='adc':rel['a']=constant['a']=None;carry=None
            elif op in('cmp','cpx','cpy')or op.startswith('b'):carry=None
    return dict(frame_readers=rows,unclassified=unknown,direct_pending_reads=direct,TXS=txs,bindings=bindings)


def special_frames(raw,census):
    mini=(ROOT/'tools/reference/mini_mario_direct_native_1103.s').read_text()
    assert 'tsx\n lda $0105,x\n sta CurrentC\n sta $5116\n ldy #4\n jmp MiniDirectResult' in mini
    assert 'lda $0101,x\n sta $0105,x\n inx\n dey\n bne @result\n txs' in mini
    wf=(ROOT/'tools/reference/wwf_hogan_runtime_v13.s').read_text()
    assert 'tsx\n ldy #0\n:lda $0101,x\n sta WfDetachedFrame,y\n inx\n iny\n cpy #21\n bcc :-\n dex\n dex\n txs' in wf
    allowed={('tools/reference/mini_mario_direct_native_1103.s',131):(1,4),
             ('tools/reference/wwf_hogan_runtime_v13.s',723):(1,21)}
    assert {(r['path'],r['line'])for r in census['unclassified']}==set(allowed),census['unclassified']
    loops=[]
    for row in census['unclassified']:
        assert row['operand']=='$0101,x'
        loops.append(dict(row,classification='Exact bounded live-frame copy',
            effective_above_live_SP=list(allowed[row['path'],row['line']])))
    steve=(ROOT/'tools/reference/steve_armor_packet_1113.s').read_text()
    assert 'StevePacketCold:\n    tsx\n    stx ColdStack' in steve
    assert 'ColdBad:\n    ldx ColdStack\n    txs' in steve
    assert steve.count('stx ColdStack')==1 and steve.count('ldx ColdStack')==1
    assert 'ColdStack: .byte 0' in steve
    return dict(passed=True,loops=loops,
        TXS_cases=[dict(path='src/reset.s',effect='LDXFF resets to maximumSP; no lowering'),
          dict(path='src/rogue_dawn_host_bridge.s',effect='After three PLA, copies output into six dead entrybytes, then TSX-derived +6; currentSP raises3/net6'),
          dict(path='tools/reference/wwf_hogan_runtime_v13.s',effect='Copies21 livebytes, INX21/DEX2/TXS raisesSP19; saved frame is pushed back before return consumption'),
          dict(path='tools/reference/karnov_cache_resident_1101_v1.inc',effect='Copies four child outputbytes over inputframe, TSX+4/TXS discards child copies'),
          dict(path='tools/reference/contra_force_a2_router_v7.s',effect='Moves five livebytes up1, INX/TXS discards oldC'),
          dict(path='tools/reference/ff_fx_world_marker_v1.s',effect='Moves four livebytes up1, INX/TXS discards onecontextbyte'),
          dict(path='tools/reference/mini_mario_direct_native_1103.s',effect='Copies four live outputbytes, INX4/TXS discards temporarycopies'),
          dict(path='tools/reference/steve_armor_packet_1113.s',effect='ColdStack was captured at this live coldentry, before nested calls/pushes; failure only abandons their deeperframes. No reuse across returned coldcalls.')],
        stored_SP_contract='Snapshots are captured inside the current dynamic frame. Existing Karnov detached-SP ancestry CF:B8B5 is unchanged; no frame-eliding change is applied there. Owner changes do not make a stale detached frame a callable frame: selected-code/header admission and fresh active-call capture remain required.',
        marker_contract='Literal01F9/01FA Main/SFC markers lie outside01BE..01C5. They do not turn lower retiredbytes into data.',
        SMC_contract='The exact existing33-byte015A..017A image and its five scoped mutable slots are below the retired interval.')


def pointer_complement(raw):
    def span(tag,pc,n,digest):
        at=16+(tag&127)*8192+(pc&8191);code=raw[at:at+n]
        assert H(code)==digest,(tag,pc,n,H(code));return dict(tag=tag,PC=pc,bytes=n,SHA256=digest)
    spans=[span(0xe1,0xc410,112,'0879803281965670d884e24c91c4ace5b3fdfb794cd961a7884929e83646f5e3'),
        span(0xa1,0xbf00,20,'cd8290399e82fe0865845bababa081f95485a7fa19b9085f3d33e8556f3fb996'),
        span(0xd4,0xbf00,25,'8b6ea22550524e641eb8eee7d2bac94e019a14b111bbbba5a46a8e830f8c0644'),
        span(0xda,0xb705,62,'e53fd80ae1830535941c855587961daf4df66eab063d31c7651186a53bff82c8'),
        span(0xda,0xbe20,26,'2bbc5de43edcb85d91c0b8f3359caa60a62778c18f0608d21f4fad80064122a6')]
    descriptor_rows=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            bank,high=raw[bo+i],raw[ho+i]
            assert 0xaf<=high<=0xbf
            descriptor_rows.append((kind,i,bank,high))
    assert len(descriptor_rows)==224
    assert {bank for kind,i,bank,high in descriptor_rows if bank<128}=={33,84,90}
    get=lambda bank,pc,n:raw[16+bank*8192+(pc&8191):16+bank*8192+(pc&8191)+n]
    roots=[a|b<<8 for a,b in zip(get(126,0x8128,20),get(126,0x813c,20))]
    assert roots==[0x04af,0x8152,0x8176,0x819a,0x81be,0x04ae,0x0504,0x0504,0x81fa,0x81e2,
            0x81ea,0x81f2,0x8202,0x8216,0x822a,0x8256,0x826d,0x828c,0x829d,0xad28]
    return dict(passed=True,actual_RDA_thunk_spans=spans,RDA_descriptor_rows=descriptor_rows,
        RDA='224 source descriptor rows publish A-window highsAF..BF. Positive33/84/90 tags pass OR80/map5115 then the bound BF00/B705 thunks; source reads useY0 or immutableBF14+Y<36. VirtualROM pointer domain80..BF and relocated SRAMstate are not nativepage1.',
        VRAM_roots=[0x04af,0x8152,0x8176,0x819a,0x81be,0x04ae,0x0504,0x0504,0x81fa,0x81e2,
            0x81ea,0x81f2,0x8202,0x8216,0x822a,0x8256,0x826d,0x828c,0x829d,0xad28],
        VRAM_extra='04D9/04BA+X<=05B9/07E0 are initialized nativeVRAM queues; ROM81BE is not the native01BE mirror.',
        WWF='Frozen initialized ReadMapped21e6 proves5009 source reads physicalA714..BFA6 in privateRAM1. Proxy/actor RAM is relocated in banks2/3; original source offsets01xx are C1xx/other privateview offsets, not nativeCPUpage1.',
        source_domain='Existing initialized music/SFX/VRAM/virtualROM/source-RAM domains only; not arbitrary corrupt pointers or rawprivate interior calls.')


def indexed_data(bundle,census):
    defs={name:int(q['val'],0)for name,q in bundle['syms'].items()}
    # These are source producer/loop bounds, not arbitrary-index assumptions.
    bounds={'CurrentCHRBank':3,'ShellChainCounter':5,'FloateyNum_Control':6,
        'FloateyNum_Timer':6,'FloateyNum_X_Pos':6,'FloateyNum_Y_Pos':6,
        'DigitModifier':5,'DigitModifier-1':6,'Square1SoundBuffer':3,
        'Fireball_Y_Position':1,'Block_Y_Position':1,'Block_Y_Position+2':1,
        'Bubble_Y_Position':2,'Misc_Y_Position':8,'SavedJoypadBits':1,'SavedJoypad2Bits':0}
    frame={(r['path'],r['line'])for r in census['frame_readers']+census['unclassified']}
    rows=[];unresolved=[];forced=[]
    for key in census['bindings']:
        path=ROOT/key
        for ln,line in enumerate(path.read_text().splitlines(),1):
            m=OPS.match(line.split(';',1)[0].strip())
            if not m or m[1].lower()not in READS:continue
            a=re.match(r'^(a:|z:)?(.+),\s*([xy])$',m[2].strip(),re.I)
            if not a or '('in a[2]:continue
            forced_mode=(a[1]or'').lower();expr=a[2].replace('::','').strip()
            if forced_mode:forced.append((key,ln,m[1],m[2]))
            try:base=expression(expr,defs)
            except (ValueError,KeyError,TypeError,SyntaxError,NameError,AssertionError):
                # Expanded .repeat address expressions (e.g. Sprite_Y+I*4)
                # are data/OAM/ROM accesses. Fail closed if any expansion
                # could reach the retired interval; do not ignore a lower
                # symbolic address merely because the small resolver lacks *.
                text=re.sub(r'\$([0-9a-f]+)',r'0x\1',expr,flags=re.I)
                try:
                    node=ast.parse(text,mode='eval')
                    assert all(isinstance(q,(ast.Expression,ast.BinOp,ast.UnaryOp,ast.Name,ast.Load,ast.Constant,
                        ast.Add,ast.Sub,ast.Mult,ast.FloorDiv,ast.Mod,ast.LShift,ast.RShift,ast.BitAnd,ast.BitOr,
                        ast.BitXor,ast.USub,ast.UAdd,ast.Invert))for q in ast.walk(node))
                    names={q.id for q in ast.walk(node)if isinstance(q,ast.Name)}
                    assert names<=set(defs)|{'I'}
                    code=compile(node,'source-array-address','eval')
                    values=[eval(code,{'__builtins__':{}},dict(defs,I=i))for i in(range(256)if'I'in names else(0,))]
                    assert all(not(0<=v<0x2000 and(v&0x7ff)<=max(CELLS)and(v&0x7ff)+255>=min(CELLS))for v in values),(key,ln,expr,'Expanded stack candidate')
                except (ValueError,KeyError,TypeError,SyntaxError,NameError,AssertionError):
                    known={name for name in re.findall(r'\b[A-Za-z_]\w*',expr)if name in defs and 0<=defs[name]<0x2000}
                    assert not known,(key,ln,expr,'Unresolved native-address expression',known)
                continue
            if base<0 or base>=0x2000 or(key,ln)in frame:continue
            native_base=base&0x7ff
            if native_base+255<min(CELLS)or native_base>max(CELLS):continue
            if forced_mode=='z:':maximum=255;kind='Explicit zero-page indexed wrap';endpoint=255
            elif expr in bounds:
                maximum=bounds[expr];kind='Bounded native data-array source producer';endpoint=native_base+maximum
            elif expr=='$e0'and key=='src/samus_audio.s':
                maximum=11;kind='Exact Save/Restore LDX11,DEX/BPL';endpoint=0xeb
            elif expr=='$c4'and key=='tools/reference/mini_fireball_art_1108.s':
                maximum=1;kind='Typed Mini fireball slot0/1 after native clipping/capacity';endpoint=0xc5
            elif expr in('__SMCCODE_RUN__','__SMCCODE_RUN__+0'):
                maximum=32;kind='Exact33-byte transport image';endpoint=0x17a
            else:
                unresolved.append((key,ln,m[1],expr,a[3],base));continue
            assert endpoint<min(CELLS),(key,ln,expr,endpoint)
            rows.append(dict(path=key,line=ln,op=m[1],operand=m[2],resolved_base=base,
                maximum_index=maximum,maximum_native_address=endpoint,classification=kind))
    assert not unresolved,unresolved
    return dict(passed=True,rows=rows,forced_absolute_or_zp_operands=forced,
        unclassified_lower_base_or_named_page1_reads=unresolved,
        source_bounds=dict(
            CHR='Celeste/RC loopsY0..3; currentRC callsY0/1; Rogue Y0/2/3; CurrentCHRBank147 reaches at most14A.',
            floatey='Main enemy loopX0..5; DrawFloatey LDX6/DEX/BPL; render preservesincomingX through three reads. MaximumTimer129+6=12F.',
            digits='GameTimerLastIndex2,PlayerCoinLastIndex1,PlayerScoreLastIndex5. EraseDigitModifiers X6 withbase130; all endpoints<=136.',
            shell='ObjectOffset isMain slot0..5; secondaryR1 decrements firstslot-1 to0 and originalObjectOffset isrestored before each shell access.',
            objects='Fireball slots0/1; bubble LDX2/DEX with BubbleCheck preservingX; blockslots0/1 plusbase+2; misc LDX8/DEX and empty-slotY6..8. UpperZP allend<=D5.',
            input='CurrentPlayer toggles EOR1 from initialization0. Native controller ROLDD,X has actualX0.',
            music='DriverMusicMixAudio startsY3 and DEY/BPL; mute/unmute neither writeY nor call another routine. 159+3=15C.',
            lower_literals='Bases<=BE cannot reach1BE even in absoluteindexed mode with255; a:R1,Y and a:Player_Y_Position,X are therefore unconditionally safe. HigherliteralE0,X isLDX11 bounded; C4,Y istypedtwo-slot Mini fireball. No general zero-page wrap is assumed for absolute,Y.'))


def qualify(raw,candidate=None):
    raw=ISR.C.current_parent(raw);image=ISR.C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    b=ISR.T.W.Symbols.bundle()
    allocated=sorted(set((int(q['start'],0),int(q['size'],0))for q in b['segs'].values()
        if q.get('name')in ('"SHORTRAM"','"SMCCODE"')))
    assert allocated==[(0x100,0x5a),(0x15a,0x21)]
    aliases=[(name,q['val'])for name,q in b['syms'].items()if 'seg'in q and 0x17b<=int(q['val'],0)<0x200]
    assert not aliases
    census=frame_census()
    assert not census['direct_pending_reads']
    frames=special_frames(raw,census)
    data=indexed_data(b,census)
    pointers=pointer_complement(raw)
    # Current public WfReturnC consumes its own19-byte saved context. The
    # older47-byte source template is not mistaken for current machine ABI.
    at=16+96*8192+(0xab25&8191)
    assert raw[at:at+6]==bytes.fromhex('babd130129fe')
    sourcepins={
      'src/game.s':'ce537bee52525815762b89d5e2a432aa10140bbadac28560344f18cf4c367dd6',
      'src/collision.s':'7304ebc7ede2084cca24e7352049238a6cca02429b8d99133b14b3bf7e6a5e91',
      'src/object.s':'1bd79585526d88aad2313c675c92b40c27d82d0c4b3f0597b995e6f9ed4acd9b',
      'src/screen_render.s':'70a9d0da08fda03760437132a922ca4196ddc41a8c1b5fc7ecefe547ca18041d',
      'src/level_tiles.s':'ccfeacb8766a401c1fee7ce70125c8c3981e002855345c68a468e0748b0d1ece',
      'src/metasprite_engine.s':'f328cab1c2a649317e0dbebe6c6dc892b27e105046acc0207e1c6a3ceaf00ebe',
      'src/memory.s':'943859a99c781171a5769aec8efbf18921e38a5a87e72262b41bc60997a28119',
      'src/music_drivers/driver_bhop.s':'c5d9cc4cccdf920027a6c88bf25da4e8ac9e70afc391ea0527061d4f773f241b',
      'src/music_drivers/bhop.s':'120bd4684529a456eeffdf6d520c03647109dc3c96c32c8eeda5ef5e7680d8f6'}
    for key,digest in sourcepins.items():assert H((ROOT/key).read_bytes())==digest,key
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),covered_retired_cells=list(CELLS),
        native_page1_allocations=allocated,native_allocated_aliases_in_retired_interval=aliases,
        source_frame_census=census,classified_special_frames_and_TXS=frames,
        lower_base_and_symbolic_indexed_data=data,initialized_indirect_data_and_transitions=pointers,
        expression_frame_peeks='Current19-byte WfReturnC is actual TSX/LDA0113,X; the47-byte template uses0100+WF_SAVED_P,X above its own full saved frame. ReturnC/SaveOwner/SaveRuntime offsets are frame-relative, not data aliases for retiredpage1.',
        other_consumers='Native IRQ indirect IrqPointer is allocated below017A; SFC opcode/operands are015A..017A. Initialized indirect code targets are ROM/private valid code. Native4014 DMA uses exact page2 A902/STA4014 controller publisher; DMC fetches C000..FFFF, not nativepage1.',
        stack_induction='At retirement cells are below actualSP. PHA/PHP/JSR/IRQ/NMI write before loweringSP; PLA/PLP/RTS/RTI and authenticated frame peeks read above liveSP. Frame-discard TXS raisesSP; detached frame restoration pushes/writes its saved image before consuming it. Under the retained non-wrapped valid-frame contract no first read of a retired cell precedes a write.',
        scope='Existing admitted non-wrapped valid hardware/frame ABI plus initialized native object/VRAM/music/virtualROM pointers. No arbitrary corrupt indices/pointers, rawinteriorentry, stackunderflow or stale detached-frame reuse is admitted.',
        observed_history='Original ISR remaining_unread values remain verbatim; these cells are not claimed already overwritten or byte-identical.',
        source_SHA256={**census['bindings'],**sourcepins,Path(__file__).resolve().relative_to(ROOT).as_posix():H(Path(__file__).read_bytes()),
            Path(Residency.__file__).resolve().relative_to(ROOT).as_posix():H(Path(Residency.__file__).read_bytes()),
            'smb1base-mmc5-expanded.cfg':H((ROOT/'smb1base-mmc5-expanded.cfg').read_bytes())})
