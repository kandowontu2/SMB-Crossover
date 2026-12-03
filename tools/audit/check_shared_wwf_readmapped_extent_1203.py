"""Initialized WWF stream/read extent supplement for private-footer liveness.

No writer or emulator. This walks the admitted immutable music/SFX command
data, not arbitrary corrupted pointers or direct invocation of ReadMapped.
"""
from collections import Counter,deque
from hashlib import sha256
from pathlib import Path
import re
import zipfile
from unittest.mock import patch

import check_shared_wwf_oam_writer_domains_1202 as Imported

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
SOURCE=ROOT/'docs/qa/checkpoints/2026-11-01/wwf-roster-compact-source-v1/source.zip'
MEMBER='build/wwf-audio-private-1101-v2/audio.s'
THEMES=(6,7,4,2,5,1)
FOOTER=(0xbff8,0xbffa,0xbffb)


def reconstruct(raw):
    holder={};assemble=Imported.Asm.assemble
    def capture(*args,**kwargs):
        result=assemble(*args,**kwargs);holder['program']=result
        return result
    with patch.object(Imported.Asm,'assemble',capture):proof=Imported.qualify_imported(raw)
    return holder['program'],proof


def qualify(raw):
    raw=bytes(raw);a,imported=reconstruct(raw)
    symbols=a['symbols'];code=a['images']['AUDIO']
    assert len(code)==8113 and len(a['instructions'])==651
    assert symbols['WfAudioHighData']==0xa6fa and symbols['WfAudioLowData']==0xb6e8
    assert symbols['WfAudioScratch']==0xbfa7
    packet=Imported.C.packet(raw)
    assert packet[0][0x1ff2:0x1ff8]==bytes(THEMES)
    assert packet[1][0x500:0x5c0]==bytes(192),'Cold source-owned audio state'
    high=code[0x6fa:0x16e8];low=code[0x16e8:0x1fa7]
    assert (len(high),len(low))==(0xfee,0x8bf)
    source_blob=zipfile.ZipFile(SOURCE).read(MEMBER)
    source=source_blob.decode().replace('\r','')
    helper=(ROOT/'tools/reference/wwf_audio_virtual_read_v2.s').read_text()
    assert helper in source
    assert 'ldx #4\n bne WfAudioReadCommon' in helper
    assert 'ldx #7\nWfAudioReadCommon:' in helper
    assert 'lda (R0),y\n sta WfAudioScratch+9' in helper
    assert helper.count('\n tax')==1 and helper.index('\n tax')>helper.index('WfAudioReadMapped:')
    # Exact source producer/consumer anchors for the grammar below. No
    # sampled tick count supplies the extent argument.
    def ops(first,last):
        body=source.split('WfAudio_'+first+':',1)[1].split('WfAudio_'+last+':',1)[0]
        return [line.split(';',1)[0].strip() for line in body.splitlines()
                if line.startswith(' ') and line.strip() and not line.lstrip().startswith('.')]
    assert ops('E2FF','E313')==['iny','tya','clc','adc WfAudioScratch+$4','sta $c502,x',
        'lda WfAudioScratch+$5','adc #$00','sta $c503,x','lda #$ff','sta $c560,x']
    assert ops('E468','E47B')==['lda $c502,x','sta WfAudioScratch+$4','lda $c503,x',
        'sta WfAudioScratch+$5','ldy #$00','jsr WfAudioRead4','bmi WfAudio_E47B+$0','jmp WfAudio_E5D6+$0']
    assert ops('E4CB','E4DB')==['ldy WfAudioScratch+$6','lda $c560,x','bpl WfAudio_E4D5+$0',
        'iny','jsr WfAudioRead4','sta $c501,x','jmp WfAudio_E591+$0']
    assert ops('E591','E5AB')==['iny','tya','clc','adc WfAudioScratch+$4','sta $c502,x',
        'lda WfAudioScratch+$5','adc #$00','sta $c503,x','inx','inx','inx','inx','cpx #$20',
        'bcs WfAudio_E5AB+$0','jmp WfAudio_E4EC+$0']
    assert ops('E5CA','E5D6')==['lda $c500,x','and #$fe','sta $c500,x','iny','jmp WfAudio_E52B+$0']
    assert ops('E690','E6BC')==['iny','jsr WfAudioRead4','sta $c542,x','iny','tya','clc','adc #$02',
        'adc WfAudioScratch+$4','sta $c540,x','lda WfAudioScratch+$5','adc #$00','sta $c541,x',
        'jsr WfAudioRead4','sta WfAudioScratch+$6','iny','jsr WfAudioRead4','sta WfAudioScratch+$5',
        'lda WfAudioScratch+$6','sta WfAudioScratch+$4','sta $c543,x','ldy #$00','jmp WfAudio_E474+$0']
    assert ops('E6BC','E6E1')==['lda $c543,x','sec','sbc WfAudioScratch+$4','clc',
        'adc WfAudioScratch+$4','sta WfAudioScratch+$4','lda WfAudioScratch+$5','sbc #$00',
        'sta WfAudioScratch+$5','ldy #$00','dec $c542,x','bne WfAudio_E6DE+$0','lda $c540,x',
        'sta WfAudioScratch+$4','lda $c541,x','sta WfAudioScratch+$5','jmp WfAudio_E474+$0']
    indexed=[]
    for i in a['instructions']:
        if 0xa6b4<=i['pc']<=0xa6d5 and i['op']=='LDA' and i['mode']=='abx':
            assert i['operand'] in (0xbfa7,0xbfa8)
            assert i['operand']+7<=0xbfaf
            indexed.append(i['pc'])
    assert indexed==[0xa6b4,0xa6bb,0xa6c3,0xa6cd,0xa6d5]
    # High-base mapping alone excludes the footer, even for all Y bytes.
    delta=(0xa6fa-0xe84e)&65535
    high_bounds=((0xe800+delta)&65535,((0xffff+delta)&65535)+255)
    assert high_bounds==(0xa6ac,0xbfaa) and high_bounds[1]<min(FOOTER)
    reads=set();mapped=set();commands=Counter();stops=set();repeat_edges=set();states=set()
    max_y=0
    def byte(addr):
        if 0x8018<=addr<0x88d7:return low[addr-0x8018]
        assert 0xe84e<=addr<0xf83c,('Initialized stream outside extracted source spans',hex(addr))
        return high[addr-0xe84e]
    def word(addr):return byte(addr)|(byte(addr+1)<<8)
    def read(p,y):
        nonlocal max_y
        assert 0<=y<=255,('Source Y wrapped inside one command chain',hex(p),y)
        addr=(p+y)&65535
        value=byte(addr)
        physical=(((p+(0xa6fa-0xe84e if p>>8>=0xe8 else 0xb6e8-0x8018))&65535)+y)&65535
        assert physical not in FOOTER,('Private footer read',hex(p),y,hex(physical))
        assert physical==((0xa6fa+addr-0xe84e) if p>>8>=0xe8 else (0xb6e8+addr-0x8018))
        reads.add(addr);mapped.add(physical);max_y=max(max_y,y)
        return value
    pending=deque();roots=[]
    for theme in THEMES:
        for channel in range(4):
            ptr=word(0xe900+theme*8+channel*2)
            for y in range(3):read(ptr,y)
            roots.append(dict(kind='music',theme=theme,channel=channel,pointer=ptr))
            pending.append((ptr+3,True,None,None,0,'music'))
    for effect in range(13):
        ptr=word(0xe84e+2*effect)
        for y in range(3):read(ptr,y)
        roots.append(dict(kind='SFX',effect=effect,pointer=ptr))
        pending.append((ptr+3,True,None,None,0,'sfx'))
    while pending:
        state=pending.popleft()
        if state in states:continue
        states.add(state)
        assert len(states)<200000,'Bounded immutable command graph'
        p,fixed,ret,looplow,count,tickmode=state
        y=0;mode=tickmode;seen=set()
        while True:
            cursor=(p,y,fixed,ret,looplow,count,mode)
            assert cursor not in seen,('Non-yielding initialized command loop',cursor)
            seen.add(cursor)
            value=read(p,y)
            note=value>=128 if mode=='music' else value>=16
            if note:
                size=2 if mode=='sfx' or fixed else 1
                if size==2:read(p,y+1)
                pending.append(((p+y+size)&65535,fixed,ret,looplow,count,tickmode))
                break
            assert value<16,('Uninitialized command selector',hex(p),y,value)
            commands[value]+=1
            if value==0:
                stops.add((p+y)&65535);break
            if value==1:
                target=read(p,y+1)|(read(p,y+2)<<8)
                p,y=target,0;continue
            if value==2:
                y+=1;mode='sfx';continue
            if value==3:
                pending.append(((p+y+1)&65535,fixed,ret,looplow,count,tickmode));break
            if value==4:
                for n in (1,2,3):read(p,y+n)
                y+=4;continue
            if value==5:
                assert tickmode=='music','SFX never writes its loop-low/Y field'
                count=read(p,y+1)
                target=read(p,y+2)|(read(p,y+3)<<8)
                assert y+4<=255
                ret=(p+y+4)&65535;looplow=target&255;p,y=target,0
                continue
            if value==6:
                assert tickmode=='music' and ret is not None and looplow is not None,('Uninitialized repeat frame',state)
                target=(((p>>8)-(1 if looplow>=(p&255) else 0))&255)<<8|looplow
                count=(count-1)&255
                repeat_edges.add((p+y,target,ret))
                p=target if count else ret;y=0
                continue
            if value==7:
                fixed=bool(read(p,y+1)&128);y+=2;continue
            assert value!=8,('Unused non-advancing command8 reached',hex(p),y)
            if value==9:
                read(p,y+1);read(p,y+2)
                pending.append(((p+y+3)&65535,fixed,ret,looplow,count,tickmode));break
            sizes={10:4,11:1,12:6,13:6,14:2,15:4}
            size=sizes[value]
            for n in range(1,size):read(p,y+n)
            y+=size
    assert max(mapped)<0xbfa7,('Admitted reads entered private scratch',hex(max(mapped)))
    assert set(commands)=={0,2,4,5,6,10,14,15}
    assert max(v for v in reads if v<0xe800)==0x88d6
    assert (0x88d6,0x88cc,0x88cb) in repeat_edges
    assert 0x88cb in stops and byte(0x88d6)==6 and byte(0x88cb)==0
    support=(ROOT/'tools/reference/wwf_roster_native_support_v1.s').read_text()
    assert 'OriginalThemes:.byte 6,7,4,2,5,1' in support
    assert 'ldx WfState+$2b\n lda OriginalThemes,x\n sta WfAudioScratch+1\n jsr WfAudio_E249' in support
    paths=(__file__,Imported.__file__,ROOT/'tools/reference/wwf_audio_virtual_read_v2.s',
        ROOT/'tools/audit/port_wwf_audio_private_bounded_v2.py',
        ROOT/'tools/audit/port_wwf_audio_source_bounded_v1.py',
        ROOT/'tools/reference/wwf_roster_native_support_v1.s',SOURCE)
    return dict(passed=True,source_CPU_only=True,outputs=0,Mesen=False,input_SHA256=H(raw),
        reconstructed_imported_driver=imported,indexed_readers=indexed,
        indexed_X=[4,7],indexed_highest_address=0xbfaf,fixed_read_temp=0xbfb0,
        current_native_theme_table_exact=True,cold_audio_state_C500_C5BF_zero=True,
        high_branch_all_baseptr_and_Y_bound=list(high_bounds),
        data_ranges=dict(low_original=[0x8018,0x88d7],low_mapped=[0xb6e8,0xbfa7],
            high_original=[0xe84e,0xf83c],high_mapped=[0xa6fa,0xb6e8]),
        roots=roots,graph_states=len(states),commands=dict(sorted(commands.items())),
        maximum_intra_tick_Y=max_y,read_addresses=len(reads),
        actual_mapped_read_range=[min(mapped),max(mapped)],
        private_footer_addresses=list(FOOTER),private_footer_reads=0,
        low_tail_contract='88D6 is repeat-command6, not padding/ordinary termination. It repeats88CC through the initialized call frame and exits to88CB command0. No fallthrough past88D6 is admitted.',
        repeat_edges=[list(row)for row in sorted(repeat_edges)],stop_commands=sorted(stops),
        source_member_SHA256=H(source_blob),
        assumptions=['Existing full-cookie selected29/HostReady admission and source-owned initialized audio state are retained.',
            'WfState2B is the constructed six-roster index0..5; theme selection remains the exact six-entry native table.',
            'SFX requests are the13 original table entries with initialized per-channel state; the graph proves no SFX call/repeat changes its loop-low/Y field.',
            'Original non-nested AudioUpdate and non-wrapped stack contracts; no arbitrary directReadMapped or corrupt pointer/command/state is admitted.'],
        source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in paths})
