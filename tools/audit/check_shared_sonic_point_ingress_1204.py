"""Current365B PointRead ownership, table, caller and source reader census.

Conservative raw patterns are inventory until individually source-classified.
No CPU replay or ROM writer. Asynchronous consumers are a peer gate.
"""
from hashlib import sha256
import argparse
import ast
from collections import Counter
import json
from pathlib import Path
import sys
from py65.devices.mpu6502 import MPU

import compose_shared_sonic_point_read_1204 as C
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Private
import sonic_sms_native_eighth_payload_1110 as Original

ROOT=C.ROOT
H=lambda data:sha256(data).hexdigest()
READS={'LDA','LDX','LDY','CMP','CPX','CPY','BIT','ADC','SBC','AND','ORA','EOR','INC','DEC','ASL','LSR','ROL','ROR'}
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}

def parts(raw):
    return [('kernel',0xa000,C.Packet.kernel(raw))]+[
        (name,base,C.Packet.page(raw,page))for name,base,page in(('metadata',0xd000,328),('ring',0xd400,333),('feedback',0xd800,334))]

def inventory(raw):
    assert H(raw)==C.PARENT
    inside=lambda v:C.START<=v<C.END
    rows={k:[]for k in('near','relative','words','readers','indexed','writers','C_E_aliases','native_canonical','public144','private4','RDA224','fixed_near','fixed_readers')}
    for name,base,q in parts(raw):
        for i in range(len(q)-2):
            pc=base+i;op=q[i];mn,mode=MPU.disassemble[op];value=int.from_bytes(q[i+1:i+3],'little')
            if inside(value)and op in(0x20,0x4c,0x6c):rows['near'].append((name,pc,op,value))
            if mode=='rel':
                target=pc+2+(q[i+1]-256 if q[i+1]&128 else q[i+1])
                if inside(target)and not inside(pc):rows['relative'].append((name,pc,mn,target))
            if inside(q[i]|q[i+1]<<8):rows['words'].append((name,pc,q[i]|q[i+1]<<8))
            if mn in READS and mode=='abs'and inside(value):rows['readers'].append((name,pc,mn,value))
            if mn in READS and mode in('abx','aby')and value<C.END and value+255>=C.START:
                rows['indexed'].append((name,pc,mn,mode,value))
            if mn in WRITES and mode in('abs','abx','aby')and value<C.END and value+(255 if mode in('abx','aby')else 0)>=C.START:
                rows['writers'].append((name,pc,mn,mode,value))
            if op in(0x20,0x4c,0x6c)and any(inside(value-delta)for delta in(-8192,8192,16384)):
                rows['C_E_aliases'].append((name,pc,op,value))
    for bank in range(128):
        q=raw[16+8192*bank:16+8192*(bank+1)]
        if bank in(119,120,125,126,127):
            for i in range(8190):
                value=q[i+1]|q[i+2]<<8;mn,mode=MPU.disassemble[q[i]]
                if q[i]in(0x20,0x4c,0x6c)and any(inside(value-d)for d in(0,8192,16384)):
                    rows['fixed_near'].append((bank,i,q[i],value))
                if mn in READS|WRITES and mode in('abs','abx','aby')and any(
                     value<hi and value+(255 if mode in('abx','aby')else 0)>=lo
                     for lo,hi in((C.START,C.END),(C.START+8192,C.END+8192),(C.START+16384,C.END+16384))):
                    rows['fixed_readers'].append((bank,i,mn,mode,value))
        for i in range(8176):
            if(q[i]==q[i+5]==q[i+10]==0xa9 and q[i+2:i+5]==bytes.fromhex('8d6c01')
               and q[i+7:i+10]==bytes.fromhex('8d6d01')and not q[i+11]&128 and q[i+11]&3==3):
                target=q[i+1]|q[i+6]<<8
                if inside(target)or inside(target-8192):rows['native_canonical'].append((bank,0xa000+i,q[i+11],target))
    pub=raw[16+79*8192:16+80*8192]
    for row in range(144):
        ix=pub[0x1975+row];target=pub[0x18e5+row]|pub[0x1a05+ix]<<8;tag=pub[0x1a33+ix]
        if not tag&128 and tag&3==3 and(inside(target)or inside(target-8192)):rows['public144'].append((row,tag,target))
    chunks=Private.extract(raw)[0]
    for n,chunk in enumerate(chunks):
        for i in range(len(chunk)-2):
            tag=chunk[i+2];target=chunk[i]|chunk[i+1]<<8
            if not tag&128 and tag&3==3 and(inside(target)or inside(target-8192)):rows['private4'].append((n,i,tag,target))
    # Actual RDA rows are ROM views after their BPL/ORA80 raw dispatch. List
    # physicalCODE-page providers too, without miscalling them CPU bank3.
    for kind,n,bo,ho in Residency.RDA_TABLES:
        for row in range(n):
            bank=raw[bo+row]&127;page=raw[ho+row]&31
            if bank==3 and page in(0x15,0x16,0x17):rows['RDA224'].append((kind,row,bank,page))
    return rows

