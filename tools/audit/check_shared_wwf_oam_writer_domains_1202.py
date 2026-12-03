"""Current WWF interrupt-audio shadow-OAM writer-domain complement.

This is a source-domain proof for the retained selected29/full-cookie audio
route, not an arbitrary corrupt control-pointer or wrapped-stack theorem.
Normal native NMI VRAM/controller/DMA and IRQ ownership are stated separately.
No ROM, receipt, captures or other output is written.
"""
from pathlib import Path
import re
import zipfile
import compose_shared_wwf_oam_tag_skip_1202 as C
import profile_current_cpu_pages_1130 as P
import sonic_sms_compact_cold_worker_1110 as Asm
from sonic_sms_relocated_core_1110 import expression

def qualify_imported(raw):
    b=P.W.Symbols.bundle()
    z=zipfile.ZipFile('docs/qa/checkpoints/2026-11-01/wwf-roster-compact-source-v1/source.zip')
    s=z.read('build/wwf-audio-private-1101-v2/audio.s').decode()
    def apu(m):
     op,hexaddr,suffix,pc=m.groups();a=int(hexaddr,16)
     if a==0x4017:return m[0]
     if a==0x4015:return f' {op} GuestNativeEnable ; original{pc}'
     if 0x4000<=a<=0x400f or 0x3ff0<=a<=0x3fff:
      d=a-0x4000
      out=f' {op} GuestNativeApu'+('%+d'%d if d else'')+(suffix or'')+f' ; original{pc}'
      if d&3==3:out+='\n php\n inc GuestNativeDirty%+d%s\n plp'%(d,suffix or'')
      return out
     return m[0]
    s=re.sub(r' (sta|stx|sty) \$([0-9a-f]{4})(,x|,y)? ; original([0-9A-F]{4})',apu,s)
    s=s.replace('.segment "WF_AUDIO"','.segment "AUDIO"')
    s=re.sub(r'\.res 10,0','.byte '+','.join(['0']*10),s)
    s=re.sub(r'\.lobyte\(([^\n]+)\)',r'<(\1)',s)
    s=re.sub(r'\.hibyte\(([^\n]+)\)',r'>(\1)',s)
    inv={'jcc':'bcs','jcs':'bcc','jeq':'bne','jne':'beq','jmi':'bpl','jpl':'bmi','jvc':'bvs','jvs':'bvc'}
    lines=[]
    for i,line in enumerate(s.splitlines()):
     m=re.match(r'\s*(j(?:cc|cs|eq|ne|mi|pl|vc|vs)) (.+)',line)
     if m:
      target=m[2].split(';')[0].strip();lines += [f' {inv[m[1]]} Long{i}',f' jmp {target}',f'Long{i}:']
     else:lines.append(line)
    s='\n'.join(f'{n}=$'+format(P.W.address(b,n),'04x') for n in ('GuestNativeApu','GuestNativeDirty','GuestNativeEnable'))+'\n'+'\n'.join(lines)
    a=Asm.assemble(s,{'AUDIO':(0xa000,8192)})
    r=bytes(raw)
    p=C.packet(r)[0];q=a['images']['AUDIO']
    d=[(i,x,y)for i,(x,y)in enumerate(zip(q,p))if x!=y]
    
    writers=[]
    for i in a['instructions']:
     if i['op'] not in ('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR') or i['mode']=='acc':continue
     mode=i['mode'];at=i['operand']
     assert mode not in ('inx','iny','ind'),i
     dom=range(256) if mode in ('zpx','zpy') else range(at,at+(256 if mode in ('abx','aby') else 1))
     assert not any(0x200<=(v&0x7ff)<0x300 for v in dom if v<0x2000),i
     writers.append(i)
    assert q==p[:len(q)] and len(q)==8113 and len(a['instructions'])==651
    labels=a['symbols'];table=labels['WfAudio_E5E9']-0xa000
    targets=[int.from_bytes(q[table+2*i:table+2*i+2],'little')for i in range(16)]
    heads={i['pc']for i in a['instructions']}
    assert all(t in heads for t in targets)
    assert q[labels['WfAudio_E555']-0xa000:labels['WfAudio_E555']-0xa000+2]==bytes.fromhex('c910')
    assert s.count('jmp (WfAudioScratch+7)')==1
    return dict(passed=True,compiled_bytes=len(q),compiled_SHA256=C.H(q),source_reconstruction_byte_exact=True,
     instructions=651,writer_instructions=len(writers),indirect_stores=0,all_indexed_register_values=256,
     OAM_targets=0,command_dispatch_targets=targets,
     command_domain='Original E555 CMP10/JCC admits onlyA<16; E5D6 STXscratch/ASL/TAX indexes16 closed native-code words.',
     source_member_SHA256=C.H(z.read('build/wwf-audio-private-1101-v2/audio.s')),transformed_source_SHA256=C.H(s.encode()))
    

