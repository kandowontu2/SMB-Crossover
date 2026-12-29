"""Isolate Quick Man's three actor segments from the co-op partner record."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import re
import subprocess
import tempfile

from compose_quick_empty_work_1214 import STREAM,COPY_CODE,DATA_USED,COOKIE_SITES,program
from coop_fleet_gate import CHILD as SHIP,H

ROOT=Path(__file__).resolve().parents[2]
PACKET=ROOT/'docs/qa/checkpoints/2026-10-30/quickman-wram-whole-cpu/frozen-source-and-evidence.zip'
BASE='build/quickman-wram-whole-cpu-v3/'
OUT=ROOT/'build/coop-quick-link'


def source_sites():
    """Let the historical linker identify high bytes. Never scan the controller lookup data."""
    with ZipFile(PACKET) as z:
        def part(name):return z.read(BASE+'reproduction/'+name)
        text=part('whole.s').decode()
        text=text.replace('.include "inc/charmap.inc"',part('inc/charmap.inc').decode())
        for name in ('metasprites3.bin','source-art.chr'):
            text,n=re.subn(r'\.incbin "[^"]*/'+re.escape(name)+'"', '.res '+str(len(part(name))),text)
            assert n==1
        assert '.incbin' not in text and '.include' not in text
        host=part('host-definitions.s')
        cfg=part('whole.cfg').decode()
        cfg=re.sub(r'file="[^"]*/code.bin"','file="body.bin"',cfg)
        cfg=re.sub(r'file="[^"]*/(data.bin|art.chr)"','file=""',cfg)
        assert ':/' not in cfg
        ref=z.read(BASE+'code.bin')
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as d:
        work=Path(d)
        def tool(name,*args):
            result=subprocess.run([ROOT/'tools/Windows/cc65/bin'/(name+'.exe'),*args],
                             cwd=work,capture_output=True,text=True,timeout=20)
            assert result.returncode==0,result.stderr[-600:]
        (work/'actor.s').write_text(text,encoding='utf-8')
        (work/'host.s').write_bytes(host)
        for name in ('actor','host'):
            tool('ca65',name+'.s','-o',name+'.o')
        def link(layout):
            (work/'actor.cfg').write_text(layout)
            tool('ld65','-C','actor.cfg','actor.o','host.o','-o','unused.bin')
            return (work/'body.bin').read_bytes()
        original=link(cfg)
        assert original==ref
        for region in (5,6,7):
            key=f'N{region}:start=$5D'
            assert cfg.count(key)==1
            cfg=cfg.replace(key,key[:-2]+'BB')
        moved=link(cfg)
    sites=[i for i,(before,after) in enumerate(zip(original,moved)) if before!=after]
    assert len(original)==len(moved) and all((original[i],moved[i])==(93,187) for i in sites)
    return sites,original


def addresses():
    sites,ref=source_sites()
    assert len(sites)==140
    retired={0x136b:0x1ad5,0x179c:0x17ce,0x184e:0x1880}
    return {retired.get(i,i):ref[i-2:i+1] for i in sites}


def apply(image,meta):
    assert H(image)==meta['candidate_SHA256']==SHIP
    body=bytearray(image[STREAM:STREAM+COPY_CODE])
    data=image[STREAM+COPY_CODE:STREAM+COPY_CODE+DATA_USED]
    used=program()[2]['used']
    assert used==0x1b2d and body[used:]==bytes([255])*(COPY_CODE-used)
    assert image.count(bytes(body))==1
    cookie=bytes.fromhex('a7092007')+sha256(body[:used]+data).digest()[:12]
    assert image.count(cookie)==2
    # Resolve high bytes by their original link symbols. Two projectile
    # reads moved in November. The old cache writer now lives at BAD3.
    actual={i for i in range(2,6552) if body[i]==93 and 0x89<=body[i-1]<=0xc5}
    # Exclude the 256-byte lookup table at B998. It contains byte patterns
    # which are indistinguishable from operands without a section map.
    # The cache's LDA zp,X reads $5D (page number). Its operand, the
    # previous instruction's high byte and the opcode are not an EOR.
    assert body[6552:used]==program()[1] and body[0x1ac6:0x1ac9].hex()=='5db55d'
    actual.add(0x1ad5)
    # The init loop uses literal addresses rather than a linker symbol.
    actual.remove(0x1113)
    assert len(actual)==140
    for i in actual:body[i]=0xbb
    assert body[0x1107:0x1119].hex()=='99c45cc8c0ffd0f8a00099c35dc8c003d0f8'
    body[0x110c]=0xc5   # End the first clear exactly at 5D89.
    body[0x1112:0x1114]=bytes.fromhex('89bb')
    body[0x1116]=0x3d   # Clear BB89..BBC5 during every native init.
    out=bytearray(image)
    out[STREAM:STREAM+COPY_CODE]=body
    new=bytes.fromhex('a7092008')+sha256(body[:used]+data).digest()[:12]
    for off in COOKIE_SITES:
        assert image[off:off+16]==cookie
        out[off:off+16]=new
    return bytes(out),dict(meta,candidate_SHA256=H(out),parent=SHIP,quick=True,
                            cookie=new.hex(),sites=sorted(actual))


def qualify():
    from coop_expanded_checks import assemble
    import coop_fleet
    *_,parent,meta=assemble()
    base,meta=coop_fleet.apply(parent,meta)
    image,info=apply(base,meta)
    expected=addresses()
    assert set(info['sites'])==set(expected)
    for i,op in expected.items():
        assert base[STREAM+i-2:STREAM+i+1]==op,(hex(i),op.hex())
    assert H(image)==CHILD
    info['tests']=compare_cpu(base,image,info['sites'])
    print(H(image),info['cookie'],info['tests'])
    return image,info


def observe(text,same):
    if not same:
        text=text.replace('a=n==55 or','b=n>=39 and n%23<6,a=n==55 or')
        text=text.replace('right=n>=70 and n<84','b=n%19<6,right=n>=70 and n<84')
    return text+"""
