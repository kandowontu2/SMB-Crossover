"""Private expanded co-op checks, including the split bootstrap and far calls."""
from hashlib import sha256
from pathlib import Path
from py65.devices.mpu6502 import MPU

import coop_expansion as E
import coop_alias_checks as audit
import coop_kirby_flight as flight
import coop_full_selector as menu
from coop_pose_checks import SMC
from coop_ram_mount_checks import Bus
from roster_madeline_1226 import roster

H=lambda s:sha256(s).hexdigest()


def assemble(alias=False):
    import coop_cold_capacity as cold
    solo=audit.N.Lives.T.B.ROM.read_bytes()
    assert H(solo)==cold.PIN
    source=audit.C.source_parent(solo)
    parent=bytearray(audit.M.compose(audit.K.probe(solo)))
    flight.install(parent)
    parent=bytes(parent)
    rows=roster(source)
    image,meta=E.compose(parent,rows,full=True,alias=alias)
    return solo,source,parent,rows,image,meta


def mounted_bus(image,banks,seed,wide,fault=None):
    m=Bus(image,dict(origin=0xa880,bootstrap=b'',staged=False),
          banks=banks,seed=seed,wide=wide,fault=fault)
    m[0x15a:0x17b]=SMC
    m[0x145]=m[0x5115]=237
    m.ram[4][0x1ff3]=128
    if banks==16:m.ram[12][0x1ff3]=165
    return m


def mount_case(image,banks,seed,wide,fault=None,*,extra_page=None):
    # After the original Init returns, reset is inside the A109 FarCall.
    m=mounted_bus(image,banks,seed,wide,fault)
    if extra_page is not None:
        offset=E.CHR+extra_page*1024
        m.pages[extra_page]=image[offset:offset+1024]
        m.payload+=m.pages[extra_page]
        if banks==16:
            m.ram[12][6144:7168]=bytes(b ^ 0x5a for b in m.pages[extra_page])
    size=len(m.payload)
    before=[bytes(b) for b in m.ram]
    state=m[3:10]
    pos=E.at(109,0xa880)
    assert image[pos:pos+15].endswith(bytes.fromhex('a9bf205a01'))
    cpu=m.cpu=MPU(memory=m,pc=0xa88f)
    cpu.sp=0xea
    cpu.stPushWord(0x5aff)
    low=cpu.sp
    for _ in range(160000+20*(size-6144)):
        if cpu.pc==0x5b00:break
        cpu.step()
        low=min(low,cpu.sp)
    assert cpu.pc==0x5b00 and cpu.sp==0xea,(hex(cpu.pc),cpu.sp)
    assert m.tags==[254,237,206,255] and (m[0x145],m[0x7da1])==(237,206)
    assert m[3:10]==state and m[0x146]==m.before_low[0x146]
    assert tuple(m.chr_banks)==m.initial_chr and m.upper==m.w==0 and m.last_chr==11
    assert m.ctrl==m[0x779] and m.mask==0
    for i,b in enumerate(m.ram):
        if i!=12:assert bytes(b)==before[i],i
    if banks==8:
        assert not m.ppu_reads and all(k==(4,0x1ff0) for k in m.ram_writes)
    else:
        ram=m.ram[12]
        assert ram[size:0x1ff3]==before[12][size:0x1ff3]
        assert ram[0x1ff4:]==before[12][0x1ff4:]
        if fault:
            assert m.fault_hits and not ram[0x1ff3],fault
        else:
            assert ram[0x1ff3]==165 and ram[:size]==m.payload
            assert all(m.ram_reads[(12,i)] for i in range(size))
    return cpu.processorCycles,0xea-low


def check_mount(image,*,extra_page=None):
    cases=[]
    for banks in (8,16):
        for wide in (False,True):
            for seed in (0,1,2,3):
                cases.append(mount_case(image,banks,seed,wide,extra_page=extra_page))
    faults=([dict(ignore_write=(12,k)) for k in (0,1023,1024,4096,6143)]
            +[dict(ppu_read=k) for k in (2,444,8193,12300)])
    if extra_page is not None:
        faults.extend(dict(ignore_write=(12,k)) for k in (6144,6304,7167))
        faults.extend(dict(ppu_read=k) for k in (6152,7175,13327,14350))
    for f in faults:cases.append(mount_case(image,16,0,True,f,extra_page=extra_page))
    return dict(verified=8,alias_refusals=8,fault_refusals=len(faults),
        cycles_max=max(c for c,s in cases),stack_bytes_max=max(s for c,s in cases),
        scope='Split reset hook after the original initialization call. Genuine PRG and WRAM windows, CHR restore, zero page and stack. Reset rewrites the PPU address afterward.')


