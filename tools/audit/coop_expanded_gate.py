"""Deliver the 128 KiB private co-op image only after the matching CPU and native checks."""
import json
from pathlib import Path

from coop_expanded_checks import E,H,assemble
import coop_expansion_native as opening
import coop_lead_native as spectator
import coop_rejoin as lives
from coop_natural import check_life
import coop_stage as stage

QA=Path('docs/qa')
TARGET=Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes')
PIN='c6ea60c2dde21ace4886f8738a7f29a0f02dec873ab58abcd23fbd5b1d1d5f68'


def read(name):
    return json.loads((QA/('coop-'+name+'.json')).read_text())


def validate():
    solo,_,parent,rows,image,meta=assemble()
    assert H(image)==meta['candidate_SHA256']==PIN
    proof=read('expanded-source')
    assert proof['candidate_SHA256']==PIN and proof['parent_SHA256']==H(parent)==E.FLIGHT
    assert proof['installed_solo_SHA256']==H(solo)
    assert proof['menu']['pairs']==10404 and proof['menu']['blocked']==0
    assert proof['menu_gateway']['matches']==102
    assert proof['bootstrap']['verified']==8 and proof['bootstrap']['fault_refusals']==9
    assert proof['render_checks']['cases']==23760
    assert proof['contact_checks']['forms']==11016
    assert [v['SHA256'] for v in proof['reader_checks']]==[H(parent),PIN]
    assert proof['lead']['debit_cases']==66564
    report=dict(candidate_SHA256=PIN,parent_SHA256=H(parent),installed_solo_SHA256=H(solo),
                header_WRAM_KiB=128,private_only=True,source='coop-expanded-source.json',
                menu=proof['menu'],native={},traversals={})
    entries=read('expanded-openings')
    assert entries['candidate_SHA256']==PIN and not entries['matching'] and entries['passed']
    assert not entries['failures'] and set(entries['rows'])==set(meta['names'])
    for n,v in entries['rows'].items():
        assert v['bodyChecks']>=16 and v['cookie']==165 and v['readback']==6144
        assert v['origin'][0]<v['jump'][0] and v['origin'][1]==v['landing'][1]>v['jump'][1]
        assert v['pages'] and set(map(int,v['pages']))<=set(meta['pages'][n])
    report['with_mario_lead']=len(entries['rows'])
    report['animated_extended_partners']=proof['partners']['animated']
    report['standing_extended_partners']=proof['partners']['static']
    def native(key,expected=PIN,names=('MARIO','LUIGI')):
        data=read(key)
        assert data['passed'] and data['candidate_SHA256']==expected,key
        assert names is None or set(data['rows'])==set(names),key
        for row in data['rows'].values():
            assert row['passed'] and row['receipt']['ROM_SHA256']==expected,key
        report['native'][key]=dict(leads=list(data['rows']),tested_SHA256=expected,fixture=expected!=PIN)
        return data
    for key in ('lead-watch','lead-scroll','lead-continue','lead-continue-mirror'):
        data=native('all-'+key,H(lives.fixture(image,'continue')))
        spectator.verify(data,key.removesuffix('-mirror'),'coop-all-'+key+'.json')
    for key in ('lead-loss','rejoin','wipe','borrow','lead-borrow','continue'):
        expected=H(lives.fixture(image,key)) if key in ('borrow','lead-borrow','continue') else PIN
        data=native('all-'+key,expected)
        filename='coop-all-'+key+'.json'
        if key=='wipe':lives.verify_wipe(data,filename)
        elif key=='continue':lives.verify_continue(data,filename)
        elif key in ('borrow','lead-borrow'):lives.verify_borrow(data,filename,lead=key=='lead-borrow')
        else:lives.verify(data,filename,lead=key=='lead-loss')
    seed=bytes.fromhex('a9 00 2c a9 02 2c a9 03')
    assert image.count(seed)==1
    life=H(image.replace(seed,b'\xa9\x03'+seed[2:]))
    for key in ('all-extra-life','all-extra-life-p1'):
        check_life(native(key,life),'coop-'+key+'.json')
    assert native('all-mirror')['dual_checks_passed']
    for partner in ('SONIC','PENTAROU'):
        data=native('all-traverse-'+partner.lower(),names=['MARIO'])
        q=opening.verify(data,partner,meta,stage=True)
        report['traversals']['MARIO + '+partner]=[q['pole'],q['arrived'],q['finished']]
    data=native('all-stage-kirby')
    stage.check(data,False,'coop-all-stage-kirby.json',partner='kirby')
    for name,v in data['rows'].items():
        q=v['receipt']['qm']
        report['traversals'][name+' + KIRBY']=[q['pole'],q['arrived'],q['finished']]
    old_header=image[:10]+bytes([10])+image[11:]
    native('expanded-alias',H(old_header),['MARIO','SUNNY','ZELDA II LINK'])
    solo_checks=native('all-solo-native',names=None)
    assert len(solo_checks['rows'])==14
    sound=read('all-alias-sound')
    assert sound['passed'] and sound['candidate_SHA256']==PIN
    music=sound['receipt']['deferred_music']
    assert music['wrap']==len(music['loads'])>=65
    report['sound_test_wrap']=music['wrap']
    report['scope']=('Private Mesen test only. All 102x102 menu combinations simulated. Native openings '
        'with Mario and each of the 55 new partners. P2 uses a shared palette and provisional movement '
        'and attacks. Not all character-specific mechanics are present. Spectator mode retains the engine '
        'timer pause. P1 must rejoin for stage transitions. Hardware support is unverified.')
    return image,report


def run():
    image,report=validate()
    target=TARGET
    assert not target.is_symlink() and target.resolve().parent==Path.cwd()/'build'/'coop-physics'
    if target.exists():assert H(target.read_bytes()) in (E.FLIGHT,PIN)
    target.write_bytes(image)
    assert target.read_bytes()==image
    report['verified_local_path']=target.as_posix()
    (QA/'coop-expanded-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(target,H(image))


if __name__=='__main__':
    run()