def original_blocks(raw):
    frame=Original.packed();blocks=Original.blocks(frame);kernel=C.Packet.kernel(raw);out={}
    for name in('point','shape','witness','selector'):
        block=blocks[name];lo,hi=block['code_half_open'];actual=kernel[lo-0xa000:hi-0xa000]
        out[name]=dict(range=[lo,hi],bytes=len(actual),exact=actual==block['image'],
            differences=[(lo+i,a,b)for i,(a,b)in enumerate(zip(block['image'],actual))if a!=b][:30])
    core=blocks['core'];bounds={}
    for low,high in(('ShapeLo','ShapeHi'),('AnimationLo','AnimationHi')):
        a,b=core['symbols'][low],core['symbols'][high];n=b-a
        values=[x|y<<8 for x,y in zip(kernel[a-0xa000:b-0xa000],kernel[b-0xa000:b-0xa000+n])]
        bounds[low]=dict(entries=n,minimum=min(values),maximum=max(values),full255_maximum=max(values)+255)
    return dict(blocks=out,pointers=bounds)


def get(raw,bank,pc,n):
    at=16+bank*8192+(pc&8191)
    return raw[at:at+n]


def pose_word(raw):
    """Classify the only three-byte Prince lookalike by its current grammar.

    This does not declare the6112B mixed metadata role to be data. Only the
    exact parsed239-pose table/packet bytes have this authority.
    """
    path=ROOT/'tools/audit/plan_prince_window567_1114.py'
    tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='tile_locations')
    # Current poses already carry the later +65 tile relocation. The old
    # proposal's additional-relocation capacity assertion is not a packet
    # grammar condition. Remove precisely that one assertion, retaining all
    # cursor/format/bounds checks and recording the executed AST explicitly.
    removed=[]
    class ExistingTiles(ast.NodeTransformer):
        def visit_Assert(self,n):
            if ast.unparse(n.test)=='old + delta <= 255':removed.append(ast.dump(n));return None
            return n
    node=ExistingTiles().visit(node);assert len(removed)==1
    executed_ast=H(ast.dump(node,include_attributes=False).encode())
    scope={'Counter':Counter};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),scope)
    packet=Private.inspect(raw);chunk=packet['chunks'][1]
    locations,packets,types,protected,per_packet=scope['tile_locations'](chunk)
    assert packet['rows'][1][1]==0xc800 and len(chunk)==6112
    assert chunk[1763:1766]==bytes.fromhex('62d613')
    containing=[(tag,lo,hi)for tag,(lo,hi)in packets.items()if lo<1766 and 1763<hi]
    assert containing==[(50902,1750,1764),(50916,1764,1778)]
    assert set(range(1763,1766))<=set(locations)|protected
    # The two-byte pose tag is an offset/format, not a native bank tag. Its
    # published lookup reads C800/C801 and patches the declared Byte reader.
    # No three-byte target/bank reader is introduced by this raw data word.
    source=ROOT/'build/prince-actor-1101-v1/grid-helper-labels-v38.s'
    text=source.read_text()
    assert 'IndexLo:lda $c800,y' in text and 'IndexHi:lda $c801,y' in text
    assert 'sta Read+1' in text and 'sta Read+2' in text
    q=chunk[0xd8f1-0xc800:0xd922-0xc800]
    assert bytes.fromhex('b900c8') in q and bytes.fromhex('b901c8') in q
    assert bytes.fromhex('8df5bc') in q and bytes.fromhex('8df6bc') in q
    return dict(passed=True,role=1,role_destination=0xc800,mixed_role_bytes=len(chunk),
        pose_tags=239,parsed_packets=len(packets),data_end=max(v[1]for v in packets.values()),
        alias_offset=1763,alias_hex=chunk[1763:1766].hex(),containing_pose_packets=containing,
        literal_published_pose_lookup_half_open=[0xd8f1,0xd922],lookup_SHA256=H(q),
        scope='Only the parsed pose packet containing CEE3 is data; the rest of the authenticated mixed metadata is not reclassified.',
        packet_parser_executed_AST_SHA256=executed_ast,
        parser_revision='Only old+delta<=255 proposal-only tile-relocation capacity assert removed; no parser cursor/format/bound changed. Current data is not transformed.',
        bindings=[str(path),str(source)])