def native_source_domains():
    b=P.W.Symbols.bundle();defs={n:P.W.address(b,n) for n in b['syms']}
    files=['src/guest_audio.s','src/mmc5_sfx.s','src/bass_audio.s','src/megaman_rush_land.s','src/cv3_dmc_complete.s','src/cv3_dmc_owner.inc','src/cv3_dmc_gate.inc','src/remaining_audio.s','build/generated/guest-audio/shared-sfx.inc','tools/reference/wwf_roster_native_support_v1.s']
    hits=[];count=0
    for f in files:
     for ln,line in enumerate(Path(f).read_text().splitlines(),1):
      t=line.split(';')[0].strip()
      m=re.search(r'(?:^|:)\s*(sta|stx|sty|inc|dec|asl|lsr|rol|ror)\s+(.+)$',t,re.I)
      if not m or m[2].lower()=='a':continue
      expr=m[2]; indexed=bool(re.search(r',[xy]$',expr,re.I))
      assert '(' not in expr,(f,ln,expr)
      expr=re.sub(r',[xy]$','',expr,flags=re.I).strip().replace('::','')
      for i in range(16) if 'I' in expr else (0,):
       at=expression(expr,dict(defs,I=i))
       dom=range(256)if indexed and at<256 else range(at,at+(256 if indexed else 1))
       if any(0x200<=(v&0x7ff)<0x300 for v in dom if v<0x2000):hits.append((f,ln,m[2],hex(at)))
      count+=1
    
    assert count==371
    assert hits==[('tools/reference/wwf_roster_native_support_v1.s',155,'$0101,x','0x101'),
     ('tools/reference/wwf_roster_native_support_v1.s',159,'$0102,x','0x102'),
     ('tools/reference/wwf_roster_native_support_v1.s',161,'$0103,x','0x103')],hits
    return dict(passed=True,source_store_lines=count,all_X_Y=256,repeat_I_values=list(range(16)),
     indirect_stores=0,only_potential_OAM_overlaps=hits,
     stack_bound='These three EmitAudioReturn stores use TSX after the non-wrapped native NMI hardware frame, savedAXY/C and audio call frame; X<=252 makes0101..0103+X staypage1. Existing non-nested/non-overflow stack contract remains required.',
     source_SHA256={f:C.H(Path(f).read_bytes())for f in files})
    

def qualify(raw,candidate=None):
    assert C.H(raw)==C.PARENT
    if candidate is not None:assert bytes(candidate)==C.compose(raw)
    irq=raw[16+126*8192:16+126*8192+68]
    assert C.H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    src=Path('src/reset.s').read_text()
    nmi=src.split('.proc NonMaskableInterrupt',1)[1].split('.endproc',1)[0]
    assert 'sta OAMADDR' in nmi and 'jsr OAMandReadJoypad' in nmi
    assert 'Sprite_Data' not in nmi and 'sta OAM_DATA' not in nmi
    support=Path('tools/reference/wwf_roster_native_support_v1.s').read_text()
    assert 'jsr WfAuthCookie' in support and 'cmp #$a7' in support
    assert 'AudioFar GuestAudioBegin' in support and 'AudioFar GuestAudioFinish' in support
    return dict(passed=True,source_CPU_only=True,parent_SHA256=C.H(raw),
        imported_driver=qualify_imported(raw),native_audio_sources=native_source_domains(),
        IRQ_SHA256=C.H(irq),IRQ_stores=[0x137,0x2005,0x2006,0x5128],
        native_normal_NMI='UpdateScreen/BankSwitchCHR write PPU/mapper/ZP; OAMandReadJoypad4014 reads256 native0200 bytes, never stores them.',
        admission='Retained selected29/OperMode1/valid fullcookie/HostReadyA7 WWF route. Genuine palette caller is world DrawAll, not SoundTest renderer; arbitrary address invocation is not an internal selected-codeAPI.',
        external_obligations=['Exact actual IRQ/busyNMI and normal-public caller continuations. Non-wrapped/non-nested hardware stack. Cold/header/retirement guards unchanged; no arbitrary corrupt command pointer domain claimed.'],
        self_SHA256=C.H(Path(__file__).read_bytes()))

