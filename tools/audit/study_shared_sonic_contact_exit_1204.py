"""Unqualified memory-only Sonic row14 contact-return experiment.

The installed148B worker already jumps directly to same-mapped C2 metadata.
This experiment compacts its general stack construction and adds a typed
row14 return directly into the retained Co restore epilogue. No ROM writer,
cookie change, installation API, persistent state or new RAM allocation.
The extra41B padding/ingress and changed stack/ISR lifetimes are UNQUALIFIED.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import compose_shared_sonic_epoch_exit_1202 as Old
import compose_shared_sonic_point_read_1204 as Current
import check_shared_empty_sfx_mix_1202 as T
import check_shared_header_pair_1130 as Clone

H=lambda data:sha256(data).hexdigest()
ORIGIN,LIMIT=0xdaaf,0xdb80
OLD_SHA='28e8110bd52df1b8bcfdeb4580174a37cf6f3e133697179bb731d8503447573b'


def once(text,before,after):
    assert text.count(before)==1,(before,text.count(before))
    return text.replace(before,after)


@lru_cache(None)
def program():
    assert H(Old.program()['images']['EXIT'])==OLD_SHA
    source=Old.SOURCE
    source=once(source,' lda $0107,x\n sta $016c',
        ' lda $0107,x\n cmp #42\n beq Contact\n sta $016c')
    before=''' lda #$6d
 sta $0103,x
 lda #1
 sta $0104,x
 lda #$c1
 sta $0105,x
 lda #$3a
 sta $0106,x
 lda #$ab
 sta $0107,x
 inx
 inx
 txs
 dex
 dex
 lda $0111,x
 pha
 ldy $010e,x
 lda $010f,x
 tax
 plp
 lda $016a
 jmp ($016c)
'''
    after=''' inx
 inx
 inx
 inx
 inx
 inx
 inx
 txs
 lda #$ab
 pha
 lda #$3a
 pha
 lda #$c1
 pha
 ldy $0107,x
 lda $010a,x
 pha
 lda $0108,x
 tax
 plp
 lda $016a
 jmp $016b
'''
    source=once(source,before,after)
    source+='''
Contact:
 lda $0111,x
 pha
 ldy $010e,x
 plp
 jsr $d2f5
 php
 tsx
 sta $0111,x
 lda $0101,x
 sta $0112,x
 lda #0
 sta $0110,x
 inx
 inx
 inx
 inx
 inx
 inx
 inx
 inx
 txs
 lda #$c1
 sta $0145
 sta $5115
 jmp $ab4f
'''
    p=Old.assemble(source,{'EXIT':(ORIGIN,LIMIT-ORIGIN)})
    used=p['used']['EXIT'];image=p['images']['EXIT'][:used]
    assert used<=LIMIT-ORIGIN
    return dict(source=source,image=image,used=used,end=ORIGIN+used,
        symbols=p['symbols'],instructions=p['instructions'])


def mount(cpu):
    p=program();m=cpu.memory;n=p['used']
    old=Old.program()['images']['EXIT']+b'\xff'*(n-148)
    assert bytes(m.ram[2][ORIGIN-0xc000:ORIGIN-0xc000+n])==old
    m.ram[2][ORIGIN-0xc000:ORIGIN-0xc000+n]=p['image']
    m.raw_page(2,m.rawtags[2])


def state(cpu,new=False):
    m=cpu.memory;q=list(T.J.state(m));ram=list(q[3])
    if new:
        p=program();r=bytearray(ram[2]);lo=ORIGIN-0xc000
        assert bytes(r[lo:lo+p['used']])==p['image']
        r[lo:lo+p['used']]=Old.program()['images']['EXIT']+b'\xff'*(p['used']-148)
        ram[2]=bytes(r);q[3]=tuple(ram)
    q.append(T.peek(m,0x100,0x140))
    return tuple(q)


def pilot(raw):
    raw=bytes(raw);assert H(raw)==Current.CANDIDATE
    seeds=[];active=False
    class Capture(T.AuditCPU):
        def step(self):
            if active and T.point(self)==(2,Old.HOOK):
                seeds.append(Clone.clone(self))
            return super().step()
    rows=[]
    with T.context(),patch.object(T.N,'NesMPU',Capture),patch.object(T.Q.P.O.UI.F,'NesMPU',Capture):
        m=T.Q.P.start(raw,'SONIC')
        for _ in range(16):T.B.main_step(m,0,T.Trace())
        active=True;T.B.main_step(m,0,T.Trace());active=False
        assert len(seeds)==13
        for i,seed in enumerate(seeds):
            s=seed.sp;offset=seed.memory[0x107+s]
            pair=[Clone.clone(seed),Clone.clone(seed)];mount(pair[1])
            stop=(0xab70,s+17)
            costs=[]
            for c in pair:
                T.clear(c.memory);begin=c.processorCycles
                T.execute(c,stop);costs.append(c.processorCycles-begin)
            assert T.regs(pair[0])==T.regs(pair[1]),('endpoint',i,offset,list(map(T.regs,pair)))
            assert state(pair[0])==state(pair[1],True),('all application/private state',i,offset)
            sp=pair[0].sp
            assert T.peek(pair[0].memory,0x101+sp,0x200)==T.peek(pair[1].memory,0x101+sp,0x200)
            for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
                assert getattr(pair[0].memory,field)==getattr(pair[1].memory,field),(i,offset,field)
            history=[j for j in range(0x140,0x101+sp)if pair[0].memory[j]!=pair[1].memory[j]]
            rows.append(dict(index=i,offset=offset,cycles=costs,saved=costs[0]-costs[1],
                retained_dead_stack_difference=history,endpoint=T.regs(pair[0])))
    return dict(passed=True,qualified=False,parent_SHA256=H(raw),worker_bytes=program()['used'],
        existing_worker_bytes=148,extra_padding_bytes=program()['used']-148,
        rows=rows,total_source_Main_saving=sum(r['saved']for r in rows),
        exact_application_private_native0100_017A_live_stack_and_all_ordered_IO=True,
        limits=['Memory code-only experiment; original cookie identity intentionally retained.',
            'No fault/public/occupied/ISR/future-stack qualification.',
            'Padding beyond the existing148B worker remains an unqualified source lease.'])


def lease_inventory(raw):
    """Conservative actual-byte inventory; classifications are a separate gate."""
    import check_shared_sonic_point_ingress_1204 as I
    from py65.devices.mpu6502 import MPU
    assert H(raw)==Current.CANDIDATE
    base=Current.inverse(raw);original=Old.inverse(base);p=program()
    assert Old.Snapshot.page(original,334)[0x2af:0x380]==b'\xff'*209
    assert Old.Snapshot.page(raw,334)[0x343:0x380]==b'\xff'*61
    inside=lambda a:ORIGIN<=a<p['end']
    rows={k:[]for k in('near','relative','words','readers','indexed','writers',
        'native_numeric','canonical','public144','RDA224','private_canonical')}
    for name,b,q in I.parts(raw):
        for j in range(len(q)-2):
            pc=b+j;v=q[j+1]|q[j+2]<<8;mn,mode=MPU.disassemble[q[j]]
            if q[j]in(0x20,0x4c,0x6c)and inside(v):rows['near'].append((name,pc,q[j],v))
            if mode=='rel':
                d=pc+2+(q[j+1]-256 if q[j+1]&128 else q[j+1])
                if inside(d)and not inside(pc):rows['relative'].append((name,pc,d))
            if inside(q[j]|q[j+1]<<8):rows['words'].append((name,pc,q[j]|q[j+1]<<8))
            if mn in I.READS and mode=='abs'and inside(v):rows['readers'].append((name,pc,mn,v))
            if mn in I.READS and mode in('abx','aby')and v<p['end']and v+255>=ORIGIN:
                rows['indexed'].append((name,pc,mn,v))
            if mn in I.WRITES and mode in('abs','abx','aby')and v<p['end']and v+(255 if mode in('abx','aby')else 0)>=ORIGIN:
                rows['writers'].append((name,pc,mn,mode,v))
    def canonical(q):
        out=[]
        for j in range(len(q)-17):
            if(q[j]==q[j+5]==q[j+10]==0xa9 and q[j+2:j+5]==bytes.fromhex('8d6c01')
                and q[j+7:j+10]==bytes.fromhex('8d6d01')and q[j+11]&0x83==2
                and any(inside((q[j+1]|q[j+6]<<8)+d)for d in(0,8192))):
                out.append((j,q[j+11],q[j+1]|q[j+6]<<8))
        return out
    for bank in range(128):
        q=raw[16+8192*bank:16+8192*(bank+1)]
        for j in range(8190):
            v=q[j+1]|q[j+2]<<8
            if q[j]in(0x20,0x4c,0x6c)and any(inside(v+d)for d in(-8192,0,8192)):
                rows['native_numeric'].append((bank,j,q[j],v))
        rows['canonical'] += [(bank,*r)for r in canonical(q)]
    rows['canonical'] += [('CHR',*r)for r in canonical(raw[Old.Snapshot.CHR:])]
    for role,q in enumerate(I.Private.extract(raw)[0]):
        rows['private_canonical'] += [(role,*r)for r in canonical(q)]
    pub=raw[16+79*8192:16+80*8192]
    for row in range(144):
        ix=pub[0x1975+row];v=pub[0x18e5+row]|pub[0x1a05+ix]<<8;tag=pub[0x1a33+ix]
        if tag&0x83==2 and any(inside(v+d)for d in(0,8192)):rows['public144'].append((row,tag,v))
    for kind,n,bo,ho in I.Residency.RDA_TABLES:
        for row in range(n):
            if raw[bo+row]&127==2 and raw[ho+row]&31 in(26,27):
                rows['RDA224'].append((kind,row,raw[bo+row],raw[ho+row]))
    return dict(parent_SHA256=H(raw),original209FF=True,current61FF=True,rows=rows)


def lease(raw):
    import check_shared_sonic_point_ingress_1204 as I
    from py65.devices.mpu6502 import MPU
    inventory=lease_inventory(raw);r=inventory['rows'];p=program()
    assert r['near']==[('feedback',0xda7a,0x4c,ORIGIN),('feedback',0xdacc,0x4c,0xdad4)]
    assert not any(r[k]for k in('relative','readers','writers','canonical','public144','RDA224','private_canonical'))
    assert r['indexed']==[('feedback',0xd86e,'LDA',0xd9f0),('feedback',0xd87c,'LDA',0xd9f0),
        ('feedback',0xd981,'LDA',0xd9fb),('feedback',0xd987,'LDA',0xd9fa)]
    assert 0xd9f0+15<ORIGIN and 0xd9fb+2*5<ORIGIN
    word_pcs=(0xb5b4,0xb5c0,0xb5cc,0xb5ec,0xb653,0xb690)
    assert r['words']==[('kernel',pc,0xdb4c)for pc in word_pcs]+[
        ('feedback',0xda7b,ORIGIN),('feedback',0xdacd,0xdad4)]
    kernel=Current.Packet.kernel(raw)
    for pc in word_pcs:assert kernel[pc-0xa000:pc-0xa000+3]==bytes.fromhex('4cdbb6')
    old=Current.inverse(raw)
    assert H(Old.Snapshot.payload(old))==Old.PACKET
    bridge=I.qualify(old,raw)
    assert not any(ORIGIN<=v<p['end']for v in bridge['Sonic38_targets'])
    heads={r['pc']for r in p['instructions']}
    for ins in p['instructions']:
        if ins['mode']=='rel':assert ins['operand']in heads
    # The sole old external entry stays fixed. All internal absolute/relative
    # fixups are freshly assembled; all other authenticated providers remain.
    assert p['symbols']['Worker']==ORIGIN and p['symbols']['Accepted']==0xdad4
    external=[(x['pc'],x['op'],x['operand'])for x in p['instructions']
        if x['mode']=='abs'and x['op']in('JSR','JMP')and x['operand']not in heads]
    assert {v for _,_,v in external}=={0xb082,0x016b,0xd2f5,0xab4f}
    paths=[__file__,Old.__file__,Current.__file__,I.__file__,I.Residency.__file__,I.Private.__file__,
        'tools/reference/sonic_sms_ring_feedback_1110.py','tools/reference/sonic_sms_ring_feedback_1110.s',
        'tools/reference/sonic_current_auth_epoch_1122.s']
    return dict(passed=True,parent_SHA256=H(raw),owned_half_open=[2,ORIGIN,p['end']],
        original_source_padding_half_open=[2,ORIGIN,LIMIT],extra38_current_FF=True,
        conservative_inventory=inventory,point_provider_current_bridge=bridge,
        source_table_bounds='Feedback index0..15 and doubled drop index0..5 end atDA05, belowDAAF.',
        word_aliases='Six DB4C words are exact current Point JMP B6DB opcode/low-operand overlaps; other two are the existing worker hook/internal JMP operands.',
        external_control_heads=external,new_relative_targets_all_instruction_heads=True,
        mapping_scope='Registered initialized Sonic A3/C2 owner and authenticated packet providers. Native same-address A/C/E code keeps its own views; raw numeric native inventory is retained, not treated as private entries. Native/public144/RDA and decoded-private canonical private2 entry census is empty.',
        no_arbitrary_pointer_or_forged_native_near_entry_theorem=True,
        bindings={str(Path(x).resolve()):H(Path(x).read_bytes())for x in paths})


def compose(raw):
    raw=bytes(raw);assert H(raw)==Current.CANDIDATE
    p=program();image=bytearray(raw)
    at=Old.Snapshot.CHR+334*1024+(ORIGIN-0xd800)
    before=Old.program()['images']['EXIT']+b'\xff'*(p['used']-148)
    assert raw[at:at+p['used']]==before
    image[at:at+p['used']]=p['image']
    old_cookie=raw[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]
    assert old_cookie==b'\xa7\x2b\x01'+sha256(Old.Snapshot.payload(raw)).digest()[:13]
    new_cookie=b'\xa7\x2b\x01'+sha256(Old.Snapshot.payload(image)).digest()[:13]
    image[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]=new_cookie
    return bytes(image)


def inverse(image):
    image=bytes(image);p=program();raw=bytearray(image)
    at=Old.Snapshot.CHR+334*1024+(ORIGIN-0xd800)
    assert image[at:at+p['used']]==p['image']
    raw[at:at+p['used']]=Old.program()['images']['EXIT']+b'\xff'*(p['used']-148)
    raw[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]=b'\xa7\x2b\x01'+sha256(Old.Snapshot.payload(raw)).digest()[:13]
    raw=bytes(raw);assert H(raw)==Current.CANDIDATE and compose(raw)==image
    return raw


def normal_memory(m,new=False):
    q=list(T.J.state(m));ram=list(q[3]);lo=ORIGIN-0xc000;p=program()
    old=Old.program()['images']['EXIT']+b'\xff'*(p['used']-148)
    if new:
        assert bytes(ram[2][lo:lo+p['used']])==p['image']
        r=bytearray(ram[2]);r[lo:lo+p['used']]=old;ram[2]=bytes(r)
        parent=m.contact_parent;image=m.bundle['raw']
        delta=bytes(a^b for a,b in zip(parent[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16],
            image[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]))
        for bank in(2,3):
            r=bytearray(ram[bank]);header=r[0x1fe0:0x1ff0]
            if any(header):r[0x1fe0:0x1ff0]=bytes(a^b for a,b in zip(header,delta))
            ram[bank]=bytes(r)
        q[3]=tuple(ram)
    q.append(T.peek(m,0x100,0x140))
    return tuple(q)


def prepared_pair(raw,name):
    image=compose(raw);m=T.Q.P.start(raw,name);pair=[m,T.N.fork(m)]
    n=pair[1];n.bundle=dict(n.bundle,raw=image);n.contact_parent=raw
    # Mount after a genuinely earned common cold endpoint. This is not a
    # candidate cold-loader execution claim; Root owns that gate/native test.
    lo=ORIGIN-0xc000;p=program()
    if name in('SONIC','SUPER SONIC'):
        assert bytes(n.ram[2][lo:lo+148])==Old.program()['images']['EXIT']
        n.ram[2][lo:lo+p['used']]=p['image']
        cookie=image[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]
        for bank in(2,3):n.ram[bank][0x1fe0:0x1ff0]=cookie
    else:
        n.contact_foreign=True
    for win,tag in enumerate(tuple(n.rawtags)):n.raw_page(win,tag)
    return pair


def pair_equal(pair,endpoints,label):
    a,b=pair
    if getattr(b,'contact_foreign',False):
        assert T.J.state(a)==T.J.state(b),(label,'foreign complete state')
        assert T.peek(a,0x100,0x140)==T.peek(b,0x100,0x140)
    else:assert normal_memory(a)==normal_memory(b,True),(label,'complete state')
    assert endpoints[0]==endpoints[1],(label,'AXYP/SP/PC',endpoints)
    sp=endpoints[0][4]
    assert T.peek(a,0x101+sp,0x200)==T.peek(b,0x101+sp,0x200),(label,'live stack')
    for field in('joint_reads','joint_io_writes','joint_oam_dma','ppu_log','ram_writes'):
        assert getattr(a,field)==getattr(b,field),(label,field)


class MainTrace(T.Trace):
    def __init__(self):
        super().__init__();self.rows=[];self.tiles=[]
    def run(self,cpu,stop):
        def watch(c):
            if T.point(c)==(2,Old.HOOK):self.rows.append(c.memory[0x107+c.sp])
            if T.point(c)==(2,0xd1ae):self.tiles.append(c.a)
        T.execute(cpu,stop,watch);self.end=T.regs(cpu)
        cpu.memory.joint_last_Main=self.end


def main_pairs(raw,name,occupied=False):
    pair=prepared_pair(raw,name);rows=[]
    phases=[('warm',0,16),('idle',0,8),('right',1,8),('jumpRight',129,8),('left',2,8),('attack',64,8)]
    if occupied:phases=[('naturalRight',1,210),('jumpRight',129,32),('release',0,8),('attackRight',65,24),('left',2,8)]
    with_occupied=0;tile_set=set();hits=0
    for phase,pad,count in phases:
        for index in range(count):
            traces=[];cost=[]
            for m in pair:
                T.clear(m);trace=MainTrace();cost.append(T.B.main_step(m,pad,trace)[0]);traces.append(trace)
            pair_equal(pair,[t.end for t in traces],(name,phase,index))
            assert traces[0].rows==traces[1].rows and traces[0].tiles==traces[1].tiles
            actor=list(T.peek(pair[0],0x10,0x16));with_occupied+=any(actor)
            tile_set.update(traces[0].tiles);hits+=len(traces[0].rows)
            rows.append(dict(phase=phase,index=index,cycles=cost,saved=cost[0]-cost[1],
                epoch_offsets=traces[0].rows,native_query_tiles=traces[0].tiles,
                enemy_flags=actor,worldX=(pair[0][0x5c]<<8)|pair[0][0x75],
                engine=pair[0][0xf],ND=pair[0][0x139]))
    if occupied:assert with_occupied and any(v for v in tile_set),(name,'earned occupied/terrain coverage',with_occupied,tile_set)
    return dict(passed=True,name=name,actual_complete_Main_pairs=len(rows),rows=rows,
        occupied_updates=with_occupied,native_query_tile_set=sorted(tile_set),epoch_exits=hits,
        source_premounted_after_genuine_parent_cold=True,candidate_cold_loader_claim=False,
        all_native0100_017A_all33SMC_private_liveframe_and_literal_IO_exact=True)


def save_stage(name,result):
    import ast,json
    out=Path('build/shared-wwf-side-study-1203/receipt.json');q=json.loads(out.read_text())
    original=ast.parse(q['historical_pilot_python_source']);current=ast.parse(Path(__file__).read_text())
    functions={n.name:n for n in current.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    for n in original.body:
        if isinstance(n,(ast.FunctionDef,ast.ClassDef)):
            assert ast.dump(n,include_attributes=False)==ast.dump(functions[n.name],include_attributes=False)
    assert name not in q['stages'];q['stages'][name]=result
    q['current_source_SHA256']=H(Path(__file__).read_bytes())
    q['provenance']['historical_pilot_functions_AST_preserved']=True
    q['current_candidate_SHA256']=H(compose(Current.ROM.read_bytes()))
    q['current_stage_bindings']={str(Path(x).resolve()):H(Path(x).read_bytes())for x in(
        __file__,Old.__file__,Current.__file__,Clone.__file__,T.__file__,T.J.__file__,T.Strict.__file__,T.N.__file__,T.W.__file__,T.B.__file__)}
    out.write_text(json.dumps(q,sort_keys=True,separators=(',',':'))+'\n')
    return dict(stage=name,receipt_SHA256=H(out.read_bytes()),bytes=out.stat().st_size)


def capture_contacts(raw,name='SONIC'):
    seeds=[];active=False
    class Capture(T.AuditCPU):
        def step(self):
            if active and T.point(self)==(0xc1,0xb0b6):seeds.append(Clone.clone(self))
            return super().step()
    with patch.object(T.N,'NesMPU',Capture),patch.object(T.Q.P.O.UI.F,'NesMPU',Capture):
        m=T.Q.P.start(raw,name)
        for _ in range(16):T.B.main_step(m,0,T.Trace())
        active=True;T.B.main_step(m,0,T.Trace());active=False
    assert len(seeds)==4 and [c.y for c in seeds]==[3,4,5,6]
    return seeds


def callback_pairs(raw):
    from collections import Counter
    image=compose(raw);seeds=capture_contacts(raw);hist=Counter();groups=Counter();cases=0
    raw_tiles=set();faults=[]
    def run(seed,label,status=None,y=None,tile=None,change=None):
        nonlocal cases
        pair=[Clone.clone(seed),Clone.clone(seed,image)]
        mount(pair[1]);pair[1].memory.contact_parent=raw
        delta=bytes(a^b for a,b in zip(raw[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16],
            image[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]))
        for bank in(2,3):
            r=pair[1].memory.ram[bank]
            r[0x1fe0:0x1ff0]=bytes(a^b for a,b in zip(r[0x1fe0:0x1ff0],delta))
        for c in pair:
            if status is not None:c.p=status
            if y is not None:c.y=y
            if tile is not None:c.memory[0x300:0x4a0]=bytes([tile])*0x1a0
            if change:change(c.memory)
        s=seed.sp;stop=((seed.memory[0x104+s]|seed.memory[0x105+s]<<8)+1,s+5)
        cost=[];hits=[]
        for c in pair:
            T.clear(c.memory);begin=c.processorCycles;h=[]
            def watch(q):
                if T.point(q)==(2,ORIGIN):h.append(q.memory[0x107+q.sp])
                if T.point(q)==(2,0xd1ae):raw_tiles.add(q.a)
            T.execute(c,stop,watch);cost.append(c.processorCycles-begin);hits.append(h)
        pair_equal([c.memory for c in pair],list(map(T.regs,pair)),label)
        assert hits[0]==hits[1]
        hist[cost[0]-cost[1]]+=1;groups[label[0]]+=1;cases+=1
        return dict(label=label,cycles=cost,saved=cost[0]-cost[1],epoch_worker_hits=hits[0],endpoint=T.regs(pair[0]))
    for status in range(256):
        for tile in(0,0x24,0x25,0x6c,0x1f,0x23,0xc2,0xff):
            run(seeds[0],('allP_contact',status,tile),status=status,tile=tile)
    for y in range(256):
        for tile in(0,0x24,0x61,0xff):run(seeds[0],('allY_contact',y,tile),status=0x71,y=y,tile=tile)
    for i,seed in enumerate(seeds):
        for bank in(2,3):
            for byte in range(16):
                def change(m,bank=bank,byte=byte):m.ram[bank][0x1fe0+byte]^=1
                faults.append(run(seed,('header_fault',i,bank,byte),change=change))
        controls=[('busy_off',0x5fff,0),('marker_lo',0x1f9,0),('marker_hi',0x1fa,0),
            ('ready_off',0xc119,0),('epoch_off',0xc11a,0),('private_epoch_miss',0xc11b,(seed.memory[0xe]+1)&255),
            ('shared_epoch_zero',0xc3f0,0),('shared_epoch_miss',0xc3f0,(seed.memory[0xe]+1)&255),
            ('pause',0x777,1),('timer',0x74a,1)]
        for label,address,value in controls:
            def change(m,a=address,v=value):
                if 0xc000<=a<0xe000:m.ram[2][a-0xc000]=v
                else:m[a]=v
            faults.append(run(seed,('eligibility',i,label),change=change))
        for engine in(0,7,9,255):
            for tile in(0x24,0x61,0xff):
                faults.append(run(seed,('engine_unfiltered',i,engine,tile),tile=tile,change=lambda m,v=engine:m.__setitem__(0xf,v)))
    assert groups['allP_contact']==2048 and groups['allY_contact']==1024
    return dict(passed=True,cases=cases,groups=dict(groups),saving_histogram=dict(hist),fault_rows=faults,
        raw_native_tile_set=sorted(raw_tiles),all256P_all256Y=True,
        contact_tiles_are_typed_block_buffer_fixtures=True,
        all_native0100_017A_all33SMC_private_liveframe_and_literal_IO_exact=True,
        header_fault_masks_preserved_relative_to_each_compiled_cookie=True,
        no_genuine_world_claim_for_fault_or_allY_fixtures=True)


def future_stack(raw,cells=tuple(range(0x1a5,0x1ea))):
    """Fresh existing census plus exact new typed live-frame algebra."""
    import check_sonic_point_future_1204 as Earlier
    raw=bytes(raw);image=compose(raw);assert inverse(image)==raw
    cells=sorted(set(cells));assert cells and min(cells)>=0x17b and max(cells)<=0x1f7
    base=Current.inverse(raw)
    inherited=Earlier.qualify(base,raw,cells)
    assert inherited['passed']and inherited['covered_retired_cells']==cells
    p=program();lo=Old.Snapshot.CHR+334*1024+(ORIGIN-0xd800)
    allowed=set(range(lo,lo+p['used']))|set(range(Old.Snapshot.COOKIE_AT,Old.Snapshot.COOKIE_AT+16))
    assert all(a==b or i in allowed for i,(a,b)in enumerate(zip(raw,image)))
    bundle=T.W.Symbols.bundle();at=T.W.location(bundle,'FarCallCommon')
    template=bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    assert raw[at:at+33]==image[at:at+33]==template
    restore=bytes.fromhex('688d7901688d6d01688d6c01688d6a01688d6201688da17d8d165168a868aa682860')
    at=Old.off(0xc1,0xab4f)
    assert raw[at:at+len(restore)]==image[at:at+len(restore)]==restore
    meta=Old.Snapshot.page(raw,328);new_meta=Old.Snapshot.page(image,328)
    assert meta==new_meta and meta[0x2f5:0x301]==bytes.fromhex('a50fc908f0034c8b954cabd1')
    assert meta[0x12a:0x12d]==bytes.fromhex('4cf5d2')
    assert meta[0x1ab:0x1ae]==bytes.fromhex('208b95')and meta[0x1ca:0x1cf]==bytes.fromhex('a900090060')
    reads=[];writes=[]
    for r in p['instructions']:
        mode,value=r['mode'],r['operand']
        assert r['op']!='RTI'and mode not in('inx','iny','ind')
        if mode in('abs','abx','aby')and value<0x2000:
            if mode=='abs':
                assert value in(0x145,0x162,0x16a,0x16b,0x16c,0x16d,0x179),r
            else:
                assert mode=='abx'and 0x101<=value<=0x112,r
                (writes if r['op']=='STA'else reads).append((r['pc'],r['op'],value))
    assert sum(r['op']=='TSX'for r in p['instructions'])==2
    assert sum(r['op']=='TXS'for r in p['instructions'])==2
    # Pure symbolic-token stack construction, exhaustive for nonwrapping s.
    # No CPU fixtures are created. All original Co bytes are distinct tokens.
    cases=0
    for s in range(4,239):
        original={i:('old',i)for i in range(256)}
        original.update({s+1:'oldC',s+2:0x6d,s+3:1,s+4:0xc1,s+5:0x3c,s+6:0xa7,s+7:'row'})
        for k in range(8,18):original[s+k]=('Co',k)
        old=dict(original);old.update({s+3:0x6d,s+4:1,s+5:0xc1,s+6:0x3a,s+7:0xab})
        new=dict(original);sp=s+7
        for value in(0xab,0x3a,0xc1,original[s+17]):new[sp]=value;sp-=1
        sp+=1 # PLP consumes its own pushed originalP.
        for value in(1,0x6d):new[sp]=value;sp-=1 # JSR at016B pushes016D.
        assert sp==s+2 and all(old[i]==new[i]for i in range(sp+1,256))
        assert s+7+7==s+14 and s+7+10==s+17 and s+7+8==s+15
        contact=dict(original);sp=s;contact[sp]='resultP';sp-=1;x=sp
        contact[x+17]='resultA';assert contact[x+1]=='resultP'
        contact[x+18]=contact[x+1];contact[x+16]=0
        x+=8;sp=x
        assert sp==s+7
        assert [contact[sp+i]for i in range(1,11)]==[
            original[s+8],original[s+9],original[s+10],original[s+11],original[s+12],
            original[s+13],original[s+14],0,'resultA','resultP']
        assert all(contact[i]==original[i]for i in range(s+18,256))
        cases+=1
    paths=(__file__,Earlier.__file__,Old.__file__,Current.__file__,'src/mmc5.s')
    return dict(passed=True,covered_retired_cells=cells,
        fresh_current_native_private_frame_pointer_census=inherited,
        symbolic_nonwrapped_SP_cases=cases,new_indexed_reads=reads,new_indexed_writes=writes,
        generic_frame='At entrySP=s, the sevenINX/TXS select s+7. PushAB/3A/C1 makes the retained bank/AB3A frame; the temporary originalP is consumed byPLP. ActualJSR016B creates016D in s+3/4. LeafSP=s+2 and every byte aboveSP is exactly the old forged frame. Original CoY/X/P are read at s+14/15/17, all live.',
        contact_frame='At entrySP=s, original CoP/Y at s+17/14 are live. BalancedJSRD2F5 and its native958B child returnSP=s with X0 and unchangedY. PHP/TSX yields X=s-1:0111,X writes CoA(s+16),0101,X reads its own just-pushed resultP(s),0112,X writes CoP(s+17),0110,X writes CoX0(s+15). EightINX/TXS select s+7. AB4F reads Co fields s+8..17; all are still live. OuterSFC words s+18 onward remain untouched.',
        AB4F_pop_order=['oldReturnA0179','oldTargetHi016D','oldTargetLo016C','oldSafecallA016A','oldNextBank0162','oldC','originalY','resultX0','resultA','resultP'],
        outer_return='AB70 RTS consumes the existing live outer016D word;016E saves returnedA0179, restores saved outerA bank, then returns to the unchanged caller. No new persistent SMCor return address is required.',
        retired_history='General can change s+2 below leafSP. Typed direct return can leave s-4..s+7 different after completion; these are not application scratch or claimed equal. Future first-read closure is the freshly queried initialized-pointer/nonwrapped-frame census; real IRQ/NMI observations remain a separate gate.',
        scope='Canonical original epoch-success Co/SFC frame and registered initialized world/API ancestry, valid pointers, sufficient nonwrapping call/interrupt stack and nonnested NMI. No forged raw interior, corrupted pointer or arbitrary wrapped-SP theorem.',
        bindings={**inherited['bindings'],**{str(Path(x).resolve()):H(Path(x).read_bytes())for x in paths}})


def separate_cold(raw,name):
    """Actual separate images; exact declared buffered source-byte deltas."""
    import check_shared_wwf_scan_current_1203 as Origins
    from collections import Counter
    image=compose(raw);p=program();at=Old.Snapshot.CHR+334*1024+(ORIGIN-0xd800)
    targets=set(range(at,at+p['used']))
    original=T.B.main_step
    def startup(m,pad,trace=None):return original(m,pad,T.Trace())
    with patch.object(Origins,'TARGETS',targets),patch.object(T,'AuditBus',Origins.OriginBus),T.context():
        with patch.object(T.B,'main_step',startup):pair=[T.Q.P.start(code,name)for code in(raw,image)]
        a,b=pair;b.contact_parent=raw
        assert a.joint_last_Main==b.joint_last_Main
        assert normal_memory(a)==normal_memory(b,True),(name,'separate cold app/private/cookie state')
        sp=a.joint_last_Main[4]
        assert T.peek(a,0x101+sp,0x200)==T.peek(b,0x101+sp,0x200)
        for field in('joint_io_writes','joint_oam_dma','ppu_log'):
            assert getattr(a,field)==getattr(b,field),(name,'cold ordered hardware',field)
        ar={i:(origin,v)for i,origin,v in a.scan_source_reads}
        br={i:(origin,v)for i,origin,v in b.scan_source_reads}
        assert ar.keys()==br.keys()and len(a.joint_reads)==len(b.joint_reads)
        origins=Counter();changed_reads=0
        for i,(left,right)in enumerate(zip(a.joint_reads,b.joint_reads)):
            if i in ar:
                pos,value=ar[i];other,trial=br[i]
                assert pos==other and pos in targets
                assert left==(0x2007,raw[pos])==(0x2007,value)
                assert right==(0x2007,image[pos])==(0x2007,trial)
                origins[pos]+=1;changed_reads+=value!=trial
            else:assert left==right,(name,'cold read outside exact source bytes',i,left,right)
        assert set(origins)==targets and len(set(origins.values()))==1
        assert len(a.ram_writes)==len(b.ram_writes)
        changed_stores=0;old_worker=Old.program()['images']['EXIT']+b'\xff'*(p['used']-148)
        old_cookie=raw[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]
        new_cookie=image[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]
        for left,right in zip(a.ram_writes,b.ram_writes):
            assert left[:2]==right[:2],(name,'cold private-store address/order',left,right)
            bank,offset,value=left;trial=right[2]
            if value==trial:continue
            if bank==2 and ORIGIN-0xc000<=offset<p['end']-0xc000:
                j=offset-(ORIGIN-0xc000);assert value==old_worker[j]and trial==p['image'][j]
            elif bank in(2,3)and 0x1fe0<=offset<0x1ff0:
                j=offset-0x1fe0;assert value==old_cookie[j]and trial==new_cookie[j]
            else:raise AssertionError((name,'cold undeclared private-store delta',left,right))
            changed_stores+=1
        constructor=dict(passed=True,actual_separate_menu_Start_images=2,endpoint=a.joint_last_Main,
            buffered_physical_source_half_open=[at,at+p['used']],unique_source_bytes=len(origins),
            uniform_source_copies=next(iter(origins.values())),changed_source_reads=changed_reads,
            changed_code_cookie_store_events=changed_stores,
            all_other_read_and_write_events_literal=True,all_final_application_private_cookie_native0100_017A_live_frame_exact=True)
        rows=[]
        for i,pad in enumerate((0,0,1,129)):
            traces=[];cost=[]
            for m in pair:
                T.clear(m);tr=MainTrace();cost.append(T.B.main_step(m,pad,tr)[0]);traces.append(tr)
            pair_equal(pair,[tr.end for tr in traces],(name,'first candidate Main',i))
            assert traces[0].rows==traces[1].rows and traces[0].tiles==traces[1].tiles
            rows.append(dict(index=i,pad=pad,cycles=cost,saved=cost[0]-cost[1],
                endpoint=traces[0].end,epoch_offsets=traces[0].rows))
    return dict(passed=True,name=name,parent_SHA256=H(raw),candidate_SHA256=H(image),
        constructor=constructor,first_actual_candidate_Main_pairs=len(rows),rows=rows,
        candidate_cold_loader_executed=True,common_parent_premount_not_used=True,
        origin_observer_SHA256=H(Path(Origins.__file__).read_bytes()))


def timer_pause_misses(raw):
    image=compose(raw);bundle=T.W.Symbols.bundle()
    fields={name:T.W.address(bundle,name)for name in('GamePauseStatus','TimerControl')}
    assert fields=={'GamePauseStatus':0x777,'TimerControl':0x74a}
    rows=[]
    for index,seed in enumerate(capture_contacts(raw)):
        for name,address in fields.items():
            pair=[Clone.clone(seed),Clone.clone(seed,image)];mount(pair[1])
            pair[1].memory.contact_parent=raw
            for bank in(2,3):
                pair[1].memory.ram[bank][0x1fe0:0x1ff0]=image[Old.Snapshot.COOKIE_AT:Old.Snapshot.COOKIE_AT+16]
            s=seed.sp;stop=((seed.memory[0x104+s]|seed.memory[0x105+s]<<8)+1,s+5)
            costs=[];hits=[]
            for c in pair:
                c.memory[address]=1;T.clear(c.memory);begin=c.processorCycles;seen=[]
                def watch(q):
                    if T.point(q)==(2,ORIGIN):seen.append(q.pc)
                T.execute(c,stop,watch);costs.append(c.processorCycles-begin);hits.append(seen)
            pair_equal([c.memory for c in pair],list(map(T.regs,pair)),('corrected miss',index,name))
            assert not any(hits)and costs[0]==costs[1]
            rows.append(dict(caller=index,field=name,address=address,cycles=costs,epoch_worker_hits=0,endpoint=T.regs(pair[0])))
    return dict(passed=True,cases=len(rows),compiled_symbol_addresses=fields,rows=rows,
        old_eight_adjacent_field_tests_retained_but_not_counted_as_pause_timer_misses=True,
        full_endpoint_state_live_frame_and_literal_IO_exact=True)


def seal_owned(raw):
    """Receipt-only owned-gate seal. Actual vector/native gates stay pending."""
    import ast,json,sys
    from collections import Counter
    out=Path('build/shared-wwf-side-study-1203/receipt.json');q=json.loads(out.read_text());st=q['stages']
    assert st['lease']['passed']and st['callbacks']['passed']and st['callbacks']['cases']==3288
    assert st['corrected_timer_pause']['passed']and st['corrected_timer_pause']['cases']==8
    assert st['future_stack']['passed']and st['future_stack']['covered_retired_cells']==list(range(0x1a5,0x1ea))
    normal=[];occupied=[];foreign=[];cold=[]
    for name in('SONIC','SUPER SONIC'):
        a=st['Main_'+name];assert a['passed']and a['actual_complete_Main_pairs']==56
        normal+=a['rows']
        a=st['occupied_'+name];rows=a.get('retained_completed_rows',a.get('rows'))
        assert len(rows)==282
        if not a['passed']:
            expected=(name,'earned occupied/terrain coverage',sum(any(r['enemy_flags'])for r in rows),set(t for r in rows for t in r['native_query_tiles']))
            assert a['error']==repr(AssertionError(expected))
        assert sum(any(r['enemy_flags'])for r in rows)>0 and max(r['worldX']for r in rows)>=584
        occupied+=rows
        a=st['separate_cold_'+name];assert a['passed']and a['candidate_cold_loader_executed']
        assert a['first_actual_candidate_Main_pairs']==4 and a['constructor']['unique_source_bytes']==186
        cold+=a['rows']
    for name in('MARIO','SAMUS ARAN','MINI MARIO','HULK HOGAN','FF FIGHTER'):
        a=st['foreign_'+name];assert a['passed']and a['actual_complete_Main_pairs']==56
        assert all(r['saved']==0 and not r['epoch_offsets']for r in a['rows']);foreign+=a['rows']
    # Each historical executed source is retained and hashed, not relabelled.
    current=Path(__file__).read_text();tree=ast.parse(current)
    fns={n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
    versions=q['historical_executed_source_versions'];versions[q['source_SHA256'][str(Path(__file__).resolve())]]=q['historical_pilot_python_source']
    protocols={}
    for digest,text in versions.items():
        assert H(text.encode())==digest
        historical={n.name:n for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        executed=[key for key,value in q['stage_executed_source_SHA256'].items()if value==digest]
        used={'once','program'}
        for key in executed:
            if key=='pilot':used.update(('mount','state','pilot'))
            elif key=='lease':used.update(('lease','lease_inventory','compose','inverse','save_stage'))
            elif key=='callbacks':used.update(('callback_pairs','capture_contacts','compose','mount','normal_memory','pair_equal','save_stage'))
            elif key=='future_stack':used.update(('future_stack','compose','inverse','save_stage'))
            elif key=='corrected_timer_pause':used.update(('timer_pause_misses','capture_contacts','compose','mount','normal_memory','pair_equal','save_stage'))
            elif key.startswith('separate_cold_'):used.update(('separate_cold','compose','normal_memory','pair_equal','MainTrace','save_stage'))
            else:
                assert key.startswith(('Main_','occupied_','foreign_')),key
                used.update(('main_pairs','prepared_pair','compose','normal_memory','pair_equal','MainTrace','save_stage'))
        changed=[]
        for name in sorted(used):
            node=historical[name]
            if ast.dump(node,include_attributes=False)==ast.dump(fns[name],include_attributes=False):continue
            assert name=='callback_pairs',name
            class FixtureAddresses(ast.NodeTransformer):
                count=0
                def visit_Constant(self,n):
                    replacement={0x776:0x777,0x747:0x74a}.get(n.value)if isinstance(n.value,int)else None
                    if replacement is not None:self.count+=1;return ast.copy_location(ast.Constant(replacement),n)
                    return n
            edit=FixtureAddresses();fixed=edit.visit(node)
            assert edit.count==2 and ast.dump(fixed,include_attributes=False)==ast.dump(fns[name],include_attributes=False)
            changed.append(dict(function=name,only_changes='Two fixture addresses0776->0777 and0747->074A; old8 adjacent-field cases remain verbatim, corrected8 independently executed.'))
        protocols[digest]=dict(original_executed_stages=executed,actually_used_functions=sorted(used),all_used_function_ASTs_unchanged_except=changed)
    assert set(q['stage_executed_source_SHA256'])==set(st)
    paths={Path(m.__file__).resolve()for m in tuple(sys.modules.values())if getattr(m,'__file__',None)
        and Path(m.__file__).suffix=='.py'and(Path(m.__file__).resolve().is_relative_to(Current.ROOT)or'py65'in Path(m.__file__).parts)}
    bindings={str(p):H(p.read_bytes())for p in sorted(paths)}
    for mapping in(st['lease']['bindings'],st['lease']['point_provider_current_bridge']['source_SHA256'],st['future_stack']['bindings']):
        for name,digest in mapping.items():
            path=Path(name);path=(path if path.is_absolute()else Current.ROOT/path).resolve()
            if path==Path(__file__).resolve():
                assert digest in versions or digest==H(current.encode());continue
            assert H(path.read_bytes())==digest,(name,'changed dependency')
            bindings[str(path)]=digest
    q.update(passed=False,source_qualified=False,qualification_complete=False,
        owned_source_gates_passed=True,parent_SHA256=H(raw),candidate_SHA256=H(compose(raw)),
        actual_complete_Main_pairs=len(normal)+len(occupied)+len(foreign)+len(cold),
        actual_separate_cold_worlds=4,paired_outer_callbacks=3296,
        actual_Main_saving_histogram=dict(Counter(r['saved']for r in normal+occupied+cold)),
        foreign_Main_pairs=len(foreign),runtime_SHA256=H(program()['image']),
        historical_source_protocols=protocols,bindings=bindings,
        coverage_negative_preserved={'occupied_SONIC':'All282 strict equality pairs passed before the extra nonzero legacy-native-tile postcondition failed.','occupied_SUPER SONIC':'Same282 strict equality pairs; all legacy-native query tiles were0. No earned positive-native-tile coverage is claimed.'},
        typed_positive_tile_coverage='Separate allP/allY callback block-buffer fixtures, not earned natural world content.',
        scope='Strict6fd1 initialized Sonic/Super genuine Main/registered Co/SFC and prepared typed callback inputs. Full original header/epoch predicates, engine query/filter and native R2..R7 behavior retained. Candidate cold/menu/Start is separately executed; previous premounted stages remain correctly labelled.',
        pending=['Root actual changed-head IRQ/busyNMI and full continuation gates','Root native timing/cadence and Downloads qualification'],
        Mesen=False,ROM_files=0,new_RAM=0,writer_stopped=True)
    out.write_text(json.dumps(q,sort_keys=True,separators=(',',':'))+'\n')
    return dict(path=out.as_posix(),SHA256=H(out.read_bytes()),bytes=out.stat().st_size,
        source_SHA256=H(Path(__file__).read_bytes()),candidate_SHA256=q['candidate_SHA256'],
        runtime_SHA256=q['runtime_SHA256'],bindings=len(bindings),owned_source_gates_passed=True,
        actual_complete_Main_pairs=q['actual_complete_Main_pairs'],paired_outer_callbacks=3296)