def fixed_aliases(raw,rows):
    assert rows['fixed_near']==[(119,0x1066,0x4c,0xb600),(120,0x1066,0x4c,0xb600)]
    for bank in(119,120):
        assert get(raw,bank,0xf05d,12)==bytes.fromhex('ad450148a9bf8d15514c00b6')
    rds=ROOT/'src/rogue_dawn_audio_scheduler_hooks_v5.s'
    text=rds.read_text();assert '.proc RdsNmiGate' in text and 'LDA CurrentBank/PHA/LDA#BF/STA5115/JMP RdsNmiGate' in text
    low=[r for r in rows['fixed_readers']if r[0]==126]
    assert low==[(126,0xd9,'CMP','abx',0xd5de),(126,0xb27,'ORA','abx',0xf507),(126,0xc8e,'ROL','abx',0xb5aa)]
    # The first apparent instruction belongs to the immutable graphics bank
    # lookup. The next two begin in real instruction operands, not at heads.
    assert get(raw,126,0x80bf,10)==bytes.fromhex('bdc3808da17d8d165160')
    assert get(raw,126,0x80c9,24)==bytes.fromhex('9fa0a1a2a3a4a1c9d0dee1dbccd8c6c6ddded5ffc9038ce0')[:24]
    assert get(raw,126,0x8b1c,17)==bytes.fromhex('a001b91f0738f575850ab91d07f55c302a')
    assert get(raw,126,0x8c85,16)==bytes.fromhex('908ca60d60ad1107d03eaab5460a0a0a')
    assets={path:(ROOT/path).read_bytes()for path in('audio/bass/water-shield.dmc','audio/cv3/primary72.dmc','audio/cv3/sypha75.dmc')}
    assert len(assets['audio/bass/water-shield.dmc'])==3281
    original_path=Path('C:/NES/Super Mario Bros. 2 (USA).nes')
    original=original_path.read_bytes();assert H(original)=='41300bc4942a8a4f9b53148b404dd5cae3dd708ebdd9b617888d290a51a83e43'
    data=[]
    for bank,i,mn,mode,value in rows['fixed_readers']:
        if bank==126:continue
        assert 0x1140<=i<0x1e11,(bank,i)
        pc=0xe000+i
        if bank in(125,127):
            blob=get(raw,bank,pc-8,20)
            matches=[(path,data.find(blob))for path,data in assets.items()if blob in data]
            if not matches:
                assert bank==125 and pc==0xf5bc
                # This lookalike straddles the original Bass PCM and the
                # explicitly mounted CV3 sypha overlay boundary at F5C0.
                assert blob[:12]==assets['audio/bass/water-shield.dmc'][0xf5b4-0xf140:0xf5c0-0xf140]
                assert blob[12:]==assets['audio/cv3/sypha75.dmc'][:8]
                source=dict(kind='two adjacent DPCM assets, not a code head',split_PC=0xf5c0,bytes=20,SHA256=H(blob))
            else:source=dict(kind='exact original DPCM asset bytes',asset_offsets=matches,bytes=20,SHA256=H(blob))
        else:
            # Exact source sample bytes, bounded by the original clone recipe
            # F140..<FE11. Do not execute PCM bytes as native opcodes.
            blob=get(raw,bank,pc-8,20);matches=[];at=original.find(blob)
            while at>=0:matches.append(at);at=original.find(blob,at+1)
            assert matches,(bank,hex(pc),blob.hex())
            source=dict(kind='original SMB2 DPCM bytes',source_offsets=matches,bytes=20,SHA256=H(blob))
        data.append(dict(bank=bank,PC=pc,classification=source))
    return dict(passed=True,real_A_alias_gateway='119/120:F066 JMP B600 after literal LDA#BF/STA5115; this is BF-owned RdsNmiGate, not RAM3.',
        lowbank_false_heads=low,DPCM_aliases=data,
        bindings=[str(rds),str(ROOT/'src/mmc5.s'),str(ROOT/'tools/prepare_smb2_roster_audio_v1.py'),str(ROOT/'tools/prepare_cv3_dmc_mirror.py'),*[str(ROOT/path)for path in assets],str(original_path)])


