"""Retain exact observed wrapper versions and compact C116 funding proof."""
from pathlib import Path
from copy import deepcopy
import argparse,ast,json
import qualify_jay_c116_shared_pointer_1221 as Q

ROOT=Q.ROOT;H=Q.H;J=Q.J
FINITE='31bea1c4ae1f66f0b350c8ad0d5de4b25bd564261e623601161b71a212e2b058'
ACTUAL='8fc125c08166fbb2aee890b4f831f164f3540332af8890ed30cc8c5ddd721c2f'


def observed_finite(current):
    """Recover the exact earlier wrapper, then verify its observed digest."""
    def replace(a,b):
        nonlocal current
        assert current.count(a)==1,a
        current=current.replace(a,b,1)
    replace("    model=Path(__import__(NES.MPU.__module__,fromlist=['MPU']).__file__)\n    q['new_proof_inputs']={str(Path(NES.__file__).relative_to(ROOT)):H(Path(NES.__file__).read_bytes()),str(model):H(model.read_bytes())}\n",'')
    replace("        if stage in q['stages']:\n            q['history'].append(dict(stage=stage,prior_binding=q['stage_bindings'][stage],\n                prior_proof_canonical_SHA256=H(J(q['stages'][stage])),prior_passed=q['stages'][stage]['passed'],\n                scope='Earlier explicit stage run superseded by a fresh run; original wrapper identity retained.'))\n",'')
    replace('owner=P.physical(m);start=len(m.joint_io_writes);read_start=len(m.joint_reads);cpu.nmi()',
        'owner=P.physical(m);start=len(m.joint_io_writes);cpu.nmi()')
    replace('m.ppu_addr,m.ppuctrl,m.toggle,m.buffer','m.ppu_addr,m.toggle,m.buffer')
    replace('io.append((m.joint_io_writes[start:],m.joint_reads[read_start:]))','io.append(m.joint_io_writes[start:])')
    replace("                    ctrl=m.ppuctrl\n                    minimum=min(minimum,self.sp);owners.add(m.low_bank);hardware.add(ctrl&128)\n                    key=(H(m.bundle['raw']),pc,P.physical(m)[1],m[0x774],m[0x73ed],m[0x4ae],m[0x775],m[0xf])",
        "                    ctrl=[v for at,v in m.joint_io_writes if at==0x2000];assert ctrl\n                    minimum=min(minimum,self.sp);owners.add(m.low_bank);hardware.add(ctrl[-1]&128)\n                    key=(H(m.bundle['raw']),pc)")
    replace('physical_owner=[m.low_bank,P.OWNER&8191],hardware_CTRL=ctrl,','physical_owner=[m.low_bank,P.OWNER&8191],hardware_CTRL=ctrl[-1],')
    assert H(current.encode())==FINITE
    return current


def selected(text):
    nodes=ast.parse(text).body;wanted={'seed','Flat','CPU','domains','finite'}
    result={n.name:ast.dump(n,include_attributes=False)for n in nodes if isinstance(n,(ast.FunctionDef,ast.ClassDef))and n.name in wanted}
    for n in nodes:
        if isinstance(n,ast.Assign):
            for target in n.targets:
                if isinstance(target,ast.Name)and target.id in('FULL','ATTR'):result[target.id]=ast.dump(n.value,include_attributes=False)
    assert set(result)==wanted|{'FULL','ATTR'};return result


