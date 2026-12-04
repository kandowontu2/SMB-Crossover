"""Current FF public-gate funding reader inventory; not a runtime qualifier.

The collection stage lists conservative byte-pattern leads. A lead is not
declared code/data merely because a disassembler accepts its first byte.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
from zipfile import ZipFile
import sys

from py65.devices.mpu6502 import MPU
import study_shared_ff_gate_layout_1203 as Layout
import prince_cold_header_compact_1130 as Private
import check_shared_tail_residency_1130 as Residency
import compose_shared_ff_frame_cache_1203 as Candidate

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()
READS={'LDA','LDX','LDY','BIT','CMP','CPX','CPY','ADC','SBC','AND','ORA','EOR',
       'INC','DEC','ASL','LSR','ROL','ROR'}
FIXED=(119,120,125,126,127)
get=lambda raw,bank,pc,n:raw[16+bank*8192+(pc&8191):16+bank*8192+(pc&8191)+n]


def scopes(text):
    def change(match):
        name,body=match[1],match[2]
        labels=re.findall(r'(?m)^\s*(\w+):',body)
        for label in labels:body=re.sub(r'\b'+label+r'\b',name+'_'+label,body)
        return name+':\n'+body
    return re.sub(r'\.proc (\w+)\n(.*?)\.endproc',change,text,flags=re.S)


def s2_retirement(raw):
    """Rebuild just the exact retained C82 source and its retire-only leaves."""
    archive=ROOT/'docs/qa/checkpoints/2026-10-30/smb2-current-world-sfx-source/source-only.zip'
    member='build/smb2-current-world-sfx-v12/nmi-c82.s'
    with ZipFile(archive)as z:original=z.read(member).decode()
    w=Layout.D.Gates.Main.T.W;b=w.Symbols.bundle()
    addr=lambda n:w.address(b,n)
    slot=(addr('NextBank_SMC')+1,addr('SafecallA_SMC')+1,
          addr('FarcallJmpTarget_SMC')+1,addr('FarcallJmpTarget_SMC')+2,addr('SafereturnA_SMC')+1)
    backup=addr('RgAudioCpuZp')+155
    text=re.sub(r'\.macro S2Far Target\n.*?\.endmacro','',original,flags=re.S)
    for name in('S2SaveSmc','S2RestoreSmc'):
        part=[]
        for i,field in enumerate(slot):
            source,dest=(field,backup+i)if name=='S2SaveSmc'else(backup+i,field)
            part.extend((f' lda ${source:04x}',f' sta ${dest:04x}'))
        replacement=name+':\n'+'\n'.join(part)+'\n rts\n'
        text,n=re.subn(r'\.proc '+name+r'\n.*?\.endproc',replacement,text,flags=re.S)
        assert n==1
    far=[]
    def expand(match):
        target=match[1];pc=addr(target);tag=((w.location(b,target)-16)//8192)|0x80
        far.append((target,tag,pc))
        return f' sta $016a\n lda #${pc&255:02x}\n sta $016c\n lda #${pc>>8:02x}\n sta $016d\n lda #${tag:02x}\n jsr $015a'
    text=re.sub(r'(?m)^ S2Far (\w+).*$',expand,text)
    text=text.replace('.lobyte(.bank(S2C82Entry)|$80)','$d2')
    text='\n'.join(line for line in text.splitlines()if not line.strip().startswith('.assert'))
    text=scopes(text)
    local=set(re.findall(r'(?m)^\s*(\w+):',text))
    names=set(re.findall(r'\b[A-Za-z_]\w*\b',text))&set(b['syms'])-local
    preamble='\n'.join(f'{n}=${addr(n):04x}'for n in sorted(names))+'\n'
    lowered=Layout.D.Fixture.Frozen.lower_long_branches(preamble+text)
    p=Layout.D.Fixture.Frozen.assemble(lowered,{'SMB2_NMI_C82':(0xdd94,560)})
    code=p['images']['SMB2_NMI_C82']
    actual=get(raw,82,0xdd94,len(code))
    assert actual==code,('Current C82 source bridge',len(code),[(hex(0xdd94+i),a,z)for i,(a,z)in enumerate(zip(code,actual))if a!=z][:24])
    assert p['symbols']['S2MaybeRetire']==0xdeca
    leaves=[]
    files=('src/smb2_roster_audio_host_v8.s','src/smb2_roster_audio.s')
    bodies={}
    for path in files:
        source=(ROOT/path).read_text()
        for name in('S2HostRetireNmi','S2AudioCancelInner'):
            needle='.proc '+name+'\n'
            if needle in source:bodies[name]=needle+source.split(needle,1)[1].split('.endproc',1)[0]+'.endproc\n'
    assert len(bodies)==2
    for name,body in bodies.items():
        body=scopes(body);local=set(re.findall(r'(?m)^\s*(\w+):',body))
        names=set(re.findall(r'\b[A-Za-z_]\w*\b',body))&set(b['syms'])-local
        pre='\n'.join(f'{n}=${addr(n):04x}'for n in sorted(names))+'\n.segment "LEAF"\n'
        leaf=Layout.D.Fixture.Frozen.assemble(pre+body,{'LEAF':(addr(name),128)})
        part=leaf['images']['LEAF'];bank=(w.location(b,name)-16)//8192
        assert get(raw,bank,addr(name),len(part))==part,(name,H(part),H(get(raw,bank,addr(name),len(part))))
        for row in leaf['instructions']:
            assert row['mode']not in('iny','inx','ind')
            if row['mode']in('abs','abx','aby','zpg','zpx','zpy'):
                assert not(row['operand']<0x2000 and(row['operand']&0x7ff)in(3,4))
        leaves.append(dict(name=name,bank=bank,PC=addr(name),bytes=part.hex(),SHA256=H(part)))
    for row in p['instructions']:
        assert row['mode']not in('iny','inx','ind')
        if row['mode']in('abs','abx','aby','zpg','zpx','zpy'):
            assert not(row['operand']<0x2000 and(row['operand']&0x7ff)in(3,4))
    ret=get(raw,74,addr('S2AudioReturn'),7)
    assert ret==bytes.fromhex('68a868aa682860')
    return dict(passed=True,source_CPU_only=True,source_member=member,archive_SHA256=H(archive.read_bytes()),
        source_member_SHA256=H(original.encode()),C82=dict(start=0xdd94,bytes=len(code),SHA256=H(code),
        MaybeRetire=0xdeca,all_direct_R0_R1_references=[],indirect_memory=[]),retire_leaves=leaves,
        saved_SMC_fields=list(slot),SMC_backup_start=backup,far_calls=far,
        selected22_control='C82 always executes MaybeRetire. With previous25 it retires via HostRetire; Selected22 then takes Foreign before all S2Own/Tick/acquisition calls. Retire calls only CancelInner; BorrowBB..C6 is not reached.',
        remaining_full_route_scope='This exact C82/retire lemma supplements the ordinary selected22 graph; Wf foreign prefix/Rds foreign/vanilla continuation bindings remain separate.',
        files={path:H((ROOT/path).read_bytes())for path in files},output_files=0)


def collect(raw):
    assert H(raw)==Layout.PARENT
    cold=[row for row in Layout.D.gate_rows(raw)if row['head']in Candidate.COLD]
    assert len(cold)==12
    spans=[(r['head'],r['head']+(26 if r['kind'].startswith('26B')else 23))for r in cold]
    owners={v:a for a,b in spans for v in range(a,b)}
    ranges={v:sorted(a for a,b in spans if v<b and v+255>=a)
            for v in range(min(a for a,b in spans)-255,max(b for a,b in spans))}
    def owner(target):return owners.get(target)
    def indexed(base):return ranges.get(base,[])
    near=[];fixed=[];fixed_ix=[];relative=[];words=[];data=[];ix=[];ce=[];ee=[];tagged=[];far=[]
    for bank in range(128):
        q=get(raw,bank,0xA000,8192)
        for i in range(8190):
            pc=0xA000+i;op,mode=MPU.disassemble[q[i]];t=q[i+1]|q[i+2]<<8
            own=owner(t)
            if bank==62 and own is not None:
                if q[i]in(0x20,0x4c,0x6c):near.append((pc,q[i],t,own))
                if op in READS and mode=='abs':data.append((pc,op,mode,t,own))
            if bank in FIXED and own is not None and mode in('abs','abx','aby','ind'):
                fixed.append((bank,pc,q[i],mode,t,own))
            if bank==62 and mode=='rel' and owner(pc)is None:
                target=pc+2+(q[i+1]-256 if q[i+1]&128 else q[i+1])
                if owner(target)is not None:relative.append((pc,op,target,owner(target)))
            if bank==62 and op in READS and mode in('abx','aby') and indexed(t):
                ix.append((pc,op,mode,t,indexed(t)))
            if bank in FIXED and op in READS and mode in('abx','aby') and indexed(t):
                fixed_ix.append((bank,pc,op,mode,t,indexed(t)))
            if q[i]in(0x20,0x4c,0x6c)and owner(t-8192)is not None:
                ce.append((bank,pc,q[i],t,owner(t-8192)))
            if q[i]in(0x20,0x4c,0x6c)and owner(t-16384)is not None:
                ee.append((bank,pc,q[i],t,owner(t-16384)))
            target=q[i]|q[i+1]<<8
            if q[i+2]==0xBE and owner(target)is not None:tagged.append((bank,pc,target,owner(target)))
        for i in range(8176):
            if(q[i]==q[i+5]==q[i+10]==0xA9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and q[i+11]==0xBE):
                target=q[i+1]|q[i+6]<<8
                if owner(target)is not None:far.append((bank,0xA000+i,target,owner(target)))
    q=get(raw,62,0xA000,8192)
    words=[(0xA000+i,target,owner(target))for i in range(8191)
           if owner(target:=int.from_bytes(q[i:i+2],'little'))is not None]
    pub=get(raw,79,0xA000,8192);public=[]
    for row in range(144):
        index=pub[0x1975+row];target=pub[0x18e5+row]|pub[0x1a05+index]<<8
        if pub[0x1a33+index]==0xBE and owner(target)is not None:public.append((row,target,owner(target)))
    chunks=Private.extract(raw)[0];private=[]
    for n,q in enumerate(chunks):
        for i in range(len(q)-2):
            target=q[i]|q[i+1]<<8
            if q[i+2]==0xBE and owner(target)is not None:private.append((n,i,target,owner(target)))
    rda=[(kind,i,raw[bo+i]&127,raw[ho+i])for kind,n,bo,ho in Residency.RDA_TABLES
         for i in range(n)if raw[bo+i]&127==62]
    return dict(input_SHA256=H(raw),spans=spans,near_BE=near,fixed_A_references=fixed,
        BE_relative=relative,BE_words=words,BE_absolute_readers=data,
        BE_full255_indexed_readers=ix,fixed_full255_indexed_readers=fixed_ix,C_control_aliases=ce,E_control_aliases=ee,
        tagged_native_patterns=tagged,canonical_SFC_patterns=far,
        public144=public,private4_tagged_patterns=private,RDA224_BE_views=rda,
        counts=dict(near=len(near),fixed=len(fixed),relative=len(relative),words=len(words),data=len(data),
                    indexed=len(ix),C=len(ce),E=len(ee),tagged=len(tagged),far=len(far),public=len(public),private=len(private)))


def source_bytes(text,bundle):
    """Only declared byte literals / low-high symbol data, never opcodes."""
    w=Layout.D.Gates.Main.T.W;out=[]
    for line in text.splitlines():
        line=line.split(';',1)[0]
        if '.byte' not in line:continue
        for token in line.split('.byte',1)[1].split(','):
            token=token.strip();assert token
            if token[0]in'<>':
                v=w.address(bundle,token[1:]);v=(v&255)if token[0]=='<'else(v>>8)
            elif token.startswith('$'):v=int(token[1:],16)
            elif token.isdigit():v=int(token)
            else:raise AssertionError(('Nonliteral data expression',token))
            assert 0<=v<=255;out.append(v)
    return bytes(out)


def data_label(raw,bundle,path,label,end=None,relocate=False):
    text=(ROOT/path).read_text();body=text.split(label+':',1)[1]
    if end:body=body.split(end+':',1)[0]
    else:body=re.split(r'(?m)^\w+:',body,1)[0]
    part=source_bytes(body,bundle);assert part
    w=Layout.D.Gates.Main.T.W;at=w.location(bundle,label)
    original=at
    if raw[at:at+len(part)]!=part and relocate:
        bank=(at-16)//8192;start=16+bank*8192;q=raw[start:start+8192]
        assert q.count(part)==1,('Unique current source-data placement',path,label)
        at=start+q.index(part)
    assert raw[at:at+len(part)]==part,('Current literal source',path,label)
    return dict(path=path,label=label,offset=at,bytes=len(part),SHA256=H(part),
        historical_symbol_offset=original,actual_offset_delta=at-original)


def operand_alias(raw,bank,lead,start,encoded,meaning):
    """A manually identified real instruction contains this raw false head."""
    part=bytes.fromhex(encoded);assert get(raw,bank,start,len(part))==part,(bank,hex(start),encoded)
    mn,mode=MPU.disassemble[part[0]]
    size={'imp':1,'acc':1,'imm':2,'zpg':2,'zpx':2,'zpy':2,'rel':2,
          'abs':3,'abx':3,'aby':3,'ind':3,'inx':2,'iny':2}[mode]
    assert len(part)>=size and start<lead<start+size,(bank,hex(lead),hex(start),part.hex(),mn,mode)
    return dict(bank=bank,lead=lead,real_head=start,real_opcode=mn,mode=mode,
                bytes=part.hex(),meaning=meaning)


def local_readers(raw,q,bundle):
    import compose_shared_ff_four_lane_auth_1202 as Four
    p=Four.program()
    # Use the actual current assembled instruction lists, not a raw opcode
    # disassembly of their operands. The current four-lane loop is immutable.
    instruction_rows=p['new_check']['instructions']+p['new_load']['instructions']
    actual={r['pc']:r for r in instruction_rows}
    classes=[]
    for pc,op,mode,base,owners in q['BE_full255_indexed_readers']:
        if pc in(0xaa49,0xaa51,0xaa59,0xaa61,0xab17):
            r=actual[pc];assert(r['op'],r['mode'],r['operand'])==(op,mode,base)
            x=3 if pc<0xab00 else 15
            assert all(not(a<=base+i<b)for a,b in q['spans']for i in range(x+1))
            classes.append(dict(PC=pc,kind='current four-lane auth/load',X_max=x,effective_max=base+x))
        elif pc==0xad64:
            code=get(raw,62,0xad59,21)
            assert code==bytes.fromhex('adef5f29030a0a0aaaa006bd8cac99ba04e88810f6')
            assert base==0xac8c and base+30<0xacc0
            classes.append(dict(PC=pc,kind='HUD name row: variant&3 *8 plus seven reads',X_max=30,effective_max=base+30,bytes=code.hex()))
        elif pc in(0xbc9f,0xbcb4):
            at=Layout.D.Gates.Main.T.W.location(bundle,'RdaLowerHighTable')
            assert at==16+62*8192+0x1c67 and 0xbc67<=pc<0xbd27
            classes.append(dict(PC=pc,kind='RdaLowerHighTable immutable192-byte metadata',SHA256=H(get(raw,62,0xbc67,192))))
        else:
            anchors={0xa160:(0xa15f,'4c7ea1','JMP A17E operand'),
                0xa54f:(0xa54e,'8d3e05','STA053E operand'),
                0xab3f:(0xab3e,'203da0','JSR A03D operand'),
                0xb3e6:(0xb3e5,'4cdead','JMP ADDE operand'),
                0xb9e0:(0xb9df,'8d3e05','STA053E operand')}
            assert pc in anchors,('Unclassified BE indexed reader',hex(pc))
            start,code,meaning=anchors[pc];classes.append(operand_alias(raw,62,pc,start,code,meaning))
    assert len(classes)==13 and not q['BE_absolute_readers']
    heads={r['head']for r in Layout.D.gate_rows(raw)};near=[]
    for pc,opcode,target,owner in q['near_BE']:
        if target in heads:near.append(dict(PC=pc,target=target,kind='preserved public head'))
        else:
            assert pc in(0xa338,0xa37e)
            near.append(operand_alias(raw,62,pc,pc-2,get(raw,62,pc-2,3).hex(),'unchanged guest field operand, not a control head'))
    assert q['BE_relative']==[(0xaeff,'BVC',0xae8e,0xae7a)]
    branch=operand_alias(raw,62,0xaeff,0xaefe,'a950','LDA#50 immediate, not BVC')
    # Whole-head word uses are the old compactable gate pattern, the direct
    # suffixes deliberately retained, and already-classified operand/data.
    # The complete conservative word list is retained for independent review;
    # it is not promoted to a claim about arbitrary uninitialized pointers.
    return dict(passed=True,indexed=classes,preserved_near_heads=near,relative_operand=branch,
        all_conservative_word_patterns=q['BE_words'],word_scope='Only initialized declared source call/data tables; arbitrary invented numeric pointers are not admitted.')


def fixed_readers(raw,q):
    result=[];keys=set()
    anchors={0x82b0:(0x82b0,'0d00','WorldSelectMessage2 literal tail'),
      0x83a8:(0x83a7,'8dde06','STA06DE'),0x8698:(0x8697,'4cbc86','JMP86BC'),
      0x8a25:(0x8a24,'8d2007','STA0720'),0x8d29:(0x8d28,'4c1981','JMP8119'),
      0x928c:(0x928b,'8d5906','STA0659'),0x93a5:(0x93a3,'8d666c','STA6C66'),
      0x9661:(0x9660,'a50e','LDA0E'),0x9baf:(0x9bae,'ae5907','LDX0759'),
      0x9ea8:(0x9ea7,'8d3e05','STA053E'),0xe37c:(0xe37b,'ce3901','DEC0139'),
      0xe3fb:(0xe3fa,'205df0','JSRF05D'),0xe7d1:(0xe7d0,'f01e','BEQ displacement')}
    for row in q['fixed_A_references']+q['fixed_full255_indexed_readers']:
        bank,view=row[:2];pc=(0x8000 if bank==126 else 0xe000)+(view&8191)
        if(bank,pc)in keys:continue
        keys.add((bank,pc))
        if pc==0x837b:
            assert get(raw,126,pc,3)==bytes.fromhex('202ead')
            result.append(dict(bank=bank,PC=pc,kind='GameCore ProcFireball_Bubble, OBJECT A80, not BE'))
        elif pc==0xe1ee:
            assert get(raw,bank,pc,5)==bytes.fromhex('2010ad0260')
            result.append(dict(bank=bank,PC=pc,kind='PlayerBGUpperExtent two-byte20/10 data, before LDA6002'))
        elif pc==0xf54c:
            part=(ROOT/'audio/bass/water-shield.dmc').read_bytes()
            assert bank==127 and 0xf140<=pc<0xf140+len(part)
            assert get(raw,bank,0xf140,len(part))==part
            result.append(dict(bank=bank,PC=pc,kind='whole byte-exact BassWaterDpcm data',
                extent=[0xf140,0xf140+len(part)],SHA256=H(part)))
        else:
            assert pc in anchors,('Unclassified fixed reader',bank,hex(pc))
            start,code,meaning=anchors[pc]
            if start==pc:
                assert get(raw,bank,start,len(bytes.fromhex(code)))==bytes.fromhex(code)
                result.append(dict(bank=bank,PC=pc,kind=meaning,bytes=code))
            else:result.append(operand_alias(raw,bank,pc,start,code,meaning))
    return dict(passed=True,leads=result,all255_index_overlap_considered=True)


def tagged_literals(raw,q,bundle):
    material=[];out=[]
    for bank,path in((102,'audio/full-roster/full-02.bin'),(111,'audio/full-roster/full-0b.bin')):
        part=(ROOT/path).read_bytes();assert len(part)==8192 and get(raw,bank,0xa000,8192)==part
        material.append(dict(bank=bank,source=path,SHA256=H(part)))
    for page in(114,116,117):
        path='src/rogue_dawn_audio_pages_v3.s';text=(ROOT/path).read_text()
        body=text.split(f'RdaPage{page}:',1)[1].split(f'RdaPage{page+1}:',1)[0]
        part=source_bytes(body,bundle);assert len(part)==256
        at=Layout.D.Gates.Main.T.W.location(bundle,f'RdaPage{page}')
        assert raw[at:at+256]==part
        material.append(dict(bank=(at-16)//8192,offset=at,source=path,page=page,bytes=256,SHA256=H(part)))
    # Flare data are source-generated immutable numeric vectors, read only
    # through Bill's separately typed pointer tables, never SFC descriptors.
    for name in('BillFlareLate14','BillFlareLate15'):
        material.append(data_label(raw,bundle,'src/bill_flare_lifetime.inc',name))
    for bank,pc,target,owner in q['tagged_native_patterns']:
        if bank in(102,111):kind='whole byte-exact full-roster music stream'
        elif bank in(38,67):
            at=16+bank*8192+(pc&8191)
            assert any(m.get('offset',-10000)<=at and at+3<=m.get('offset',-10000)+m.get('bytes',0)for m in material),(bank,hex(pc))
            kind='literal Bill vector / RDA source page, no tagged-call format'
        elif bank in(5,29)and pc in(0xae07,0xa377):
            # The B0 is the BMI opcode and BE its relative displacement.
            assert get(raw,bank,pc,5)==bytes.fromhex('4ab0be4ab0');kind='LSR / BMI -66 / LSR / BCS opcode bytes'
        elif(bank,pc)==(29,0xa68e):
            assert get(raw,bank,pc,4)==bytes.fromhex('06adbe72');kind='BE is LDA72BE low operand after BEQ displacement06'
        elif(bank,pc)==(29,0xabbc):
            assert get(raw,bank,pc,4)==bytes.fromhex('05adbe72');kind='BE is LDA72BE low operand after BNE displacement05'
        elif(bank,pc)==(30,0xbae4):
            assert get(raw,bank,pc,4)==bytes.fromhex('11adbe6e');kind='BE is LDA6EBE low operand after BNE displacement11'
        elif(bank,pc)==(61,0xab9f):
            assert get(raw,bank,pc,4)==bytes.fromhex('01adbe05');kind='BE is LDA05BE low operand after JSR015A high01'
        elif bank==77:
            assert pc in(0xb99d,0xb9ba,0xb9d7)
            assert get(raw,bank,pc-1,4)[0]==0xb9 and get(raw,bank,pc+2,1)==b'\xbe'
            kind='LDA abs,Y target word followed by LDX abs,Y opcode BE; separate parallel arrays'
        elif(bank,pc)==(82,0xac4c):
            assert get(raw,bank,pc,4)==bytes.fromhex('01adbe5c');kind='BE is LDA5CBE low operand after JMP015A high01'
        elif bank in(119,120,125,127):
            assert pc==0xa6ff and get(raw,bank,pc,5)==bytes.fromhex('20adbe2095')
            kind='JSR BEAD then JSR9495, not BE tagged pointer'
        else:raise AssertionError(('Unclassified BE tagged word',bank,hex(pc),hex(target)))
        out.append(dict(bank=bank,PC=pc,target=target,kind=kind))
    assert len(out)==27
    return dict(passed=True,patterns=out,exact_source_data=material)


def C_aliases(raw,q,bundle):
    """Classify the finite conservative C aliases under real source windows.

    This is deliberately not a global claim that bank62 can never be mapped
    atC: the five actual A-window publishers below establish their own views.
    C-linked routines retain their declared C entry ABI. An arbitrary A-view
    execution of a C-linked function is not an initialized source ingress.
    """
    w=Layout.D.Gates.Main.T.W;rows=q['C_control_aliases'];out=[];material=[]
    def pin(bank,pc,code):
        code=bytes.fromhex(code);assert get(raw,bank,pc,len(code))==code,(bank,hex(pc))
        return dict(bank=bank,PC=pc,bytes=code.hex(),SHA256=H(code))
    # Every alias in these banks lies in the exact immutable music stream.
    music={b:f'audio/expanded/playlist-{b-39:02x}.bin'for b in(41,42,44,55)}
    music.update({b:f'audio/full-roster/full-{b-100:02x}.bin'for b in(102,104,105,108,110,112,113)})
    for bank,path in music.items():
        part=(ROOT/path).read_bytes();assert len(part)==8192 and get(raw,bank,0xa000,8192)==part
        material.append(dict(bank=bank,path=path,bytes=8192,SHA256=H(part)))
    literal=[data_label(raw,bundle,'src/bill_flare_lifetime.inc','BillFlareLate0'),
      data_label(raw,bundle,'src/crossover_helper_data.inc','HpDataXLo',relocate=True),
      data_label(raw,bundle,'src/parodius_art.inc','PnRecordV1N24'),
      data_label(raw,bundle,'src/mac_roster_data.inc','MacRosterRLo'),
      data_label(raw,bundle,'src/rogue_dawn_control.s','RdControlMorphByteWindow')]
    material.extend(literal)
    anchors={
      (3,0xb2a0):(0xb29e,'8d0720'),(3,0xb2b2):(0xb2b0,'8d0720'),
      (10,0xb668):(0xb667,'ad6c7f'),(10,0xbb31):(0xbb2f,'8d156c'),
      (25,0xbcff):(0xbcfe,'0d6c7f'),(27,0xa02b):(0xa029,'8d0620'),
      (36,0xb566):(0xb565,'d020'),(37,0xa3b5):(0xa3b3,'8d166c'),
      (61,0xa654):(0xa652,'8d656c'),(61,0xa65a):(0xa658,'8d666c'),
      (61,0xbd45):(0xbd43,'8d656c'),(63,0xa17e):(0xa17c,'8d0720'),
      (66,0xb001):(0xafff,'8d0720'),(66,0xb014):(0xb012,'8d0720'),
      (79,0xb88a):(0xb889,'696c'),(96,0xae99):(0xae98,'ec20c8'),
      (97,0xa3ca):(0xa3c9,'bd6cc3'),(99,0xa015):(0xa013,'8d0720'),
      (99,0xa02c):(0xa02a,'8d0720'),(99,0xa2da):(0xa2d8,'8d0720'),
      (99,0xa2f1):(0xa2ef,'8d0720'),(116,0xa9e5):(0xa9e3,'8d0720'),
      (116,0xa9f1):(0xa9ef,'8d0720'),(123,0xaf5c):(0xaf5b,'d06c'),
      (126,0xa072):(0xa070,'8d0720')}
    publishers={}
    # The loop's only JMP is reached after DEX makesX1: its preceding map
    # necessarily usedX2. No header byte or incoming mapper controls this.
    p=pin(5,0xbfe4,'a2038ea17d8e1651ade0dfc9aad008cae001d0ee4c31cd')
    p.update(mapped_C=2,reason='AtJMPBFF8, CPX1 succeeded after DEX; last STX5116 was2. Entry is BFE4, not the numeric C target.')
    publishers[5,0xbff8]=p
    # Arthur's genuine declared native-kernel frame owns C63, independently
    # of the separate C70 cookie checker (which brackets and restores C).
    p=pin(26,0xbf01,'0848ad0260c920f003682860688dad5c688dae5ca50348a50448ada17d48a9bf8da17d8d1651')
    p.update(mapped_C=63,reason='ArDispatch selected32 native bracket mapsBF before ArHostMovement/ArStep; ArNativeDagger/Torch are declaredC63 SHOTS.')
    publishers[26,0xb975]=p;publishers[26,0xb97f]=p
    p=pin(118,0xb61f,'ad0260c919d008a9d08da17d8d165160')
    p.update(mapped_C=80,reason='S2GraphicsBank selected25 native service bracket; JMP CD16 is its existing service row.')
    publishers[63,0xab33]=p
    p=pin(63,0xae75,'a9d08da17d8d16512025cd')
    p.update(mapped_C=80,reason='Literal C80 publication immediately before JSRCD25; original callerC restored after return.')
    publishers[63,0xae7d]=p
    p=pin(77,0xbfed,'ada17d48a9f48da17d8d16514c7fce')
    p.update(mapped_C=116,reason='PnHudCancelGateway explicitly mapsF4 before CE7F; source-owned bracket.')
    publishers[77,0xbff9]=p
    p=pin(90,0xaecc,'ada17d48a9db8da17da9db8d16518d6a01a9bd8d6c01a9b18d6d01a9dc205a01688da17d8d1651ad71058d5a0760')
    p.update(mapped_C=91,reason='MbMappedStep owns C91 before original A92M3Step; kick atA686 calls C91D0C7; C restored only after fullM3Step.')
    publishers[92,0xa686]=p
    assert get(raw,92,0xa686,3)==bytes.fromhex('20c7d0')
    own={34:('XG_BASS_GFX','src/bass_source_sfx.s'),36:('XG_SOPHIA_GFX','src/sophia_math.s'),
      63:('ARTHUR_SHOTS','tools/audit/arthur_fragment_host_v5.py'),
      85:('DRAGON_POWER_ART','tools/audit/dragon_power_gameplay_consumers_v4.py'),
      91:('RODATA','tools/reference/smb3plus_peach_float_1031_v3.s'),
      97:('ROGUE_AUDIO_DRIVER_C97','src/rogue_dawn_audio_reader_v6.s'),
      116:('PN_HUD_QUEUE','src/parodius_hud_queue.s')}
    def number(v):return int(v,0)if isinstance(v,str)else v
    for bank,pc,op,target,owner in rows:
        key=bank,pc;at=16+bank*8192+(pc&8191)
        if key in publishers:
            assert publishers[key]['mapped_C']!=62
            out.append(dict(bank=bank,PC=pc,kind='explicit/source-native C bracket',witness=publishers[key]));continue
        if key in anchors:
            start,code=anchors[key];out.append(operand_alias(raw,bank,pc,start,code,'actual instruction operand, not C control'));continue
        if bank in music:
            out.append(dict(bank=bank,PC=pc,kind='whole exact immutable source music asset',path=music[bank]));continue
        match=next((m for m in literal if m['offset']<=at and at+3<=m['offset']+m['bytes']),None)
        if match:
            out.append(dict(bank=bank,PC=pc,kind='source-declared literal/parallel data',source=match));continue
        if(bank,pc)==(14,0xaa15):
            # The authentic imported audio entry is B200, not this original
            # donor data/code below its admitted engine interval.
            assert get(raw,14,pc-3,10)==bytes.fromhex('0c0ccc4ccccc0004ecfc')
            out.append(dict(bank=bank,PC=pc,kind='Metroid imported pre-engine donor data; admitted engineB200..<C000',source='tools/audit/check_shared_ff_lease_ram_metroid_1203.py'));continue
        if(bank,pc)==(64,0xb80c):
            assert w.address(bundle,'ProtoMm3::music_ending_pulse_2_break_1')==0xb809
            assert get(raw,bank,pc-3,7)==bytes.fromhex('8d6d8c6c01cd01')
            out.append(dict(bank=bank,PC=pc,kind='ProtoMm3 ending-channel stream bytecode',source='src/protoman_audio_kernel.inc',root=0xb809));continue
        if bank in own:
            segment,path=own[bank]
            matches=[s for s in bundle['segs'].values()if s['name'].strip('"')==segment
                and'ooffs'in s and number(s['ooffs'])<=at<number(s['ooffs'])+number(s['size'])]
            assert matches,(bank,hex(pc),segment)
            s=matches[0];logical=number(s['start'])+at-number(s['ooffs'])
            assert 0xc000<=logical<0xe000 and bank!=62
            # Source C97's virtual reader remaps A only. The other actual
            # owning functions/branches use their declared C entry window.
            if bank==97:assert '$5116'not in(ROOT/path).read_text()
            out.append(dict(bank=bank,PC=pc,logical_PC=logical,target=target,
                kind='own declared C-window function; existing mapped-entry ABI',segment=segment,source=path,
                segment_SHA256=H(raw[number(s['ooffs']):number(s['ooffs'])+number(s['size'])])))
            continue
        if bank==116:
            raise AssertionError(('Unhandled native VRAM C context',hex(pc)))
        raise AssertionError(('Unclassified C alias',bank,hex(pc),hex(target)))
    assert len(out)==101
    return dict(passed=True,control_aliases=out,material=material,
        source_contract='Initialized existing mapper/source entry ABI only. No assertion that physical62 is globally impossible atC; no arbitrary A-alias execution of C-linked workers or invented indirect pointers.',
        explicitly_published_C_views=sorted({p['mapped_C']for p in publishers.values()}),
        code_and_data_are_distinguished=True)


def qualify_partial(raw):
    """Durable known facts; explicit remaining obligations, never a runtime pass."""
    raw=bytes(raw);q=collect(raw);bundle=Layout.D.Gates.Main.T.W.Symbols.bundle()
    local=local_readers(raw,q,bundle);fixed=fixed_readers(raw,q)
    tagged=tagged_literals(raw,q,bundle);retire=s2_retirement(raw)
    aliases=C_aliases(raw,q,bundle)
    return dict(passed=False,source_CPU_only=True,Mesen=False,input_SHA256=H(raw),
        candidate_SHA256=Candidate.CANDIDATE,fresh12_census=q,local_readers=local,
        fixed_readers=fixed,tagged_literals=tagged,C_window=aliases,previous25_retirement=retire,
        remaining=['previous25 exact tail join and actual mode0 SoundTest scratch scope'],
        output_files=1,source_SHA256=H(Path(__file__).read_bytes()))


def scratch_known(raw):
    """Actual ordinary22 read/write domains plus the exact previous25 delta.

    The initialized-pointer and nonnested/live-stack contracts are the same
    as the retained graphs. This is not an all-hero SoundTest scratch theorem.
    """
    import check_shared_ff_body_readers_1203 as R
    import check_shared_ff_window_writers_1203 as W
    import check_shared_nmi_admission_1130 as Admission
    import compose_shared_nmi_admission_1130 as Nmi
    audio,ap=R.graph(R.Audio,raw,'heads',22);ah=audio.pop('_heads')
    video,vp=R.graph(R.Video,raw,'seen');vh=video.pop('_heads')
    aux,xh=R.auxiliary_graph(raw)
    groups=(('ordinary_guest22',list(W.rows(ah,False))),
        ('video',list(W.rows(vh,True))),('aux22',list(W.rows(xh,True))))
    rows=[]
    for name,heads in groups:
        hits=[];indirect=[];peeks=[];resident=[];txs=[]
        for bank,pc,mn,mode,operand in heads:
            if mn=='TXS':txs.append((bank,pc))
            if mn not in READS|W.WRITES or mode in('imm','imp','acc'):continue
            if mode in('inx','iny','ind'):indirect.append((bank,pc,mn,mode,operand));continue
            domain=W.domain(mode,operand)
            if any(v<0x2000 and(v&0x7ff)in(3,4)for v in domain):hits.append((bank,pc,mn,mode,operand))
            if any(0x100<=v<0x200 for v in domain):
                record=(bank,pc,mn,mode,operand)
                if mode=='abs'and 0x100<=operand<=0x17a:resident.append(record)
                else:peeks.append(record)
        assert not txs
        if name=='video':assert hits==[(127,0xe01d,'ROL','zpx',0xdd)]
        else:assert not hits
        rows.append(dict(name=name,heads=len(heads),conservative_R0_R1_hits=hits,
            all_indirect_memory_heads=indirect,direct_page1_peeks=peeks,
            allocated_page1_absolute_fields=resident,TXS=txs))
    assert [r['heads']for r in rows]==[1295,998,642]
    controller=bytes.fromhex('a9028d1440ad7a078d0120a20186dc8e1640ca8e1640ad17402903c90136ddad16402903c90126dc90ec60')
    assert get(raw,127,0xe000,len(controller))==controller
    assert rows[0]['all_indirect_memory_heads']==[]
    assert all(r[3]=='iny'and r[4]==0 for r in rows[1]['all_indirect_memory_heads'])
    assert len(rows[1]['all_indirect_memory_heads'])==13
    assert sorted(rows[2]['all_indirect_memory_heads'])==[
        (38,0xcb14,'LDA','iny',0xde),(38,0xcb7a,'LDA','iny',0xe5),
        (38,0xcb90,'STA','iny',0xe3),(38,0xcba4,'LDA','iny',0xde)]
    pointer=R.pointer_domains(raw,xh,vh)
    assert pointer['passed']
    # Stack-indexed read belongs to ReadSongPointer's own two PHA cells.
    assert rows[0]['direct_page1_peeks']==rows[1]['direct_page1_peeks']==[],[(r['name'],r['direct_page1_peeks'])for r in rows]
    assert rows[2]['direct_page1_peeks']==[(38,0xc1c6,'LDA','abx',0x102)]
    song=get(raw,38,0xc1c2,30)
    assert song==bytes.fromhex('488a48babd0201aabdfcc08d396fbd3ec185debd80c185df68aa68a5df60')
    irq=get(raw,126,0x8000,68)
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    assert b'\xa9\x00\x24\x03' in irq
    # Bind the retained real Full/Direct routing, not an assumed driver map.
    for at,old,new,role in Nmi.changes():assert raw[at:at+len(new)]==new
    ingress=Admission.ingress(raw)
    retire=s2_retirement(raw)
    return dict(passed=True,ordinary_selected22_read_write_domains=rows,
        graph_AST_SHA256=dict(audio=ap,video=vp),typed_indirect_pointer_domains=pointer,
        controller=dict(start=0xe000,bytes=controller.hex(),ROL_actual_X=0,
            reason='Entry LDX1/DEX executes before reads; noXwriter/callee in controller loop, actual destinationDD not03/04.'),
        IRQ=dict(SHA256=H(irq),R0_access='BIT03 withA0 is timing-only: Zconstant1, N/Vunconsumed beforeRTI; C unchanged.',zero_access_claim=False),
        interrupted_backup=dict(TXS_in_all3_graphs=0,sole_stack_indexed_reader=dict(bank=38,PC=0xc1c6,own_PHA_cells=2,bytes=song.hex()),
            contract='Balanced hardware/JSR/PHA stack, initialized nonwrapped/nonoverflowing live frames above the existing resident0100..017A allocation. Allocated absolute page1 fields are recorded separately, not masked. No graph reads or edits the interrupted caller saved R0/R1 cells.'),
        actual_ingress=ingress,previous25_retirement=retire,
        previous25_full_tail_join_qualified=False,
        mode0_all_inner_SoundTest_drivers_qualified=False,
        scope='Ordinary Selected22 native audio/video/auxiliary. Exact S2 retirement delta is separate; its semantic join and genuine Mode0 gate ancestry must be bound by the integration proof. No whole all-hero SoundTest claim.')


def qualify(raw,candidate=None):
    """Fresh twelve-gate finite reader ledger, with explicit protocol residual."""
    import check_shared_ff_hot_draw_ingress_1203 as Earlier
    raw=bytes(raw);assert H(raw)==Candidate.PARENT==Layout.PARENT
    image=Candidate.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert H(image)==Candidate.CANDIDATE and Candidate.inverse(image)==raw
    q=qualify_partial(raw);e=Earlier.e_domain(raw)
    assert 62 not in e['admitted_E_physical_banks']
    assert not any(q['fresh12_census'][key]for key in('canonical_SFC_patterns','public144','private4_tagged_patterns','RDA224_BE_views'))
    # New code changes only the declared bank62 gate grants and explicit
    # header/entry hooks, plus the separately-owned bank63 Main-end helper.
    # The source routines/data used to classify other physical aliases stay
    # unchanged; no C/E alias is waved away because the bytes were unchanged.
    for bank in range(128):
        if bank not in(62,63):assert get(raw,bank,0xa000,8192)==get(image,bank,0xa000,8192)
    protocol=scratch_known(raw)
    paths={Path(__file__),Path(Candidate.__file__),Path(Layout.__file__),Path(Private.__file__),Path(Residency.__file__),Path(Earlier.__file__),
        ROOT/'src/crossover_helper_data.inc',ROOT/'src/crossover_helpers.s',ROOT/'src/game.s',ROOT/'src/reset.s',
        ROOT/'src/bill_flare_lifetime.inc',ROOT/'src/parodius_art.inc',ROOT/'src/mac_roster_data.inc',
        ROOT/'src/mac_roster.s',ROOT/'src/rogue_dawn_control.s',ROOT/'src/rogue_dawn_audio_pages_v3.s',
        ROOT/'src/bass_source_sfx.s',ROOT/'src/bass_audio.s',ROOT/'src/sophia_math.s',
        ROOT/'src/parodius_hud_queue.s',ROOT/'src/nmi_vram_fast.s',ROOT/'src/protoman_audio_kernel.inc',
        ROOT/'src/rogue_dawn_audio_reader_v6.s',ROOT/'src/smb2_roster_render.s',
        ROOT/'src/guest_audio.s',ROOT/'src/sound_test.s',ROOT/'src/music_drivers/vanilla_music.s',
        ROOT/'tools/audit/prepare_smb3plus_kick_host_1031_v1.py',
        ROOT/'tools/audit/prepare_smb2_late_lives_palette_v6.py',ROOT/'tools/audit/arthur_fragment_host_v5.py',
        ROOT/'tools/audit/arthur_build_host_glue_v4.py',ROOT/'tools/audit/dragon_power_gameplay_consumers_v4.py',
        ROOT/'tools/reference/smb3plus_peach_float_1031_v3.s',ROOT/'tools/reference/thomas_resident_1031_v3.s',
        ROOT/'tools/reference/native_audio_frame_token_1110_v1.s',ROOT/'audio/bass/water-shield.dmc',
        ROOT/'docs/qa/checkpoints/2026-10-30/smb2-current-world-sfx-source/source-only.zip'}
    for group in(q['tagged_literals']['exact_source_data'],q['C_window']['material']):
        for row in group:
            if row.get('path')or row.get('source'):paths.add(ROOT/(row.get('path')or row['source']))
    paths.update(ROOT/p for p in e['asset_paths'])
    paths.update(Path(m.__file__).resolve()for m in tuple(sys.modules.values())
        if getattr(m,'__file__',None)and Path(m.__file__).suffix=='.py'
        and(Path(m.__file__).resolve().is_relative_to(ROOT)or'py65'in Path(m.__file__).parts))
    q.update(passed=True,funding_reader_ledger_complete=True,read_only_source_funding=True,
        runtime_qualified=False,R0_protocol_complete=False,ordinary22_scratch=protocol,
        E_window=dict(actual_source_residency=e,physical62_not_in_admitted_E_views=True),
        candidate_other_banks_byte_exact=True,
        remaining=['Previous25 exact S2→ordinary22 full-tail semantic join; known exact delta is retained.',
            'Genuine Mode0 ancestry: menu uses ROM-only FwPreviewChunk; synthetic raw exported cold-API calls during foreign SoundTest are outside current initialized source scope. Actual caller/table binding is integration obligation.'],
        source_contract='Finite fresh12 code/data-reader ledger under initialized declared mapper/control/data-pointer domains. No arbitrary invented pointer/mapping, no raw A-alias execution of C-linked workers, no new runtime or memory allocation. Existing cold/public function and interrupt CPU qualification is external.',
        bindings={p.resolve().relative_to(ROOT).as_posix()if p.resolve().is_relative_to(ROOT)else p.resolve().as_posix():H(p.read_bytes())for p in paths})
    return q


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=qualify(Layout.D.Fixture.ROM.read_bytes())
    encoded=json.dumps(result,separators=(',',':'))+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(encoded,encoding='utf-8',newline='\n')
    print('FF_GATE_FUNDING_READERS '+json.dumps(dict(passed=result['passed'],
        funding_reader_ledger_complete=result['funding_reader_ledger_complete'],R0_protocol_complete=result['R0_protocol_complete'],
        source_SHA256=H(Path(__file__).read_bytes()),receipt_SHA256=H(encoded.encode()),
        counts=result['fresh12_census']['counts'],bindings=len(result['bindings']),remaining=result['remaining']),separators=(',',':')),flush=True)
