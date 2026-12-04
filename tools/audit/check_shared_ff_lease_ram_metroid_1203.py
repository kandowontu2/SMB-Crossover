"""Read-only Metroid initialized pointer complement for the RAM audit.

No CPU execution, RAM allocation or image writer. The supported song roots
are bound to the actual host selector and SoundTest producers. An unsupported
simultaneous underwater-area/event request is reported separately, never
quietly converted into a ROM-pointer assumption.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import ctypes
import json
import os
import re

import check_shared_ff_lease_ram_domains_1203 as D
from sonic_sms_relocated_core_1110 import expression

ROOT=D.ROOT
H=lambda x:sha256(x).hexdigest()
CELLS=D.CELLS
SOURCE=ROOT/'.upstream/metroid/Source_Files'
HOST_PINS={
 'SamusAudioInit':(37,'800a59c515538f2072dce55fc12cb826dfc046ecea4b515f87003e02eb1a7d35'),
 'SamusAudioUpdate':(718,'987e2de5c5d0c9cb4192ab3d9d6dddd843297b0cef0aadb08a67d8c2a1028bdc'),
 'SamusAudioSfxScans':(38,'6557930368ad350a64f06b2d553d4a6eea9125747c2d114a281a021ba6dcdc59'),
 'GuestMetroidStoreIndirectY':(28,'c8a8c0f45110014c691faa08fa0ddab03d334815b833f9cd6f00ad142b3b3a4f'),
 'SoundTestAudioTick':(222,'255638b82f8bf5d98453d808779a2a959cb17fdecec588222c67b078b64fa282'),
 'SoundTestReset':(178,'e424fcdd03c1d648b4fda77d9d96b6e2dffecb301a3e19e190db97efe27669f7')}
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
EXPECTED_INDIRECT=[
 (0xb384,'LDA','($E2),Y'),(0xb386,'STA','($E0),Y'),
 (0xb4c8,'LDA','($E4),Y'),(0xb4d3,'LDA','($E4),Y'),
 (0xb4ef,'LDA','($E0),Y'),(0xb4f4,'LDA','($E0),Y'),
 (0xba69,'LDA','($EC),Y'),(0xbae2,'LDA','($E6),Y'),
 (0xbb3d,'LDA','($E6),Y')]
EXPECTED_POINTER_WRITERS=[
 (0xb376,'STA','$E0'),(0xb37a,'STA','$E1'),(0xb37c,'STY','$E2'),
 (0xb380,'STA','$E3'),(0xb4c0,'STX','$E4'),(0xb4c4,'STY','$E5'),
 (0xb4ca,'STA','$00E0,Y'),(0xb4f1,'STA','$E2'),(0xb4f6,'STA','$E3'),
 (0xba5f,'STA','$EC'),(0xba64,'STA','$ED'),
 (0xbac8,'STA','$E6'),(0xbacd,'STA','$E7')]
ADMITTED={1:(1,7,8,9),2:(4,),4:(3,)}


def instructions(text):
    return {
        int(m[1],16):(m[2],m[3].strip()) for m in re.finditer(
        r'^L([A-F0-9]{4}):\s*\*?\s*([A-Z]{3})\s*([^;\n]*)',text,re.M)
        if 0xb200<=int(m[1],16)<0xc000 and m[2] in {v[0] for v in D.MPU.disassemble}}


def safe(pointer):
    return D.any_index_safe(pointer,CELLS)


def original_operand(arg,aliases):
    return expression(arg.split(',')[0].strip(),aliases)


def water_admission(raw,bundle,bindings):
    """Existing native initialized area/mode ABI, not arbitrary queue pairs."""
    w=D.Base.Readers.C.Study.T.W
    paths=['src/game.s','src/player.s','src/collision.s','src/object.s','src/level_tiles.s',
        'src/common.s','src/bill_native_rare.s','src/level_variants.s','src/guest_injury.s',
        'src/samus.s','src/megaman_death.s','src/roster.s','src/reset.s']
    texts={name:(ROOT/name).read_text() for name in paths}
    for name in paths:bindings[(ROOT/name).resolve().as_posix()]=H((ROOT/name).read_bytes())
    game=texts['src/game.s'];level=texts['src/level_tiles.s']
    # These are the only two actual native near callers, not historical DBG
    # references. Secondary setup returns; ordinary star expiry is GameCore.
    addr=w.address(bundle,'GetAreaMusic');needle=b'\x20'+addr.to_bytes(2,'little')
    native=D.get(raw,126,0x8000,8192)
    callers=[0x8000+i for i in range(len(native)-2) if native[i:i+3]==needle]
    assert callers==[0x845e,0x878e],callers
    assert game.count('jsr GetAreaMusic')==2
    assert 'jsr GetAreaMusic          ;load proper music into queue\n  inc Sprite0HitDetectFlag' in game
    assert '.word SecondaryGameSetup\n  .word GameCoreRoutine' in game
    assert '.word TitleScreenMode\n  .word GameMode\n  .word VictoryMode\n  .word GameOverMode' in game
    assert 'cmp #$04\n      bne NoChgMus' in game
    assert 'jsr GetAreaMusic       ;to re-attain appropriate level music' in game
    # Water row roots are the actual current low/high pointer table entries.
    defs={k:int(v['val'],0) for k,v in bundle['syms'].items()}
    assert defs['FlagpoleFlagObject']==0x30 and defs['USE_SMB2J_FEATURES']==0
    # Discover the water count from the actual installed loader's partition,
    # rather than assuming that every retained campaign uses SMB1's3streams.
    area_partition=D.symbol(raw,bundle,'AreaDataHOffsets',4)
    enemy_partition=D.symbol(raw,bundle,'EnemyAddrHOffsets',4)
    assert area_partition==bytes.fromhex('0003191c')
    assert enemy_partition==bytes.fromhex('1f061c00')
    count=w.address(bundle,'AreaDataAddrHigh')-w.address(bundle,'AreaDataAddrLow')
    enemy_count=w.address(bundle,'EnemyDataAddrHigh')-w.address(bundle,'EnemyDataAddrLow')
    assert count==enemy_count==34
    assert area_partition[1]-area_partition[0]==count-enemy_partition[0]==3
    loader=D.symbol(raw,bundle,'GetAreaDataAddrs',146)
    assert H(loader)=='768ad463a9e38f3a84be1db418452d6209c424744843a1781496054ffe54691a'
    # HpLoadArea was shifted relative to the oldDBG. Locate its actual native
    # farcall + complete save/restore wrapper, not a stale symbol's52Bsuffix.
    hp=bytes.fromhex('8d6a01a9008d6c01a9a08d6d01a982205a0108488a489848a200b50348e8e00890f82099aba207689503ca10fa68a868aa682860')
    prg=raw[16:16+128*8192]
    matches=[i for i in range(len(prg)-len(hp)+1) if prg[i:i+len(hp)]==hp]
    assert matches==[26*8192+0xb65]
    area=[]
    for kind in('L','E'):
        for number in(1,2,3):
            name=f'{kind}_WaterArea{number}';tail=level.split(name+':',1)[1]
            end=re.search(r'^\w+:',tail,re.M)
            if end:tail=tail[:end.start()]
            cells=[]
            for row in re.findall(r'^\s*\.byte ([^;\n]+)',tail,re.M):
                cells.extend(int(v.strip()[1:],16) for v in row.split(','))
            terminator=0xfd if kind=='L' else 0xff;cells=cells[:cells.index(terminator)+1]
            at=w.location(bundle,name);assert raw[at:at+len(cells)]==bytes(cells),name
            if kind=='L':
                assert (len(cells)-3)%2==0
                objects=list(zip(cells[2:-1:2],cells[3:-1:2]))
                # Flagpole is rowD smalltype1 or rowF largetype5. Axe/type2
                # cannot switch to victory either. Other rows are data.
                assert not[(a,b) for a,b in objects if
                    a&15==13 and b&0x40 and b&0x3f in(1,2) or
                    a&15==15 and b&0x70==0x50]
                lo=D.symbol(raw,bundle,'AreaDataAddrLow',3)
                hi=D.symbol(raw,bundle,'AreaDataAddrHigh',3)
                ptr=lo[number-1]|hi[number-1]<<8
                assert ptr==w.address(bundle,name)
                parsed=dict(object_count=len(objects),flagpole_or_axe=0)
            else:
                i=0;ids=[]
                while cells[i]!=0xff:
                    row=cells[i]&15
                    if row not in(14,15):ids.append(cells[i+1]&0x3f)
                    i+=3 if row==14 else 2
                assert i==len(cells)-1 and 0x30 not in ids
                lo=D.symbol(raw,bundle,'EnemyDataAddrLow',34)
                hi=D.symbol(raw,bundle,'EnemyDataAddrHigh',34)
                assert lo[30+number]|hi[30+number]<<8==w.address(bundle,name)
                parsed=dict(parsed_enemy_ids=ids,flagpole_flags=0)
            area.append(dict(name=name,PC=w.address(bundle,name),bytes=len(cells),SHA256=H(bytes(cells)),**parsed))
    # Current level-column changes select named nonwater areas only.
    variant=texts['src/level_variants.s'].split('Scan:',1)[0]
    selected=[int(v,16) for v in re.findall(r'cmp #\$([0-9a-fA-F]{2})',variant)]
    assert selected==[0x40,0x41,0x31,0x23,0x27,0x20,0x2c,0x61]
    assert not set(selected)&{0,1,2}
    assert 'cmp #FlagpoleFlagObject' in game and 'lda #$05\n' in game
    assert 'lda #EndOfLevelMusic\n  sta EventMusicQueue' in texts['src/player.s']
    assert 'lda #TimeRunningOutMusic\n  sta EventMusicQueue' in game
    assert 'sta EventMusicQueue' not in texts['src/samus.s']
    assert 'lda #1\n  sta MmDeathPit\n  sta EventMusicQueue' in texts['src/megaman_death.s']
    assert '.proc SetupVictoryMode' in game and 'lda #EndOfCastleMusic' in game
    assert '.proc SetupGameOver' in game and 'lda #GameOverMusic' in game
    assert 'sta EventMusicQueue' in texts['src/roster.s']
    assert 'cmp #CHARACTER_LINK' in texts['src/roster.s']
    assert 'cmp #CHARACTER_RYU' in texts['src/roster.s']
    assert 'cmp #CHARACTER_SIMON' in texts['src/roster.s']
    assert 'inc NmiSkipped' in texts['src/reset.s'] and 'jsr AudioUpdate' in texts['src/reset.s']
    assert 'ldy #<SecondaryMsgCounter' in game and 'jsr InitializeMemory' in game
    assert 'cpx #$01' in texts['src/reset.s'] and 'sta (InitializeMemoryRAMLo),y' in texts['src/reset.s']
    return dict(passed=True,scope='Genuine initialized native area/mode/control-flow for SelectedSamus2, with the original valid level and object ID domains. This is not a raw queue-injection API theorem.',
        current_GetAreaMusic_near_callers=callers,actual_water_data=area,nonwater_level_override_selector=selected,
        authoritative_current_campaign=dict(AreaDataHOffsets=area_partition.hex(),EnemyAddrHOffsets=enemy_partition.hex(),
            total_area_records=count,total_enemy_records=enemy_count,discovered_water_records=3,
            GetAreaDataAddrs_PC=0xa000,GetAreaDataAddrs_bytes=146,GetAreaDataAddrs_SHA256=H(loader),
            actual_HpLoadArea=dict(physical_bank=26,PC=0xab65,bytes=len(hp),SHA256=H(hp)),
            USE_SMB2J_FEATURES=0,
            scope='The current authoritative area-loader chain calls the native34-record tables directly; itswater partition is exactly3records. SMB2J/AllNightNippon additional campaign engines are not installed in this exact image. Historical private frontends/references are not runtimelevel sources. This proof must be regenerated if a campaign, loader, table, nativevalidobject domain or authored level overlay changes.'),
        clauses=[
            'SecondaryGameSetup publishes area music as its only mode task and returns; it does not execute GameCore in that Main.',
            'The other GetAreaMusic caller is star expiry in GameCore. Samus does not publish an extra event from its private movement/weapon source.',
            'In a water GameCore, injury/pit/pipe/timeout requests are Death1,Silence80 orHurry40; these do not forcebank1 while keepingarea08.',
            'The remaining same-GameCore event is EndOfLevel4. It requires the flagpole/engine4→5 lineage. All actualwater object/enemy streams exclude flagpole and axe; current authored level-column overlays do not selectwater.',
            'InitializeArea callsInitializeMemory beforeloadingnewarea; nativeEnemy_ID data is cleared, so anoldflagpole cannot survivefromthepreviousarea.',
            'GameOver/Victory non-death events are separate mode tasks, so they do not share the GetAreaMusic GameCore/secondary-setup task.',
            'Both normal and busy NMI runAudioUpdate; SamusAudioUpdate clearsArea/Event queues on every exit includingmute/pause. A catchup Main requires an interveningNMI (NmiSkipped change), so requests do not carry across these separate mode tasks.',
            'SoundTest has its own explicitGround1 event priming and reset; it never combinesWater2 with anevent request.'],
        excluded='Arbitrary externally supplied queue pairs, corrupted object IDs, forced engine5 inwater, or jumping into a mode task without its source transition are not existing initialized gameplay/audio ABI.')


def qualify(raw):
    raw=bytes(raw);assert H(raw)==D.Base.Lifetime.CURRENT
    assert H(Path(D.__file__).read_bytes())=='0269672497b65fd60db9398b1817f3f3dcc4aad0f7c626245adeae989f43e139'
    w,bundle=D.symbols();defs={k:int(v['val'],0) for k,v in bundle['syms'].items()}
    bindings={};fresh=D.Base.metroid(raw,bundle,bindings)
    assert H(Path(D.Base.__file__).read_bytes())==D.BASE_SHA
    for p in(Path(__file__),Path(D.__file__),Path(D.Base.__file__),ROOT/'src/samus_audio.s',ROOT/'src/guest_audio.s',
              ROOT/'src/sound_test.s',ROOT/'src/sound_test_tables.inc',ROOT/'tools/prepare_guest_audio.py',
              ROOT/'tools/reference/import_samus_audio.py'):
        bindings[p.resolve().as_posix()]=H(p.read_bytes())
    host=[]
    for name,(n,digest) in HOST_PINS.items():
        at=w.location(bundle,name);code=raw[at:at+n];assert H(code)==digest,(name,H(code))
        host.append(dict(name=name,PC=w.address(bundle,name),bytes=n,SHA256=digest))
    aliases={k:int(v,16) for k,v in re.findall(r'^\.alias\s+(\w+)\s+\$([0-9A-Fa-f]+)',
        (SOURCE/'Metroid_Defines.asm').read_text(),re.M)}
    assert [aliases[k] for k in('SQ1VolumeCntrl','SQ2VolumeCntrl','SQ1LowBaseByte','NseHighBaseByte')]==[0x62e,0x62f,0x630,0x637]
    assert defs['SmAudioRam']>=0x6000 and defs['PipeIntroMusic']==0x20 and defs['Silence']==0x80
    bank_rows=[]
    for bank in(0,1,2,4,5):
        path=SOURCE/f'Bank{bank:02d}.asm';text=path.read_text();heads=instructions(text)
        pointer_aliases={k:f'${v:02X}' for k,v in aliases.items() if v in tuple(range(0xe0,0xe8))+(0xec,0xed)}
        def canonical(arg):
            return re.sub(r'\b[A-Za-z_]\w*\b',lambda m:pointer_aliases.get(m[0],m[0]),arg)
        at=w.location(bundle,f'MetroidAudio{bank}');code=raw[at:at+8192]
        rd=lambda pc,n:code[pc-0xa000:pc-0xa000+n]
        indirect=[(pc,op,canonical(arg)) for pc,(op,arg) in heads.items() if '(' in arg and op in D.MEMORY]
        assert indirect==EXPECTED_INDIRECT,(bank,indirect)
        pointer_writers=[];field_writers=[]
        for pc,(op,arg) in heads.items():
            if op not in WRITES or not arg or arg=='A' or '(' in arg:continue
            try:address=original_operand(arg,aliases)
            except (ValueError,KeyError,SyntaxError,NameError,AssertionError):continue
            if address in range(0xe0,0xe8) or address in(0xec,0xed):pointer_writers.append((pc,op,canonical(arg)))
            if address<=0x637 and address+(255 if ',' in arg else 0)>=0x62e:
                field_writers.append((pc,op,arg,address))
        assert pointer_writers==EXPECTED_POINTER_WRITERS,(bank,pointer_writers)
        assert [q[0] for q in field_writers]==[0xbaf9,0xbb07,0xbb0a,0xbb2e,0xbb4e,0xbb56,0xbf2f],(bank,field_writers)
        # Channel loops bound X to0..3 (period output uses0/4/8/12).
        # Only the13-byte initialized header copy reaches volume/base fields.
        bounded={0xbaf9:3,0xbb07:3,0xbb0a:3,0xbb2e:3,0xbb4e:12,0xbb56:12,0xbf2f:12}
        for pc,op,arg,address in field_writers:
            if pc!=0xbf2f:assert address+bounded[pc]<0x62e
        assert heads[0xbab5]==('CMP','#$04') and heads[0xbac3]==('ASL','')
        assert heads[0xbb46]==('LDX','ThisSoundChannel')
        assert heads[0xbf35]==('CMP','#$0D') and heads[0xbf2f]==('STA','NoteLenTblOffset,X')
        assert heads[0xbad2][0]=='BEQ' # zero channel high suppresses allE6reads
        assert heads[0xba44][0]=='BEQ' # volume0 suppresses ECread
        assert heads[0xba37]==('LDX','#$00') and heads[0xba3c]==('INX','')
        assert rd(0xb386,3)==b'\x20'+defs['GuestMetroidStoreIndirectY'].to_bytes(2,'little')
        # SFX records are actual five-byte roots, not all raw byte lookalikes.
        sfx=[]
        for low in range(0x89,0xb7,5):
            record=rd(0xb200+low,5);table=int.from_bytes(record[:2],'little');nxt=int.from_bytes(record[2:4],'little')
            assert safe(table) and 0xb200<=table<0xc000 and 0xb200<=nxt<0xc000
            targets=[int.from_bytes(rd(table+i*2,2),'little') for i in range(8)]
            assert all(v in heads for v in targets) and nxt in heads
            sfx.append(dict(record=0xb200+low,table=table,default=nxt,channel=record[4],targets=targets))
        assert len(sfx)==10
        volume=[int.from_bytes(rd(0xbcb0+2*i,2),'little') for i in range(5)]
        assert all(safe(v) and 0xbc00<=v<0xc000 for v in volume)
        music=[]
        for index in ADMITTED.get(bank,()):
            offset=rd(0xbbfa+index,1)[0];header=rd(0xbd31+offset,13)
            controls=list(header[3:5]);pointers=[int.from_bytes(header[j:j+2],'little') for j in range(5,13,2)]
            assert all(0<=v<=5 for v in controls)
            assert all(p==0 or 0xb000<=p<0xc000 and safe(p) for p in pointers)
            if header[1]:
                flag={1:0x40,7:1,8:0x80,9:0x40,4:8,3:0x10}[index]
                repeated=7-(flag.bit_length()-1)
                assert repeated in ADMITTED[bank]
            music.append(dict(index=index,header=0xbd31+offset,bytes=header.hex(),volume_controls=controls,pointers=pointers))
        bank_rows.append(dict(original_bank=bank,physical_PRG_bank=(at-16)//8192,SHA256=H(code),
            indirect_data_heads=indirect,pointer_writers=pointer_writers,persistent_base_or_volume_candidate_writers=field_writers,
            actual_SFX_records=sfx,volume_roots=volume,admitted_music_headers=music,
            host_can_publish_bank=bank in ADMITTED))
    host_text=(ROOT/'src/samus_audio.s').read_text();sound=(ROOT/'src/sound_test.s').read_text()
    assert 'jsr $b404' in host_text and 'cmp SmAudioBank\n  bne Init' in host_text
    assert 'lda SmAudioRestart\n  beq Effects' in host_text
    assert 'sta SmAudioRam+$85' in host_text and 'sta SmAudioRam+$84' in host_text
    # No other named source component can publish a Metroid bank/flag/base.
    stores=[]
    for path in sorted((ROOT/'src').rglob('*')):
        if path.suffix.lower() not in('.s','.inc'):continue
        for line_no,line in enumerate(path.read_text().splitlines(),1):
            code=line.split(';',1)[0]
            if re.search(r'(?i)\b(?:sta|stx|sty|inc|dec)\s+SmAudio(?:Bank|Flag|Multi|Current|Ram)',code):
                assert path==ROOT/'src/samus_audio.s',(path,line_no,line)
                stores.append((line_no,line.strip()))
    assert len(stores)==28,len(stores)
    assert 'PrimeEvent:\n lda #GroundMusic\n sta AreaMusicQueue' in sound
    assert 'SendEvent:\n lda SoundTestCueValue\n sta EventMusicQueue' in sound
    assert 'jsr SamusAudioInit' in sound
    table=(ROOT/'src/sound_test_tables.inc').read_text()
    bits=[int(v) for v in re.search(r'^SoundTestMusicBits: \.byte (.*)$',table,re.M)[1].split(',')]
    assert bits==[1,2,4,8,16,32,64]*2
    assert safe(0xb200) and all(safe(0xb200+i) for i in range(256))
    water=water_admission(raw,bundle,bindings)
    # The old arbitrary-byte index is safe once the initialized base is typed.
    # Music commands change offsets/repeats, not the four header base words.
    return dict(passed=True,initialized_supported_Metroid_roots_closed=True,
        global_all_owner_07EE_exclusion=False,allocation_prerequisite_qualified=False,
        input_SHA256=H(raw),protected_addresses=list(CELLS),CPU_cases=0,Mesen=False,RAM_reserved=False,
        current_all_five_banks_reconstructed=fresh,host_current_code=host,banks=bank_rows,
        named_host_state_writer_census=stores,
        pointer_contracts=dict(E0='APU channel00/04/08/0C plusY0..3 writes only typed GuestNativeApu/Dirty SRAM. During SFX selection E0 is a rooted ROM table.',
            E2='LoadSFXData setsB200+byteinput; every byteY is safe. SFX control targets are the ten rooted tables above.',
            E4='CheckSFXFlag setsB200+one of ten record offsets; even all byteY cannot reach nativeRAM.',
            E6='Four header base words are initialized by BF2F only; current channelX0..3, zero high skips read. Commands update only byte offsets/repeats.',
            EC='Header controls0..5 select one of five immutable volume roots. Zero skips; every byte volumeindex remains outside all protected native mirrors.'),
        music_lifecycle='SamusAudioInit clears all142private state bytes; change of bank or anynew host music request runsB404, clearingCurrentMusic before use. Music headers are copied as13bytes before playback. Continuing playback keeps base words; repeat flags route only initialized song flags.',
        supported_host_roots='Ordinary individual area requests: bank1 index7(default)/1(castle),bank2 index4(water),bank4 index3(underground); pipeindex8 and eventindex9 usebank1. SoundTest14music plusallnativeSFX queues use the same host, reset, andGround1 event priming. Originalbanks0/5 are never published by this host.',
        initialized_soundtest_all14_music_roots_closed=True,ordinary_water_admission=water,
        excluded_raw_queue_counterexample=dict(description='The host retains Area2 flag08 if an externally supplied simultaneous non-death/non-hurry Event forcesbank1. This selects unused bank1/header4/noisebase0700; the genuine water publication/mode/content theorem above excludes thisrequest. Arbitraryqueuepair injection is not certified.',
            exact_pair=dict(AreaMusicQueue=2,EventMusicQueue=4),root_bank=1,header_index=4,
            safe_other_mixed_underground_case='Area4 plusEvent selectsbank1/header3; all nonzero bases0100/0300/0500 stay below07EE foranybyteY. It is musically unsupported but not a07EEalias.'),
        arbitrary_injected_pointer_or_malformed_audio_state_excluded=True,bindings=bindings)


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');args=ap.parse_args()
    result=qualify(D.ROM.read_bytes())
    assert all(H(Path(p).read_bytes())==h for p,h in result['bindings'].items())
    if args.write:
        assert not D.OUT.exists(),'Only one final immutable receipt; Root promotes the preceding namedcheckpoint.'
        D.OUT.parent.mkdir(parents=True,exist_ok=True)
        with D.OUT.open('w',encoding='utf-8',newline='\n') as stream:
            json.dump(result,stream,indent=2,sort_keys=True);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    print('METROID_RAM_ROOTS '+json.dumps(dict(passed=result['passed'],initialized_roots=result['initialized_supported_Metroid_roots_closed'],
        source_SHA256=H(Path(__file__).read_bytes()),result_SHA256=H(json.dumps(result,sort_keys=True).encode()),
        banks=len(result['banks']),supported_headers=sum(len(q['admitted_music_headers']) for q in result['banks']),
        bindings=len(result['bindings']),ordinary_water_admission=result['ordinary_water_admission']['passed'],
        output=str(D.OUT) if args.write else None,receipt_SHA256=H(D.OUT.read_bytes()) if args.write else None,
        excluded_raw_queue_pair=result['excluded_raw_queue_counterexample']),separators=(',',':')),flush=True)