local function watching()
 return qm.stage_Main_costs and r(0x145)==1
end
local function clash(a)
 if watching() then
  local pc=emu.getState()['cpu.pc']
  assert(pc<0xa000 or pc>=0xc000,'P1 touched partner record '..string.format('%04x/%04x',pc,a))
 end
end
emu.addMemoryCallback(guarded(clash),emu.callbackType.read,0x5d9c,0x5dbc)
emu.addMemoryCallback(guarded(clash),emu.callbackType.write,0x5d9c,0x5dbc)
emu.addMemoryCallback(guarded(function()
 if not watching() then return end
 qm.actionReads=(qm.actionReads or 0)+1
 assert(r(0xbbaf)<13,'Invalid P1 state '..r(0xbbaf))
 assert(r(0x5fe5)&32~=0,'Lost P1 variant')
 if r(0x5dac)~=0 or r(0x5dad)~=0 then qm.activeShots=(qm.activeShots or 0)+1 end
 if r(0x5daf)>=13 then qm.conflicts=(qm.conflicts or 0)+1 end
end),emu.callbackType.exec,0xa0dc)
"""


CHILD='d63fc7766a033b1d657df5f8d45776e1fd7f74944fb0d3d67ed44ab94e0b3cb3'


def compare_cpu(original,image,sites):
    """Run the actual 6502 init, actor cache, action jump and changed operands."""
    from py65.devices.mpu6502 import MPU
    from random import Random
    rng=Random(0x5daf)
    machines=[MPU(memory=bytearray(65536)) for _ in range(2)]
    for cpu,rom in zip(machines,(original,image)):
        cpu.memory[0xa000:0xbc00]=rom[STREAM:STREAM+COPY_CODE]
        cpu.memory[0xc000:0xc800]=rom[STREAM+COPY_CODE:STREAM+COPY_CODE+2048]
    left,right=machines
    low,high,new=0x5d89,0x5dc6,0xbb89
    def setup(x=0,y=0):
        left.memory[:0x8000]=rng.randbytes(0x8000)
        right.memory[:0x8000]=left.memory[:0x8000]
        right.memory[new:new+61]=left.memory[low:high]
        partner=rng.randbytes(61)
        right.memory[low:high]=partner
        a,flags=rng.randrange(256),rng.randrange(256)
        for cpu in machines:
            cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p,cpu.processorCycles=0xe4,a,x,y,flags,0
        return partner
    def compare(partner,allow_cycles=False):
        assert right.memory[low:high]==partner
        assert left.memory[low:high]==right.memory[new:new+61]
        assert left.memory[:low]==right.memory[:low]
        assert left.memory[high:0x8000]==right.memory[high:0x8000]
        def regs(c):return c.pc,c.sp,c.a,c.x,c.y,c.p
        assert regs(left)==regs(right),(regs(left),regs(right))
        if not allow_cycles:assert left.processorCycles==right.processorCycles
    def call(pc):
        for cpu in machines:
            cpu.pc=pc
            cpu.stPushWord(0x7fff)
            for _ in range(3200):
                if cpu.pc==0x8000:break
                cpu.step()
            assert cpu.pc==0x8000 and cpu.sp==0xe4
    for _ in range(16):
        state=setup()
        call(0xb0f9)
        compare(state,True)
        assert right.memory[0xbbaf]==6
    for mask in range(64):
        state=setup()
        for cpu in machines:
            for slot in range(6):
                cpu.memory[0x10+slot]=(mask>>slot)&1
                cpu.memory[0xa5+slot]=1
                cpu.memory[0x1f+slot]=0
        call(0xb33c)
        compare(state)
    for val in range(256):
        state=bytearray(setup())
        state[0x5daf-low]=val
        right.memory[0x5daf]=val
        for action in range(13):
            for cpu,base in zip(machines,(low,new)):
                cpu.memory[base+0x26]=action
                cpu.memory[0x5e1f]=0
                cpu.pc=0xa0cf
                for _ in range(14):
                    if cpu.pc==0xa0e9:break
                    cpu.step()
                assert cpu.pc==0xa0e9
                cpu.step()
                assert 0xa000<=cpu.pc<0xbb2d,hex(cpu.pc)
            compare(state)
    # Exercise every direct access and all in-range indexed offsets.
    count=0
    for i in sites:
        addr=0xa000+i-2
        op=left.memory[addr]
        indexed=op in (0xb9,0xbd,0xbe,0xbc,0x99,0x9d,0xfd)
        limit=high-0x5d00-left.memory[addr+1] if indexed else 1
        for index in range(limit):
            state=setup(index,index)
            for cpu in machines:
                cpu.pc=addr
                cpu.step()
            compare(state)
            count+=1
    return dict(init=16,actor_masks=64,action_dispatch=13*256,operands=len(sites),accesses=count)


def pairs():
    """Run through the sole native queue, keeping just one compact receipt."""
    import json
    from coop_private_probe import run
    report=dict(rows={},passed=False)
    for name in ('QUICK MAN','DONKEY KONG','VIC VIPER','MARIO'):
        mirror=name=='QUICK MAN'
        lead='MARIO' if name=='MARIO' else 'QUICK MAN'
        other='QUICK MAN' if name=='MARIO' else name
        m=run(expansion=other,fleet='quick',mirror=mirror,
              expanded_lead=lead if name in ('DONKEY KONG','VIC VIPER') else None)
        report['rows'][lead+' + '+other]={k:m[k] for k in (
            'script','emulator','readback','cookie','pages','origin','jump','landing','bodyChecks',
            'turns','camera','actionReads','activeShots','conflicts','autofire','hover','candidate') if k in m}
    report['passed']=len(report['rows'])==4
    (ROOT/'docs/qa/coop-quick-pairs.json').write_text(json.dumps(report,indent=1)+'\n')


def verify_pairs(info):
    from coop_expanded_gate import read
    from coop_expansion_native import moved_right
    cases=read('quick-pairs')
    assert cases['passed'] and set(cases['rows'])=={
        'QUICK MAN + QUICK MAN','QUICK MAN + DONKEY KONG',
        'QUICK MAN + VIC VIPER','MARIO + QUICK MAN'}
    reads=conflicts=0
    for name,v in cases['rows'].items():
        lead,partner=name.split(' + ')
        assert v['candidate']==CHILD
        assert v['cookie']==165 and v['readback']==6144 and v['bodyChecks']>=16
        assert v['pages'] and set(map(int,v['pages']))<=set(info['pages'][partner])
        assert moved_right(v) and v['origin'][1]==v['landing'][1]>v['jump'][1]
        assert len(v['turns'])==2
        for i,n in enumerate((lead,partner),1):
            line=v['turns'][i-1]
            assert line[4:6]=='P'+str(i) and line[6:25].strip()==n and line[25:29]=='OK  ',(name,line)
        if lead=='QUICK MAN':
            assert v['actionReads']>=170
            reads+=v['actionReads']
            if partner!=lead:
                assert v['activeShots']>100 and v['conflicts']>100
                conflicts+=v['conflicts']
    return dict(pairs=list(cases['rows']),action_reads=reads,avoided_invalid_action_reads=conflicts)


def proof():
    from coop_expanded_gate import read
    from coop_expanded_checks import menu,check_menu,check_mount,assemble
    from coop_fleet_gate import motion_cases
    from coop_fleet import apply as ships
    image,info=qualify()
    solo,source,_,rows,previous,meta=assemble()
    parent,_=ships(previous,meta)
    valid=read('fleet-gate')
    assert H(parent)==valid['candidate_SHA256']==SHIP and valid['installed_solo_SHA256']==H(solo)
    assert len(image)==len(parent)
    allowed=set(STREAM+i for i in (*info['sites'],0x110c,0x1112,0x1113,0x1116))
    for off in COOKIE_SITES:allowed.update(range(off,off+16))
    changed={i for i,(a,b) in enumerate(zip(parent,image)) if a!=b}
    assert changed<=allowed and image.count(bytes.fromhex(info['cookie']))==2
    profiles=menu.snapshots(source,rows)
    matrix=menu.matrix(rows,profiles,info['names'],info['menu'])
    assert matrix==valid['menu'] and matrix['pairs']==10404 and matrix['blocked']==0
    assert check_menu(image,rows,profiles,info['names'])==valid['menu_gateway']
    assert check_mount(image)==valid['bootstrap']
    assert motion_cases(image,info,previous)==valid['motion']
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=SHIP,
        installed_solo_SHA256=H(solo),header_WRAM_KiB=128,menu=matrix,mapper_SHA256=valid['mapper_SHA256'],
        bootstrap=valid['bootstrap'],motion=valid['motion'],quick_tests=info['tests'],
        changed_bytes=len(changed),cookie=info['cookie'],native=verify_pairs(info),
        source_packet_SHA256=H(PACKET.read_bytes()),private_RAM1='BB89..BBC5 inclusive',
        replaced='Quick N5, N6 and N7 in 5D89..5DC5 inclusive. Rest of Quick state unchanged.',
        original_failure=dict(update=71,action=7,overwritten_with=74,
            action_address='5DAF',indirect_jump='A0E9',invalid_destination='FFFF'),
        scope='Private MMC5. Matching partner openings, not full clears. See coop-fleet-gate.json '
              'for pre-fix ship and stage checks. Shared palettes, provisional attacks and other '
              'limitations remain. No physical cartridge verification.')
    return image,info,report


def prepare():
    import json
    from coop_expanded_gate import read
    from coop_expansion_native import check_doubles
    image,info,report=proof()
    report['native']['doubles']=check_doubles(read('quick-doubles'),info)
    single=read('quick-solo')
    assert single['passed'] and single['candidate_SHA256']==CHILD
    one=single['rows']['QUICK MAN']['receipt']
    assert one['ROM_SHA256']==CHILD and one['controller_only'] and one['passed']
    assert one['qm']['actionReads']>=170 and one['qm']['route'][-1][1]>one['qm']['route'][0][1]
    report['native']['solo_action_reads']=one['qm']['actionReads']
    report['native']['inputs']=['coop-quick-doubles.json','coop-quick-pairs.json','coop-quick-solo.json']
    bus=read('edn8-bus')
    assert bus['passed'] and bus['mapper_SHA256']==report['mapper_SHA256']
    assert 'PASS Quick RAM1 61 addresses, 33 P2 ExRAM bytes through RAM1/12/1' in bus['observations']
    report['mapper_bench_SHA256']=bus['bench_SHA256']
    for n,v in read('quick-pairs')['rows'].items():
        assert v['emulator']==report['native']['doubles']['emulator']
    assert report['native']['doubles']['verified']==55
    path=ROOT/'docs/qa/coop-quick-gate.json'
    path.write_text(json.dumps(report,indent=2)+'\n')
    print(report['native'])
    return report


def install():
    """Recompose with no relinking in the playtest directory."""
    import json
    from coop_expanded_gate import read,TARGET
    from coop_expansion_native import check_doubles
    from coop_expanded_checks import assemble
    from coop_fleet import apply as ships
    from coop_edn8_pair import PIN
    *_,parent,meta=assemble()
    image,info=apply(*ships(parent,meta))
    report=read('quick-gate')
    assert report['candidate_SHA256']==H(image)==CHILD and report['parent_SHA256']==SHIP
    assert report['source_packet_SHA256']==H(PACKET.read_bytes())
    assert report['native']['doubles']==check_doubles(read('quick-doubles'),info)
    for key,value in verify_pairs(info).items():
        assert report['native'][key]==value
    assert report['mapper_bench_SHA256']==read('edn8-bus')['bench_SHA256']
    assert report['mapper_SHA256']==PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert H(TARGET.with_name('LICENSE.txt').read_bytes())==read('edn8-bus')['license_SHA256']
    assert not TARGET.is_symlink() and TARGET.resolve().parent==ROOT/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (SHIP,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    report['verified_local_path']=TARGET.as_posix()
    (ROOT/'docs/qa/coop-quick-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(TARGET,H(image))


def solo():
    """Exercise the exact same private bytes with title Start from pad 1."""
    import json
    from unittest.mock import patch
    from coop_alias_checks import N,C
    from coop_fleet_gate import compact
    from coop_expanded_checks import assemble
    from coop_fleet import apply as ships
    solo,source,_,rows,parent,meta=assemble()
    image,_=apply(*ships(parent,meta))
    assert H(image)==CHILD and source==C.source_parent(solo)
    original=N.Lives.controller
    def controller(*a,**kw):
        text=original(*a,**kw)
        assert '#qm.stage_Main_costs>=4' in text
        text=text.replace('#qm.stage_Main_costs>=4','#qm.stage_Main_costs>=186')
        text=text.replace('frame<=2000','frame<=4000').replace('#audio.frames<=192','#audio.frames<=700')
        for ticks in (32,64,96):
            text=text.replace(f'if ticks>={ticks} then',f'if ticks>={ticks} and not qm.lives_captured then')
        return observe(text,True)+"""