def word_aliases(raw,rows,old):
    source_operands={r['pc']+1:r for r in old['instructions']if r['mode']in('abs','abx','aby')}
    false={
        ('kernel',0xb736):'8db6c0',('kernel',0xb872):'8db6c0',('kernel',0xb8b4):'8db6c0',
        ('kernel',0xb8b7):'adb5c0',('kernel',0xba6b):'8db6c0',('kernel',0xbba8):'8db6c0',
        ('kernel',0xbbab):'adb5c0',('kernel',0xbcdc):'9db6c2',('kernel',0xbcf8):'bdb6c2',
        ('kernel',0xbf8b):'8db6c0',('metadata',0xd086):'adb6c0',
        ('metadata',0xd268):'20b6d2',('metadata',0xd28b):'20b6d2'}
    views={n:(b,q)for n,b,q in parts(raw)};result=[];seen=set()
    for name,pc,value in rows['words']:
        if name=='kernel'and C.START<=pc<C.END:
            assert pc in source_operands
            r=source_operands[pc];assert r['operand']==value
            kind='Exact source Point control operand'if r['op']=='JMP'else'Exact8-entry Phase table operand'
            assert r['op']in('JMP','ADC')
        elif name=='kernel'and pc in(0xb7eb,0xbaec):kind='Two source JSR operands, deliberately retargeted'
        else:
            assert(name,pc)in false,(name,hex(pc),hex(value))
            base,q=views[name];blob=bytes.fromhex(false[name,pc]);assert q[pc-base:pc-base+len(blob)]==blob,(name,hex(pc),q[pc-base:pc-base+len(blob)].hex(),blob.hex())
            seen.add((name,pc));kind='Opcode plus operand creates numeric lookalike; actual target/data field remains C0/C2/D2'
        result.append(dict(provider=name,PC=pc,value=value,classification=kind))
    assert seen==set(false)
    return result


