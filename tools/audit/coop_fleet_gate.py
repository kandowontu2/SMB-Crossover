"""In-memory movement checks and the private directional flight build."""
from itertools import product
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU

from coop_expanded_checks import assemble,check_mount,check_menu,menu,E,H
from coop_expanded_gate import PIN,TARGET,read
from coop_fleet import apply,entry,SHIPS,LAND,OFFSET
import coop_pose_checks
import coop_expansion_native as opening

CHILD='f97c19e74e3fbf3655f59a39fa81de29694be28ce189c4285e91e9da6f051c43'


class FlightBus(coop_pose_checks.Bus):
    def __init__(self,image):
        self.packet=b''.join(image[E.CHR+p*1024:E.CHR+(p+1)*1024] for p in E.PAGES)
        super().__init__(image,43,206)

    def map(self,index,tag):
        if tag!=12:return super().map(index,tag)
        assert index==1
        list.__setitem__(self,slice(0xa000,0xc000),self.packet+bytes(2048))
        self.maps[index]=tag
        list.__setitem__(self,0x5114+index,tag)


def motion_cases(image,meta,parent):
    m=FlightBus(image)
    cpu=m.cpu=MPU(memory=m)
    old=FlightBus(parent)
    low=255
    def tick(name,x,y,pad,form):
        nonlocal low
        m[0x768]=menu.PARTNERS.get(name,35)
        m[0x76b]=meta['names'].index(name) if name in meta['names'] else int(name=='GB PIT')
        m[0xdd],m[0xdc]=pad,pad^255
        m[0x5d9c:0x5dbd]=bytes(33)
        m[0x5d9d],m[0x5d9e],m[0x5daa]=x,y,form
        m[0x5d9f]=3
        cpu.pc,cpu.sp,cpu.p=0xca05,244,0x24
        cpu.stPushWord(0x7fff)
        if name not in SHIPS:
            old[:0x800]=m[:0x800]
            old[0x5d9c:0x5dbd]=m[0x5d9c:0x5dbd]
            ref=old.cpu=MPU(memory=old,pc=0xca05)
            ref.sp,ref.p=cpu.sp,cpu.p
            for _ in range(1200):
                if ref.pc==0x8000:break
                ref.step()
            assert (ref.pc,ref.sp)==(0x8000,244)
        for _ in range(1200):
            if cpu.pc==0x8000:break
            cpu.step()
            low=min(low,cpu.sp)
        ship=name in SHIPS
        assert (cpu.pc,cpu.sp)==(0x8000,244),(name,hex(cpu.pc))
        assert m[0x145]==171 and m.maps==[254,171,206,255]
        assert (m[0xdd],m[0xdc],m[0x5daa])==(pad,pad^255,form)
        if ship:assert cpu.p&1 and m[0x5da3]==1 and m[0x5da0]==pad
        else:
            assert m[0x5d9c:0x5dbd]==old[0x5d9c:0x5dbd],(name,pad)
            assert (cpu.p&1)==(ref.p&1)
            old.writes.clear()
            old.reads.clear()
        m.writes.clear()
        m.reads.clear()
        return m[0x5d9d],m[0x5d9e]
    keep=fly=barrier=0
    for name in [*meta['names'],*menu.PARTNERS]:
        if name in SHIPS:continue
        for pad,wet in product((0,1,4,8,9,128,255),(0,1)):
            m[0x706]=wet
            tick(name,100,160,pad,0)
            keep+=1
    m[0x706]=0
    for name,x,y,form,button in product(SHIPS,(0,1,88,239,240),(0,1,112,207,208),(0,1,2),(0,1,2,4,8,5,6,9,10)):
        dx=2 if button&1 else -2 if button&2 else 0
        dy=2 if button&4 else -2 if button&8 else 0
        expected=(min(240,max(0,x+dx)),min(208,max(0,y+dy)))
        actual=tick(name,x,y,button,form)
        assert actual==expected,(name,x,y,button,actual,expected)
        fly+=1
    for name,form in product(SHIPS,(0,1,2)):
        # A wall to either side and a single roof/floor at the probe row.
        for pad,x,y,column,row in ((1,82,128,6,128),(2,94,128,5,128),
                                    (4,80,128,5,144),(8,80,128,5,96 if form else 112)):
            addr=0x300+(row-32)+column
            m[addr]=0x51
            assert tick(name,x,y,pad,form)==(x,y),(name,form,pad,x,y)
            m[addr]=0
            barrier+=1
    return dict(unchanged_other_routes=keep,free_flight=fly,solid_probes=barrier,minimum_SP=low)