emu.addEventCallback(guarded(function()
 if not qm.stage_Main_costs then return end
 local n=#qm.stage_Main_costs
 emu.setInput({right=n>=36 and n<100,a=n>=46 and n<65,b=n%20<5},0,0)
 if n>=30 then
  assert(r(0x767)~=194 and r(0x6002)==9,'P1 or co-op mode changed')
  qm.route=qm.route or {}
  if n==30 or n==100 or n==180 then
   table.insert(qm.route,{n,r(0x75)+256*r(0x5c),r(0xbd),r(0x72da)})
  end
 end
end),emu.eventType.inputPolled)
"""
    path=ROOT/'docs/qa/coop-quick-solo.json'
    with patch.object(N.Lives,'controller',controller):
        data=N.verify_game(image,names=('QUICK MAN',),roster_source=source,receipt_name=path.name)
    q=data['rows']['QUICK MAN']['receipt']['qm']
    reads=q.get('actionReads',0)
    print(reads,q.get('route'))
    assert reads>=170 and q['route'][-1][1]>q['route'][0][1]
    data['scope']='Controller 1 solo launch, walk, jump and B inputs through update 186.'
    compact(data)
    data['rows']['QUICK MAN']['receipt']['qm']['actionReads']=reads
    path.write_text(json.dumps(data,separators=(',',':'))+'\n')
