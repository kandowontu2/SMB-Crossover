"""Materialize only the locally tested two-player image in the bounded playtest folder."""
import json
from pathlib import Path
import coop_alias_checks as audit


def read(name):
    return json.loads(Path('docs/qa',f'coop-{name}.json').read_text())


def stage_coverage(digest,partners):
    """Require one completed route per supported partner with each lead."""
    names={v:k for k,v in partners.items() if k!='GB PIT'}
    seen=set()
    retries=0
    for route in ['stage','mirror-stage']+[
            'stage-'+mode for mode in (
                'bass bill black chip dale don fighter gbpit imajin jay lance leo lina link '
                'mama mega mike mike_turtle nana papa peach pit popo proto raph rygar ryu '
                's2luigi s2mario s2peach s2toad samus scrooge simon sophia steve sunny tank thief toad white z2'
            ).split()]:
        data=read(route)
        assert data['passed'] and data['candidate_SHA256']==digest,route
        assert set(data['rows'])=={'MARIO','LUIGI'}
        assert data['scope'].startswith('Controller-only'),route
        for lead,row in data['rows'].items():
            q=row['receipt']['qm']
            owner=8 if lead=='LUIGI' else 0
            second=q['reentry'][1]
            assert q['reentry']==[owner,second,owner//8]
            assert q['route'][-1][5:10]==[8,1,194,second,194]
            assert q['pole']<q['finished']
            if route not in ('stage','mirror-stage'):
                assert q['pole']<q['arrived']<=q['finished']-32
                assert q['reentryVariant']==int(route=='stage-gbpit')
                if route=='stage-tank':
                    assert second==14 and q['reentryWrites']>=1 and q['tankAtlas']==32 and q['returnPages']=={'14':True}
                else:
                    assert q['reentryWrites']>5
            if route in ('stage-mega','stage-proto'):
                assert data['buster_stage_checks_passed'] and q['busterReentry']['updates']>=32
            if route in ('stage-link','stage-simon','stage-z2'):
                assert q['bladeUpdates']>=32 and q['bladePages']
            partner='GB PIT' if route=='stage-gbpit' else names[second]
            assert partners[partner]==second and (lead,partner) not in seen
            seen.add((lead,partner))
            retries+=int(len(q['lifeChanges'])>1)
    required={(lead,partner) for lead in ('MARIO','LUIGI') for partner in partners}
    assert seen==required,seen^required
    return dict(runs=len(seen),first_life=len(seen)-retries,retried=retries)


def run():
    base=audit.N.Lives.T.B.ROM.read_bytes()
    proof=read('alias-scope')
    assert audit.N.H(base)==proof['parent']
    image=audit.M.compose(audit.K.probe(base))
    digest=audit.N.H(image)
    assert digest==proof['candidate']
    from coop_camera import check_scroll,check_ships
    from coop_guests import VEHICLES
    assert check_ships(image)==1200
    from coop_private_probe import starting_form
    fire_digest=audit.N.H(starting_form(base))
    assert fire_digest!=digest
    for mode in ('camera-ships','vehicles-fire'):
        test=read(mode)
        assert test['passed'] and test['candidate_SHA256']==(fire_digest if mode=='vehicles-fire' else digest)
        assert set(test['rows'])==set(VEHICLES)
        for row in test['rows'].values():
            q=row['receipt']['qm']
            assert q['restored']>=240 and q['firing']>0
            if mode=='vehicles-fire':
                assert q['jointShots'] and q['fire']['shots']==2
            else:
                route=q['route']
                assert all(p[5]==8 and p[3]<=2 for p in route if 100<=p[0]<=150)
                assert route[3][2]==route[5][2] and route[9][2]>route[5][2]+45
                assert len(route)>=12 and route[9][2]==route[10][2]==route[11][2] and route[11][3]==1
    assert check_scroll(image)==6048
    for mode in ('camera','camera-reverse'):
        test=read(mode)
        assert test['passed'] and test['candidate_SHA256']==digest
        assert set(test['rows'])=={'MARIO','LUIGI'}
        for row in test['rows'].values():
            route=row['receipt']['qm']['route']
            hold=[p for p in route if 125<=p[0]<190]
            assert len(hold)>=2 and len({p[2] for p in hold})==1
            assert route[-1][2]>hold[-1][2]
            if mode=='camera':assert all(p[3]<6 for p in hold)
            else:assert route[8][3]==240 and route[8][2]==0
    import coop_turtles as turtles
    assert turtles.check(image)==432
    from coop_ice_checks import check as ice_poses
    assert ice_poses(base,image)==(60,288)
    for i,mode in enumerate(turtles.TURTLES):
        opening,stage=read('p2-'+mode),read('stage-'+mode)
        assert opening['candidate_SHA256']==stage['candidate_SHA256']==digest
        turtles.check_opening(opening,mode,None)
        assert stage['passed'] and set(stage['rows'])=={'MARIO','LUIGI'}
        for name,row in stage['rows'].items():
            q=row['receipt']['qm']
            lead=int(name=='LUIGI')
            assert q['pole']<q['arrived']<=q['finished']-32
            assert q['reentry']==[8*lead,turtles.IDS[i],lead]
            assert q['route'][-1][5:10]==[8,1,194,turtles.IDS[i],194]
            assert q['reentryWrites']>5 and q['classReturn']
            assert all(int(p) in (604,608,618,620) and v==255 for p,v in q['classReturn'].items())
    from coop_ice import ICE
    from coop_ice_native import check_opening as check_ice_opening,check_stage as check_ice_stage
    for mode in ICE:
        opening,stage=read('p2-'+mode),read('stage-'+mode)
        assert opening['candidate_SHA256']==stage['candidate_SHA256']==digest
        check_ice_opening(opening,mode,None)
        assert stage['passed'] and set(stage['rows'])=={'MARIO','LUIGI'}
        for name,row in stage['rows'].items():
            check_ice_stage(row['receipt']['qm'],mode,0 if name=='MARIO' else 8)
    import coop_smb2 as s2
    assert s2.check(image)==144
    assert s2.check_jumps(image)==128
    for mode in s2.MODES:
        opening,stage=read('p2-'+mode),read('stage-'+mode)
        assert opening['candidate_SHA256']==stage['candidate_SHA256']==digest
        s2.check_opening(opening,mode,None)
        assert stage['passed'] and set(stage['rows'])=={'MARIO','LUIGI'}
        for name,row in stage['rows'].items():
            s2.check_stage(row['receipt']['qm'],mode,0 if name=='MARIO' else 8)
    from coop_ff import CLASSES,check_opening,check as check_classes
    assert check_classes(image)==(504,254)
    for mode in CLASSES:
        opening=read('p2-'+mode)
        assert opening['candidate_SHA256']==digest
        check_opening(opening,mode,None)
        from coop_ff import PAGES
        stage=read('stage-'+mode)
        assert stage['passed'] and stage['candidate_SHA256']==digest
        assert set(stage['rows'])=={'MARIO','LUIGI'}
        for name,row in stage['rows'].items():
            q=row['receipt']['qm']
            i=CLASSES.index(mode)
            lead=int(name=='LUIGI')
            assert q['pole']<q['arrived']<=q['finished']-32
            assert q['reentry']==[8*lead,145+2*i,lead]
            assert q['route'][-1][5:10]==[8,1,194,145+2*i,194]
            assert q['reentryWrites']>5 and q['ringChecks']>0 and q['classReturn']
            assert all(int(p) in PAGES[i] and v==255 for p,v in q['classReturn'].items())
    from coop_stage import GUNNERS,check_gunner
    for partner in GUNNERS:
        stage=read('stage-'+partner)
        assert stage['candidate_SHA256']==digest and stage['passed']
        assert set(stage['rows'])=={'MARIO','LUIGI'}
        for name,row in stage['rows'].items():
            check_gunner(row['receipt']['qm'],partner,0 if name=='MARIO' else 8)
    from coop_menu_matrix import check as check_menu
    from roster_madeline_1226 import roster
    rows=roster(audit.C.source_parent(base))
    matrix=check_menu(image,rows)
    matrix['stage_coverage']=stage_coverage(digest,matrix['partners'])
    from coop_leads import verify as verify_leads
    matrix['native_openings_with_mario_or_luigi']=verify_leads(digest,rows)
    from coop_nmi import verify
    matrix['interrupt_checks']=verify(base,image)
    cursor=read('cursor')
    assert cursor['candidate_SHA256']==digest and cursor['passed'] and cursor['cursor_passed']
    assert {rows[n]['slot'] for n in cursor['rows']}==set(range(32))
    for row in cursor['rows'].values():
        qm=row['receipt']['qm']
        assert set(qm['visited'])==set(matrix['partners']) and qm['lastSample']>=250
    matrix['controller_start_slots']=32
    assert proof['native_pose_checks']==420
    from coop_contact_checks import check_disc,check,check_pogo,check_direct
    assert check_direct(image)==336
    assert check_disc(image)==check_disc(image,17)==396 and check_pogo(image)==96
    from coop_motion_checks import compare
    motion=compare(image)
    assert sum(row[0] for row in motion.values())==12960
    contacts=check(image)
    assert contacts['trajectories']==216 and contacts['sword_bounds']==7920
    partners={'bass':139,'ryu':141,'sophia':143,'scrooge':21,'chip':3,'dale':11,'mike':17,'jay':49,'steve':81}
    for name in ('private-probe','stage','stage-gbpit','stage-rygar','pit-pair','row2','roll',
                 'p2-link','p2-simon','p2-z2','p2-cane','p2-mega','cd-pair','js-pair','p2-chip','p2-dale','stage-chip','stage-dale',
                 'p2-jay','p2-steve','stage-jay','stage-steve','p2-mike','stage-mike','p2-scrooge','stage-scrooge','p2-bass','p2-ryu','p2-sophia','stage-bass','stage-ryu','stage-sophia',
                 'p2-rygar','p2-proto','p2-samus','contra-pair','solo-native','alias-sound'):
        result=read(name)
        assert result['passed'] and result['candidate_SHA256']==digest,name
        if name=='row2':
            from coop_guests import ROW2
            assert set(result['rows'])==set(ROW2)
        if name=='roll':
            assert set(result['rows'])=={'ROLL'}
        if name.startswith('stage'):
            assert set(result['rows'])=={'MARIO','LUIGI'}
            for row in result['rows'].values():
                q=row['receipt']['qm']
                assert q['pole']<q['finished'] and q['route'][-1][5:8]==[8,1,194]
                if name=='stage-gbpit':
                    assert q['reentryVariant']==1 and q['reentryWrites']>5
                if name=='stage-rygar':
                    assert q['reentry'][1]==137 and q['reentryWrites']>5
                partner=name.removeprefix('stage-')
                if partner in partners:
                    assert q['reentry'][1]==partners[partner] and q['reentryWrites']>5
                    assert q['finished']>=q['arrived']+32
                    if partner!='scrooge':assert q['ringChecks']>0
        if name in ('p2-link','p2-simon','p2-z2','p2-cane'):
            assert set(result['rows'])=={'MARIO','LUIGI'}
            assert all(row['receipt']['qm']['defeated'] for row in result['rows'].values())
            continue
        if name.startswith('p2-') or name=='contra-pair':
            assert result['mega_checks_passed'] and len(result['rows'])==2
        if name=='js-pair':
            assert result['mega_checks_passed'] and set(result['rows'])=={'JAY MCCRAY','STEVE HERMANN'}
        if name=='cd-pair':
            assert result['mega_checks_passed'] and set(result['rows'])=={'CHIP','DALE'}
            for lead,partner in (('CHIP',11),('DALE',3)):
                q=result['rows'][lead]['receipt']['qm']
                assert q['leadVariant']==int(lead=='DALE') and q['restores']>120
                assert len(q['poses'])==121 and all(p[8:]==[14,partner] for p in q['poses'].values())
        if name=='pit-pair':
            assert result['mega_checks_passed'] and set(result['rows'])=={'PIT','GB PIT'}
        if name=='private-probe':
            assert result['dual_checks_passed'] and result['synthetic_rejoin_checks']==768
            assert result['synthetic_swim_checks']==516
        if name=='solo-native':
            assert len(result['rows'])==14
        if name=='alias-sound':
            assert result['receipt']['deferred_music']['wrap']==73
    destination=Path('build/coop-local/SMB-Crossover-2P-MMC5.nes')
    destination.parent.mkdir(exist_ok=True)
    assert not destination.is_symlink() and destination.resolve().parent==Path.cwd()/'build'/'coop-local'
    destination.write_bytes(image)
    assert destination.read_bytes()==image
    Path('docs/qa/coop-menu-matrix.json').write_text(json.dumps(matrix,indent=2)+'\n')
    print(destination.resolve(),digest)


if __name__=='__main__':
    run()