def recovery_check(data):
    assert data['passed'] and data['candidate_SHA256']==CHILD
    assert set(data['rows'])=={'MARIO','LUIGI'}
    counts={}
    for name,row in data['rows'].items():
        assert row['passed'] and row['receipt']['ROM_SHA256']==CHILD
        q=row['receipt']['qm']
        lead=8 if name=='LUIGI' else 0
        assert not q.get('restarts') and not q.get('failedLife')
        assert [r[2] for r in q['lifeChanges']]==[2,1]
        debit=q['lifeChanges'][1][0]
        assert any(r[5]==11 and r[0]<debit and r[9]==194 for r in q['route'])
        assert any(debit<r[0]<q['pole'] and r[5:10]==[8,0,194,lead,194] for r in q['route'])
        assert q['reentry']==[lead,lead,lead//8]
        assert q['route'][-1][5:10]==[8,1,194,lead,194]
        assert debit<q['pole']<q['finished']==q['route'][-1][0]
        counts[name]=dict(reserve_debit=debit,pole=q['pole'],reentry=q['finished'])
    return counts


def compact(data):
    """Keep the controller evidence needed by the checks, dropping unrelated frame arrays."""
    metrics=('ROM_SHA256','controller_only','script_RAM_writes','passed','physical_frames',
             'native_lag_NMI','character','input_polls','counted_completions')
    recorded=('pair_selection','turns','route','lifeChanges','failedLife','restarts','reentry',
              'pole','arrived','finished','readback','cookie','bodyChecks','reentryVariant',
              'reentryWrites','returnPages','shots','kirbyFrames','checkedKirby','ringChecks',
              'restores','flightPages','leadAnchor','peak','landedY','spectator','flash')
    for row in data['rows'].values():
        raw=row['receipt']
        assert raw['controller_only'] and raw['script_RAM_writes'] is False and raw['passed']
        if 'raw_SHA256' in row:continue
        row['raw_SHA256']=H(json.dumps(raw,sort_keys=True,separators=(',',':')).encode())
        state=raw['qm']
        qm={k:state[k] for k in recorded if k in state}
        if 'kirbyFrames' in state:
            qm['poses']={k:state['poses'][k] for k in ('30','90')}
        row['receipt']=dict(qm=qm,**{k:raw[k] for k in metrics})
    return data


def validate():
    import coop_kirby_native as kirby
    import coop_camera as camera
    import coop_rejoin as lives
    import coop_lead_native as spectator
    import coop_edn8_pair as mapper

    solo,source,_,rows,parent,meta=assemble()
    previous=read('expanded-gate')
    assert H(parent)==previous['candidate_SHA256']==PIN
    assert H(solo)==previous['installed_solo_SHA256']
    image,info=apply(parent,meta)
    assert H(image)==info['candidate_SHA256']==CHILD and image[10]==11
    assert len(entry())==36 and info['flight_bytes']==171
    p=E.at(78,0xca05)
    assert parent[:p]==image[:p] and image[p:p+36]==entry()
    assert parent[p+36:OFFSET]==image[p+36:OFFSET]
    assert parent[OFFSET+171:]==image[OFFSET+171:]
    profiles=menu.snapshots(source,rows)
    matrix=menu.matrix(rows,profiles,info['names'],info['menu'])
    assert matrix==previous['menu']
    assert matrix['pairs']==10404 and matrix['blocked']==0 and matrix['duplicates']==102
    report=dict(private_only=True,candidate_SHA256=CHILD,parent_SHA256=PIN,
        installed_solo_SHA256=H(solo),header_WRAM_KiB=128,menu=matrix,
        menu_gateway=check_menu(image,rows,profiles,info['names']),
        bootstrap=check_mount(image),motion=motion_cases(image,info,parent),
        source_parent='coop-expanded-gate.json',native={},traversals={},opening_pairs={})
    assert report['menu_gateway']['matches']==102
    receipts={}
    def native(key,expected=CHILD):
        name='fleet-'+key
        data=compact(read(name))
        assert data['candidate_SHA256']==expected and data['passed']
        for row in data['rows'].values():
            assert row['passed'] and row['receipt']['ROM_SHA256']==expected
        report['native'][name]=dict(leads=list(data['rows']),tested_SHA256=expected,fixture=expected!=CHILD)
        receipts[name]=data
        return data,'coop-'+name+'.json'

    d=read('fleet-openings')
    assert d['passed'] and d['candidate_SHA256']==CHILD and len(d['rows'])==8
    for ship,mirror in product(SHIPS,(False,True)):
        key=(ship if mirror else 'MARIO')+' + '+ship
        v=d['rows'][key]
        assert v['cookie']==165 and v['readback']==6144 and v['bodyChecks']>=16
        assert v['origin'][0]<v['jump'][0] and v['landing'][0]<v['hover'][0]
        assert v['origin'][1]==v['landing'][1] and v['origin'][1]-v['hover'][1]>=55
        assert v['jump'][1]==v['hover'][1] and v['autofire']>5
        assert v['pages'] and set(map(int,v['pages']))<=set(info['pages'][ship])
        if mirror:assert v['exchanges']>=120 and v['jointFire']>0
        report['opening_pairs'][key]={k:v[k] for k in ('bodyChecks','autofire','exchanges','jointFire') if k in v}
    for partner in (*SHIPS,'SONIC'):
        data,_=native('traverse-'+partner.lower().replace(' ','-'))
        q=opening.verify(data,partner,info,stage=True)
        report['traversals']['MARIO + '+partner]=dict(pole=q['pole'],arrived=q['arrived'],finished=q['finished'])
    for key,mode in [('up-p2-kirby','kirby'),('up-kirby-pair','kirbypair'),('p2-kirby','kirby')]:
        data,filename=native(key)
        (kirby.check_flight if key.startswith('up-') else kirby.check)(data,mode,filename)
    data,filename=native('lead-continue',H(lives.fixture(image,'continue')))
    spectator.verify(data,'lead-continue',filename)
    data,filename=native('camera')
    assert set(data['rows'])=={'MARIO','LUIGI'}
    camera.check(data,receipt=filename)
    report['same_character_recovery']=recovery_check(native('rescue-stage')[0])
    import coop_stage as stage
    data,filename=native('mirror-stage')
    assert set(data['rows'])=={'MARIO','LUIGI'}
    stage.check(data,False,filename,mirror=True)
    report['matching_leads_first_life']={name:dict(pole=v['receipt']['qm']['pole'],
        reentry=v['receipt']['qm']['finished']) for name,v in data['rows'].items()}
    bus=read('edn8-bus')
    assert bus['passed'] and bus['pages']==list(E.PAGES)
    assert bus['mapper_SHA256']==mapper.PIN==H(TARGET.with_suffix('.rbf').read_bytes())
    assert bus['license_SHA256']==H(TARGET.with_name('LICENSE.txt').read_bytes())
    report.update(mapper_SHA256=mapper.PIN,mapper_simulation='coop-edn8-bus.json',
        scope='Private Mesen tests and mapper source simulation. Physical N8 Pro untested. '
        'P2 ships have directional flight and two shared shot lanes. Individual ship upgrades are pending. '
        'Both matching brother pairs cleared with a P1 loss and again without a P1 loss. P2 lives were not counted. '
        'Other limitations from the parent still apply.')
    for name,data in receipts.items():
        path=Path('docs/qa/coop-'+name+'.json')
        path.write_text(json.dumps(data,separators=(',',':'))+'\n')
    return image,report


def run():
    image,report=validate()
    assert not TARGET.is_symlink() and TARGET.resolve().parent==Path.cwd()/'build'/'coop-physics'
    assert H(TARGET.read_bytes()) in (PIN,CHILD)
    if TARGET.read_bytes()!=image:TARGET.write_bytes(image)
    assert TARGET.read_bytes()==image
    report['verified_local_path']=TARGET.as_posix()
    Path('docs/qa/coop-fleet-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(TARGET,H(image))


if __name__=='__main__':
    run()
