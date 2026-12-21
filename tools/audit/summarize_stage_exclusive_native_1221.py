"""Compact interpretation of the frozen native attribution; never runs Mesen."""
from pathlib import Path
from hashlib import sha256
from collections import Counter,defaultdict
import argparse,json,statistics

ROOT=Path(__file__).resolve().parents[2]
INPUT=ROOT/'build/stage-exclusive-native-1221/receipt.json'
PIN='729a327e98f8467a6dd147d331b74d681b62f697e75fc6117743afa2c28a9e24'
H=lambda b:sha256(b).hexdigest()


def stats(values):
    return dict(count=len(values),mean=round(statistics.mean(values),3),min=min(values),max=max(values),sum=sum(values))


def summarize(rows):
    regions=Counter();heads=Counter();calls=defaultdict(Counter)
    for row in rows:
        assert row['accounted_elapsed']==row['inclusive_elapsed']==row['cycles']+row['nested_interrupt_elapsed']
        regions.update({x['key']:x['cycles']for x in row['top_regions']})
        heads.update({x['key']:x['cycles']for x in row['top_heads']})
        for key,value in (row['calls'].items()if isinstance(row['calls'],dict)else[]):calls[key].update(value)
    return dict(exclusive=stats([r['cycles']for r in rows]),inclusive_elapsed=stats([r['inclusive_elapsed']for r in rows]),
        nested_interrupt_elapsed=stats([r['nested_interrupt_elapsed']for r in rows]),
        top_captured_regions=[dict(key=k,cycles=v,mean_per_context=round(v/len(rows),3))for k,v in regions.most_common(8)],
        top_captured_heads=[dict(key=k,cycles=v,mean_per_context=round(v/len(rows),3))for k,v in heads.most_common(5)],
        top_returned_JSR=[dict(key=k,**v,mean_exclusive_per_context=round(v['exclusive']/len(rows),3))
            for k,v in sorted(calls.items(),key=lambda x:x[1]['exclusive'],reverse=True)[:8]])