def check_menu(image,rows,snapshots,catalog):
    """Use the real PRG66 call instruction, PRG125 cookie test and bank12 code."""
    ticks=0
    for banks in (8,16):
        m=mounted_bus(image,banks,0,False)
        m[0x145]=m[0x5115]=194
        if banks==16:m.ram[12][:6144]=m.payload
        cpu=m.cpu=MPU(memory=m)
        def tick(p1,p2):
            nonlocal ticks
            m[0xdc],m[0xdd]=p1,p2
            cpu.pc,cpu.sp=0xb0c3,239
            for _ in range(750):
                if cpu.pc==0xb0d2 and m.tags[1]==194:break
                cpu.step()
            assert cpu.pc==0xb0d2 and cpu.sp==239,(hex(cpu.pc),cpu.sp)
            assert m.tags==[254,194,206,255]
            assert (m[0x145],m[0x7da1])==(194,206)
            ticks+=1
        for n,original in snapshots.items():
            m[0x7307]=m[0x76a]=m[0x4ae]=m[0x773]=m[0x6003]=m[0x767]=0
            tick(0,16)
            if banks==8:
                assert not m[0x76a] and not m[0x767] and m[0x7308]==16
                assert not m.ram_writes
                break
            assert m[0x76a]==1
            m[0x7307]=2
            for addr,value in zip(menu.SAVED,original):m[addr]=value
            tick(0,0)
            tick(128,0)
            assert m[0x76a]==2 and not m[0x7308]
            assert m.ram[12][0x1800:0x1800+len(menu.SAVED)]==original
            tick(0,0)
            tick(0,16)
            assert m[0x76a]==3 and m[0x7308]==16 and m[0x767]==194
            assert bytes(m[a] for a in menu.SAVED)==original
            assert m[0x768]==menu.PARTNERS.get(n,menu.EXTENDED)
            assert m[0x76b]==(catalog.index(n) if n in catalog else int(n=='GB PIT'))
            assert m.ram[12][:6144]==m.payload
        assert all(b==12 and 0x1800<=i<=0x181f for b,i in m.ram_writes)
    return dict(matches=len(rows),alias_solo=1,genuine_calls=ticks)


def check_all():
    import json
    import coop_cold_capacity as cold
    import coop_multibody as bodies
    import coop_lead_checks as lead
    import coop_contact_checks as contact
    import coop_private_probe as q
    import coop_rejoin as lives
    from coop_motion_checks import check_bump
    solo,source,parent,rows,image,meta=assemble()
    assert set(E.PAGES)==cold.TARGET
    assert set(rows)==set(meta['names'])|set(menu.PARTNERS)
    profiles=menu.snapshots(source,rows)
    matrix=menu.matrix(rows,profiles,meta['names'],meta['menu'])
    assert matrix['pairs']==10404 and matrix['blocked']==0 and matrix['duplicates']==102
    actual=check_menu(image,rows,profiles,meta['names'])
    packet=b''.join(image[E.CHR+p*1024:E.CHR+(p+1)*1024] for p in E.PAGES)
    module,data,entry,draw=E.payload(parent,rows,full=True)
    assert packet.startswith(data) and meta['menu']==entry and meta['draw']==draw
    assert H(packet[entry-0xa000:draw-0xa000])==matrix['code_SHA256']
    preimages={}
    for page in E.PAGES:
        offset=E.CHR+page*1024
        content=parent[offset:offset+1024]
        assert content==solo[offset:offset+1024]
        preimages[page]=dict(before=H(content),after=H(image[offset:offset+1024]))
    for chunk in module['repack']['chunks']:
        start=E.CHR+chunk['page']*1024+chunk['offset']
        assert image[start:start+chunk['bytes']]==chunk['data']
    print('Expanded controller calls',actual,flush=True)
    motion=check_mount(image)
    spectator=lead.check(parent)
    before=bytearray(parent)
    changes=lead.S.install(before)
    for r in changes['journal']:
        pos=r['offset']
        assert image[pos:pos+len(r['after'])//2]==bytes.fromhex(r['after'])
    assert lead.debit_matrix(image)==spectator['debit_cases']
    assert lead.gates(image)==spectator['GameRoutines_table6_cases']
    assert lead.native_loss_debit(image)==spectator['native_loss_debit_cases']
    from unittest.mock import patch
    class PlayBus(lead.Bus):
        def map(self,index,tag):
            if tag!=12:return super().map(index,tag)
            assert index==1
            list.__setitem__(self,slice(0xa000,0xc000),packet+bytes(2048))
            self.maps[index]=tag
            list.__setitem__(self,0x5114+index,tag)
    with patch.object(lead,'Bus',PlayBus):
        rescue=lead.spectator_and_rejoin(image)
        assert rescue['rows']==spectator['spectator_Start_routes']['rows']
        assert rescue['minimum_SP']>=0xc0
        spectator['expanded_minimum_SP']=rescue['minimum_SP']
    print('Expanded reserve cases',spectator['debit_cases'],flush=True)
    physical=dict(forms=q.check_forms(image,True,meta['names']),hazards=contact.check(image),
                  swimming=q.check_swimming(image),bump_arguments=check_bump(image),
                  transition=q.check_transitions(image),rejoin=lives.check_worker(image))
    assert physical['forms']==11016 and physical['swimming']==552
    sprite=bodies.check(parent,all_partners=True)
    assert sprite['cases']==23760 and sprite['bytes']==meta['worker']
    report=bodies.report(module)
    print('Physical',physical,flush=True)
    readers=[cold.image_review(data,label,solo) for data,label in ((parent,'flight'),(image,'all partners'))]
    result=dict(candidate_SHA256=H(image),parent_SHA256=H(parent),installed_solo_SHA256=H(solo),
        private_only=True,header_WRAM_KiB=128,menu=matrix,menu_gateway=actual,
        bootstrap=motion,packet_SHA256=H(packet),pages=preimages,bindings=meta,partners=report,
        render_checks=sprite,contact_checks=physical,lead=spectator,reader_checks=readers,
        scope='CPU and exact composition tests. Includes inherited actor, cold loader and music reader checks. No claim of full hardware, IRQ or all-pair gameplay coverage.')
    receipt=Path('docs/qa/coop-expanded-source.json')
    receipt.write_text(json.dumps(result,indent=1)+'\n')
    print(receipt,H(image))
    return result


if __name__=='__main__':
    check_all()