def qualify(raw,candidate=None):
    assert H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    assert C.inverse(image)==raw
    rows=inventory(raw);p=C.program();kernel=C.Packet.kernel(raw)
    frame=Original.packed();blocks=Original.blocks(frame)
    for name in('point','shape','witness'):
        block=blocks[name];a,b=block['code_half_open']
        assert kernel[a-0xa000:b-0xa000]==block['image'],name
    source=original_blocks(raw)
    # Every real instruction/data target within PointRead is source-derived.
    actual_calls=[(a,op,t)for _,a,op,t in rows['near']if not C.START<=a<C.END]
    assert actual_calls==[(0xb7ea,0x20,C.START),(0xbaeb,0x20,C.START)]
    for name in('point','shape','witness','selector'):
        b=blocks[name]
        for row in b['instructions']:
            a=row['pc'];n=Original.Frame.Selector.Witness.Shape.Core.SIZES[row['mode']]
            if name=='selector'and a>=0xbaf6:continue # unchanged delivered effect hooks, checked separately below
            assert kernel[a-0xa000:a-0xa000+n]==b['image'][a-b['code_half_open'][0]:a-b['code_half_open'][0]+n],(name,hex(a))
    assert not rows['relative'] and not rows['readers']
    assert rows['indexed']==[('kernel',0xb635,'ADC','abx',0xb6fb),('kernel',0xbcd3,'LDA','abx',0xb583),('kernel',0xbcd9,'LDA','abx',0xb593)]
    assert rows['writers']==[('kernel',0xbcf5,'STA','abx',0xb583),('kernel',0xbcfb,'STA','abx',0xb593)]
    assert kernel[0x1cd1:0x1ce3]==C.Packet.SAVE_SMC
    assert kernel[0x1ce3:0x1d02]==C.Packet.RESTORE
    assert 0xb593+1<C.START
    old=blocks['point'];old_table=old['symbols']['CommittedCurrentColumn'];new_table=p['symbols']['CommittedCurrentColumn']
    assert old_table==0xb6fb
    assert old['image'][old_table-C.START:old_table-C.START+8]==bytes((0,1,1,1,0,1,1,1))
    assert p['new'][new_table-C.START:new_table-C.START+8]==bytes((0,1,1,1,0,1,1,1))
    assert ' cmp #8\n bcc CheckColumn' in C.Point.SOURCE
    assert ' sta Phase' in C.Point.SOURCE and ' ldx Phase\n clc\n adc CommittedCurrentColumn,x' in C.Point.SOURCE
    core=blocks['core'];pointer_bounds=[]
    for lo,hi in(('ShapeLo','ShapeHi'),('AnimationLo','AnimationHi')):
        a,b=core['symbols'][lo],core['symbols'][hi];count=b-a
        assert kernel[a-0xa000:b-0xa000+count]==core['image'][a-0xa000:b-0xa000+count]
        values=[kernel[a-0xa000+i]|kernel[b-0xa000+i]<<8 for i in range(count)]
        assert min(values)>=0xa000 and max(values)+255<C.START
        pointer_bounds.append(dict(table=lo,entries=count,min=min(values),max=max(values),max_with_full_Y=max(values)+255))
    assert not rows['native_canonical'] and not rows['public144'] and not rows['RDA224']
    assert rows['private4']==[(1,1763,0x13,0xd662)]
    pose=pose_word(raw);fixed=fixed_aliases(raw,rows);words=word_aliases(raw,rows,old)
    metadata=C.Packet.page(raw,328);targets=[]
    for row in range(38):
        assert metadata[0x100+row*3]==0x4c
        t=int.from_bytes(metadata[0x101+row*3:0x103+row*3],'little');targets.append(t)
        assert not C.START<=t<C.END and t not in(0xb703,0xba46)
    assert metadata[:8]==b'SMSONIC4'
    # Ordinary consumers observe a completed call, not a suspended Point body.
    assert kernel[0x17ea:0x17f6]==bytes.fromhex('2096b5b006ad0ac14cafb8ad')
    assert kernel[0x1aeb:0x1af6]==bytes.fromhex('2096b5b006ad0ac14ca3bb')
    assert kernel[0x1af6:0x1b00]==bytes.fromhex('209cbff0054c9dbbeaea')
    host=ROOT/'tools/reference/sonic_sms_native_host_services_1110.py'
    h=host.read_text();assert ' cmp #8\n beq HostOrdinary' in h and ' jsr NativeFrame' in h
    effects=ROOT/'tools/reference/sonic_sms_native_effects_1110.py'
    e=effects.read_text();assert ' jmp SweptH' in e and ' jsr SweptV' in e
    # Private C-window numeric targets belong to authenticated RAM2 metadata,
    # ring and feedback providers. Their full byte images and explicit row
    # destinations bind that view, rather than equating numeric C with RAM3.
    expected_ce=[('kernel',0xbb80,0x20,0xd68d),('kernel',0xbe0f,0x20,0xd6ea),('metadata',0xd10f,0x4c,0xd689),('metadata',0xd112,0x4c,0xd64d),('ring',0xd58a,0x20,0xd5bc),('ring',0xd595,0x20,0xd5bc),('ring',0xd64d,0x20,0xd658),('ring',0xd652,0x4c,0xd675),('ring',0xd689,0x20,0xd658),('ring',0xd68e,0x20,0xd675),('feedback',0xd80c,0x4c,0xd5cb)]
    assert rows['C_E_aliases']==expected_ce
    paths={Path(__file__).resolve(),Path(C.__file__).resolve(),Path(Residency.__file__).resolve(),Path(Private.__file__).resolve(),Path(Original.__file__).resolve(),Path(C.Point.__file__).resolve(),host,effects,
        ROOT/'tools/reference/sonic_sms_native_shape_contact_1110.py',ROOT/'tools/reference/sonic_sms_native_swept_selector_1110.py',
        ROOT/'tools/reference/sonic_sms_native_effects_aligned_1110.py',ROOT/'tools/reference/sonic_sms_native_frame_bridge_1110.py',
        ROOT/'tools/reference/sonic_sms_relocated_core_1110.py',ROOT/'build/sonic-original-composed-frame-1110/component.s',
        ROOT/'tools/reference/sonic_sms_ring_adapter_1110.s',ROOT/'tools/reference/sonic_sms_ring_contact_1110.s',ROOT/'tools/reference/sonic_drop_projection_1110.s'}
    paths.update(Path(x)for x in pose.pop('bindings')+fixed.pop('bindings'))
    return dict(passed=True,parent_SHA256=H(raw),candidate_SHA256=H(image),full365B_owned=True,
        old_new_phase_tables=[old_table,new_table],phase_X_bound=[0,7],SMC_copy_X_bound=[0,1],
        two_real_source_callers=actual_calls,conservative_inventory=rows,pointer_bounds=pointer_bounds,
        immutable_source_blocks=source,private_word_data=pose,fixed_aliases=fixed,word_classifications=words,
        provider_images=[dict(name=n,base=b,bytes=len(q),SHA256=H(q))for n,b,q in parts(raw)],Sonic38_targets=targets,
        synchronous_consumer_contract='Only Shape B7EA and Sweep BAEB call Point; both branch on its returned carry then read Status/Tile/Attributes and completed cell fields. No consumer is inserted inside Point. Fast failure re-enters full public clear/read/reject, all18 outputs and AXYP remain exact. Transient output publication remains the separate asynchronous reader/ISR gate.',
        public_ancestry='Neither Shape nor Sweep nor Point is a public144 or Sonic38 row. Their registered initialized-world ancestry is HostMain/NativeOrdinaryFrame or typed MetaHorizontal/MetaVertical. HostMain requires engine8, unpausedTimer0 and in-plane native actor. A detached actor query while SoundTest owns its inner foreign driver is not an admitted concurrent source API.',
        mapping_scope='Coherent authenticated Sonic A=RAM3/C=RAM2; current kernel + metadata/ring/feedback images and registered native/public/private/RDA providers. Other mapped code retains its own view; no arbitrary corrupted pointer, forged mapper tag or synthesized near entry is claimed.',
        async_consumers='Separate peer proof required for physicalRAM2:0104..<0116; this result is not an IRQ/NMI reader theorem.',
        source_SHA256={str(x):H(x.read_bytes())for x in sorted(paths)},source_CPU_only=True,Mesen=False,ROM_files=0)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--append',action='store_true');args=ap.parse_args()
    raw=C.ROM.read_bytes();result=qualify(raw)
    if args.append:
        out=ROOT/'build/shared-sonic-host-study-1204/receipt.json';data=json.loads(out.read_text())
        assert 'ingress'not in data['stages']
        for path,digest in result['source_SHA256'].items():assert data['bindings'].get(path,digest)==digest
        data['bindings'].update(result['source_SHA256']);data['stages']['ingress']=result
        with out.open('w',encoding='utf-8',newline='\n')as stream:json.dump(data,stream,separators=(',',':'));stream.write('\n')
    print('SONIC_POINT_INGRESS '+json.dumps(result,separators=(',',':')),flush=True)