def run(output):
    output=output.resolve()
    path=output/'receipt.json';outer=json.loads(path.read_bytes());q=outer[Q.KEY]
    frozen={k:H(J(v))for k,v in outer.items()if k!=Q.KEY}
    assert H(J(outer['SMC16_source_qualification']))==Q.CANONICAL
    assert H(Path(Q.P.__file__).read_bytes())==Q.POSITIVE_SHA
    assert q['candidate_SHA256']==Q.CHILD
    if q['source_qualified']is True:
        q.setdefault('retention_history',[]).append(dict(sealer_SHA256=q['sealer_SHA256'],
            source_assertions_passed=True,compact_retention_complete=False,
            failure='Relative output path rejected by relative_to(ROOT) after atomic source-proof save; fixed by resolving the same owned output root.'))
    assert q['stage_bindings']['finite']['source_SHA256']==FINITE
    assert q['stage_bindings']['actual']['source_SHA256']==ACTUAL
    current=Path(Q.__file__).read_text();assert H(current.encode())==ACTUAL
    earlier=observed_finite(current)
    assert selected(earlier)==selected(current),'Finite setup/CPU/domains/function literal across wrappers'
    for name,digest in q['frozen_dependencies'].items():assert H((ROOT/name).read_bytes())==digest,name
    for name,digest in q['new_proof_inputs'].items():assert H((ROOT/name).read_bytes())==digest,name
    f,a=q['stages']['finite'],q['stages']['actual']
    assert f['passed']and a['passed']and(f['pointer_cases'],f['rawP_SP_cases'],f['all256_A_X_Y_factor_cases'])==(393216,131072,3072)
    assert len(f['pointer_domains'])==6 and set(f['pointer_domains'].values())=={65536}
    assert f['full_raw_AXYP_SP_PC_and_every_native_write_exact']and f['all256rawP_by_all256SP_for_full_and_attribute']
    assert len(a['actual_whole_normal_NMI_rows'])==5 and a['structured_complete_callbacks']==282 and a['palette_capture_cases']==9
    assert a['IRQ_masked_and_source_NMI_head_cuts']==len(a['cuts'])==14018
    assert a['raw_callback_terminal_AXYP_SP_PC_native_live_stack_all8WRAM_maps_PPU_ordered_IO_exact']and a['low_banks']==[0]
    assert all(cut['masked_IRQ_executed']and cut['source_NMI_raw_ABI_state_IO_owner_exact']for cut in a['cuts'])
    raw,installed=Q.P.Pin.read();parent,child,before,after,journal=Q.P.programs(raw)
    assert H(child)==Q.CHILD and journal==q['exact_journal']
    q['branch_head_reader_closure']=Q.P.closure(parent,before,after)
    q['IRQ_owner_write_closure']=Q.P.irq_domain(parent)
    q['observed_wrapper_versions']={
        'finite':dict(SHA256=FINITE,source=earlier,retained_exact_observed_source=True),
        'actual':dict(SHA256=ACTUAL,path=Path(Q.__file__).relative_to(ROOT).as_posix(),current_file_literal=True),
        'relationship':dict(finite_setup_CPU_domains_and_function_AST_literal=True,
            differences='Later actual-cut observer uses preserved ppuctrl state, more state/head classes, ordered I/O reads and writes; metadata binds added CPU model inputs and rerun history. Finite execution is not relabelled as the later wrapper.')}
    if q.get('traceback'):
        q['history'][-1]['retained_traceback']=q.pop('traceback')
        q.pop('failed_stage',None);q.pop('failed_source_SHA256',None)
    assert not q.get('failure')
    q.update(source_qualified=True,sealer_SHA256=H(Path(__file__).read_bytes()),
        funding=dict(reclaimed_bytes=8,body_before=305,body_after=297,guard_after=255,bridge_literal=42,
            fixed_header_bytes=19,padding_before_header_bytes=10,final_two_EA_literal=True,
            standalone_lag_win=False,cycle_saving_range=[-7,0]),
        remaining='Private source funding only. No new tail, DMA/controller change, native/DMC timing, production patch or installation qualification.')
    current_outer=json.loads(path.read_bytes());assert {k:H(J(v))for k,v in current_outer.items()if k!=Q.KEY}==frozen
    current_outer[Q.KEY]=q;temporary=path.with_suffix('.tmp')
    temporary.write_text(json.dumps(current_outer,separators=(',',':'))+'\n');temporary.replace(path)
    compact=deepcopy(q);cuts=compact['stages']['actual'].pop('cuts')
    compact['stages']['actual']['cuts_canonical_SHA256']=H(J(cuts))
    compact['stages']['actual']['cut_records_in_detailed_aggregate']=len(cuts)
    retained=dict(schema='jay-c116-shared-pointer-source-1221/v1',source_only=True,source_qualified=True,
        native_qualified=False,installable=False,installed=False,full_goal_complete=False,
        aggregate=dict(path=path.relative_to(ROOT).as_posix(),SHA256=H(path.read_bytes()),bytes=path.stat().st_size),
        preserved_C16_canonical_SHA256=Q.CANONICAL,preserved_positive_canonical_SHA256=H(J(outer[Q.P.KEY])),
        projection='Only repetitive14018 cut records omitted; exact canonical hash/count and all assertions retained. Earlier finite wrapper retained literally.',proof=compact)
    target=ROOT/'docs/qa/jay-c116-shared-pointer-source-1221.json';target.write_text(json.dumps(retained,indent=2)+'\n')
    assert Q.P.Pin.read()[0]==raw
    print('C116_SHARED_POINTER_SOURCE_QUALIFIED',Q.CHILD,target.stat().st_size,H(target.read_bytes()),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