def run(output):
    raw=INPUT.read_bytes();assert H(raw)==PIN
    q=json.loads(raw);assert q['passed']and q['native_executed']
    observer=ROOT/'tools/audit/profile_stage_exclusive_native_1221.py'
    assert H(observer.read_bytes())==q['source_SHA256']
    for path,digest in q['observer_dependencies'].items():assert H((ROOT/path).read_bytes())==digest,path
    result=dict(passed=True,source_only_summary=True,new_native_runs=0,
        summary_source_SHA256=H(Path(__file__).read_bytes()),ROM_SHA256=q['ROM_SHA256'],
        native_aggregate=dict(path=str(INPUT.relative_to(ROOT)),SHA256=PIN,bytes=len(raw)),
        observer_source_SHA256=q['source_SHA256'],observer_dependencies=q['observer_dependencies'],rows={},
        limits=[
            'Four natural controller openings, one task2 transition and24 physical task3 frames each; no walking/crowded/campaign or universal cadence qualification.',
            'Main/NMI/IRQ inclusive intervals overlap; never add their averages. Exclusive time includes native stalls and DMA. Hardware entry7 and final RTI are included in interrupt context.',
            'Instruction heads and32-byte regions retain only top32/top24 per context. Their combined rankings are partial lower bounds. Returned JSR dictionaries are not truncated, but inclusive child scopes overlap and include the initiating JSR.',
            'Burns final in-progress Main is a separate partial, excluded from completed-Main statistics.',
            'Iterator snapshot covers23 slots06E2..06F8; actual B6F9 empty exit proves the complete current guard. Snapshot active_enemy_flags reads000F..0014 and is not the actual six Enemy_Flag cells0010..0015; no enemy-population claim uses it.'],
        shared_findings=dict(
            iterator='Every reached A155 iterator takes existing B6D2 empty shortcut; historical full24-slot-loop target is closed.',
            farcall='Largest shared instruction-address cost is RAM0140/0160 FarCall transport. Generic rewrite is held without an exact contract-preserving replacement.',
            task2_clear=dict(owner='PhysicalPRG126 SecondaryGameSetup8768..<8798, primary alias8758',
                hot_span='876E..<8774',writes='256 ascending zero writes04AE..05AD, Y0 at return',
                measured_body_cycles=2559,all_four_identical=True,
                candidate='Paired adjacent stores retain ascending order; needs4 extra bytes versus the6-byte loop. Existing-span funding and all aliases/ISR/public-state proof remain pending; no patch proposed.'),
            music='Octopus PRG42 native music C87B/D4FD/D016 is the largest observed NMI spike. It is a separate native music-owner optimization, not generic iterator work.'))
    for name,row in q['rows'].items():
        profile=row['profile'];binding=q['row_bindings'][name]
        assert binding['wrapper_source_SHA256']==q['source_SHA256']and binding['actual_script_SHA256']==row['script_SHA256']
        phases={}
        for kind in('Main','NMI','IRQ'):
            groups=defaultdict(list)
            for sample in profile[kind]:groups[sample['task']].append(sample)
            phases[kind]={str(task):summarize(samples)for task,samples in groups.items()}
        mains=[r for r in profile['Main']if r['task']==3]
        transport=[];all_present=True
        for sample in mains:
            regions={x['key']:x['cycles']for x in sample['top_regions']}
            all_present&=all(k in regions for k in('48:0:0140','48:0:0160'))
            transport.append(sum(regions.get(k,0)for k in('48:0:0140','48:0:0160')))
        reached=[r for r in mains if 'iterator'in r]
        assert all(r.get('empty_guard_entries')==r.get('empty_guard_exits')==1 for r in reached)
        maximum=max(profile['NMI'],key=lambda r:r['cycles'])
        result['rows'][name]=dict(passed=row['passed'],native_execution=row['native_execution'],binding=binding,
            profile_SHA256=H(json.dumps(profile,sort_keys=True,separators=(',',':')).encode()),
            phase_statistics=phases,task3_RAM_transport=dict(**stats(transport),both_regions_present_in_all_samples=all_present,
                scope='Exact totals for these two32-byte regions when both are present; excludes ROM caller prefixes.'),
            iterator=dict(reached=len(reached),empty_guard_exits=len(reached),not_entered=len(mains)-len(reached)),
            observed_RTI=dict(inner_count=profile['inner_RTI'],vector_entries=profile['vector_reads'],
                fallback_entries=profile['fallback_entries'],alias_returns=profile['alias_returns'],
                ambiguous_returns=profile['ambiguous_returns'],first_inner=next((r for r in profile['rti_events']if not r['outer']),None)),
            maximum_NMI=dict(frame=maximum['frame'],exclusive=maximum['cycles'],inclusive=maximum['inclusive_elapsed'],
                top_regions=maximum['top_regions'][:5]),
            partial=[dict(kind=r['kind'],task=r['task'],frame=r['frame'],exclusive=r['cycles'],inclusive=r['inclusive_elapsed'])for r in profile['partial']])
    result['history']=dict(revisions=q['observer_history'],
        historical_batches=[dict(wrapper_source_SHA256=b['wrapper_source_SHA256'],row_bindings=b['row_bindings'],
            names=list(b['rows']),scope=b['scope'])for b in q['historical_native_batches']],
        attempts=[dict(name=a['name'],source_SHA256=a['wrapper_source_SHA256'],script_SHA256=a['actual_script_SHA256'],
            stage=a['stage'],receipt_SHA256=a.get('observed',{}).get('receipt_SHA256'),
            passed=a.get('observed',{}).get('passed',a.get('passed')),
            reason=a.get('observed',{}).get('receipt',{}).get('reason',a.get('exception')))for a in q['attempts']])
    output.mkdir(parents=True,exist_ok=True);path=output/'receipt.json';path.write_text(json.dumps(result,indent=2)+'\n')
    assert INPUT.read_bytes()==raw
    print('STAGE_EXCLUSIVE_SUMMARY',H(path.read_bytes()),path.stat().st_size,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);run(parser.parse_args().output)
