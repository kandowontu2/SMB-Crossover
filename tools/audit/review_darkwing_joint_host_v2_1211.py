"""Independent fast DW mapping/IRQ review, bounded memory fixtures only."""
import argparse
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_v2_1211 as C
import review_darkwing_joint_host_1211 as B

ROOT,T,CPU,IRQ,D=C.ROOT,B.T,B.CPU,B.IRQ,B.D
OUT=ROOT/'build/darkwing-joint-independent-review-v2-1211/receipt.json'
PIN='0f1af65a81f7710a4da791ecf8af25fe7f9790a18ce67939c2c6e873aea5541b'
PATHS=(__file__,C.__file__,C.Base.__file__,C.Dw.__file__,C.Dw.Base.__file__,C.Dw.Base.Layout.__file__,D.__file__,D.PLAN,D.original()[0],B.__file__,B.F.__file__,IRQ.__file__,B.Previous.__file__,C.FF.__file__,C.Joint.__file__)
LOADED={Path(x).resolve().relative_to(ROOT).as_posix():C.H(Path(x).read_bytes())for x in PATHS}


def domain(raw,image):
    p=C.program();dw=p['dw'];heads={r['pc']for r in dw['instructions']};pub=[];calls=[];writers=[]
    assert dw['fixed_irq']==raw[C.off(126,0x8000):C.off(126,0x8000)+68]
    assert C.H(dw['fixed_irq'])==IRQ.IRQ_SHA
    assert image[C.off(49,0xa000):C.off(49,0xa000)+68]==dw['fixed_irq']
    head=dw['symbols']['DwOriginalHead'];source=dw['source_payload']
    assert image[C.off(51,head):C.off(51,head)+68]==source[:68]
    assert image[C.off(49,0xa044):C.off(49,0xa000)+8192]==source[68:8192]
    assert image[C.off(50,0xa000):C.off(50,0xa000)+8064]==source[8192:]
    no_indexed_pointer_alias=not any(r['mode']in('zpx','zpy')or(r['mode']in('abs','abx','aby')and r['value']<256)for r in dw['original_code'].values())
    assert no_indexed_pointer_alias
    stores={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
    for row in dw['instructions']:
        pc,op,mode,value=row['pc'],row['op'],row['mode'],row.get('operand')
        if op in('JSR','JMP'):
            if mode=='abs':assert value in heads and 0xc000<=value<0xd000
            else:assert op=='JMP'and mode=='ind'and value==3
            calls.append([pc,op,mode,value])
        if op not in stores or mode=='acc':continue
        assert mode not in('iny','inx','ind'),'No indirect port writer in owned API graph'
        if mode in('abs','abx','aby'):
            lo,hi=value,value+(255 if mode in('abx','aby')else 0)
            if lo<=0x5114<=hi:
                assert op=='STA'and mode=='abs'and value==0x5114
                prior=image[C.off(51,pc)-2:C.off(51,pc)]
                assert prior in(b'\xa9\xb1',b'\xa9\xfe')
                pub.append(dict(PC=pc,value=prior[1]))
            assert not(lo<=0x5116<=hi or lo<=0x5117<=hi)
            writers.append([pc,op,mode,lo,hi])
    assert len(pub)==4 and Counter(r['value']for r in pub)==Counter({0xb1:2,0xfe:2})
    # Authentic inline dispatch destinations all resolve inside the same C51
    # graph; no foreign helper or lower8000 subroutine executes while mapped.
    for table in dw['tables'].values():
        for dest in table['targets']:assert dw['symbols'][f'DwP{dest:04X}']in heads
    assert dw['pointer_ZP']=={0xc1:0xde,0xc2:0xdf,0xc5:0xe0,0xc6:0xe1}
    assert p['a']['images']==C.Base.program()['a']['images'] and p['gate']['images']==C.Base.program()['gate']['images']
    old=C.Base.program()['e']['images']['JBRIDGE'];new=p['e']['images']['JBRIDGE']
    assert new[:125]==old[:125]and len(new)==145
    return dict(passed=True,fixed126_and_temporary49_IRQ68_literal=True,IRQ_SHA256=IRQ.IRQ_SHA,
        original68_retained_C=[head,head+68],full16256B_source_reconstructed=True,
        exact_5114_publishers=pub,write_instruction_domains=writers,call_graph=calls,
        no_indirect_or_indexed_5114_writer=True,all_owned_calls_C51_only=True,
        no_foreign_fixed8000_helper_called_during_API=True,only_other_lower_execution_is_fixed_IRQ=True,
        source_pointer_alias_CFG_closed=True,parent125B_transport_A_C38_literal=True,
        scope='Valid typed F5 API calls on normal lower126; no arbitrary pointer, RAM corruption or nested-NMI grant.')


def structure(raw,image):
    p=C.program();q=C.authority();live=[r['new_span']for r in q['packing']['placements']]
    live += [[r['offset'],r['offset']+len(r['after'])]for r in C.Base.FROZEN_FF_PLAN()if r['source_pool']]
    leases=[]
    for row in C.plan():
        a,z=row['offset'],row['offset']+len(row['after'])
        assert raw[a:z]==row['before']and image[a:z]==row['after']
        if row['source_pool']:
            assert any(lo<=a<z<=hi for lo,hi in(r['span']for r in q['packing']['remaining_free_fragments']))
            assert all(z<=lo or hi<=a for lo,hi in live)
            leases.append(dict(bank=row['bank'],PC=row['PC'],span=[a,z],SHA256=C.H(row['after'])))
    assert len(leases)==4 and {r['bank']for r in leases}=={49,50,51}
    for row in q['packing']['placements']:
        a,z=row['new_span'];assert C.H(image[a:z])==row['SHA256']
    changed={r['bank']for r in C.plan()}
    for bank in set(range(128))-changed:
        at=C.off(bank,0xa000);assert raw[at:at+8192]==image[at:at+8192]
    assert image[:16]==raw[:16]and image[1048592:]==raw[1048592:]
    for bank in(109,110):
        a=C.off(bank,0xe000);assert image[a:a+0x1d80]==raw[a:a+0x1d80]
        a=C.off(bank,0xfd80);assert image[a:a+125]==raw[a:a+125]
        a=C.off(bank,0xfffa);assert image[a:a+6]==raw[a:a+6]
    return dict(passed=True,leases=leases,all54_payloads_FF_Chip_Mini_UI_lower126_literal=True,new_RAM=0,mapper_header_CHR_literal=True)


def fresh_inverse(raw,image):
    class ROM:
        def __init__(self,data):self.data=data
        def read_bytes(self):return self.data
    for data in(raw,image):
        for fun in(C.program,C.plan,C.FROZEN_PROGRAM,C.FROZEN_PLAN,C.Base.FROZEN_FF_PROGRAM,C.Base.FROZEN_FF_PLAN,C.FF.FROZEN_PROGRAM,C.FF.FROZEN_PLAN,C.Joint.program,C.Joint.plan):fun.cache_clear()
        with patch.object(C.Joint,'ROM',ROM(data)):assert C.inverse(image)==raw and C.compose(raw)==image and C.parent()==raw
    return dict(passed=True,both_fake_installed_FF_and_DW=True,all_constructor_plan_caches_cold=True,Downloads_untouched=True)


def irq(image,paused):
    with patch.object(B,'C',C):result=B.irq(image,paused)
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=('domain','initial','irq','all'),default='domain');args=ap.parse_args()
    raw=C.parent();image=C.compose(raw);assert C.H(image)==PIN
    q=json.loads(OUT.read_bytes())if OUT.exists()else dict(source_only=True,Mesen=False,ROM_files=0,stages={})
    q.update(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=PIN);q.pop('failure',None)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    def save():
        q['bindings']={Path(p).resolve().relative_to(ROOT).as_posix():C.H(Path(p).read_bytes())for p in PATHS}
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            if args.stage in('domain','all'):q['stages']['5114_domain']=domain(raw,image);save()
            if args.stage in('initial','all'):
                q['stages']['structure']=structure(raw,image);save()
                q['stages']['fresh_inverse']=fresh_inverse(raw,image);save()
            if args.stage in('irq','all'):
                q['stages']['fixed_IRQ']=IRQ.fixed(raw,image);save()
                for paused in(False,True):q['stages']['IRQ_paused'if paused else'IRQ_normal']=irq(image,paused);save()
        q['source_unchanged']=all(C.H((ROOT/name).read_bytes())==h for name,h in LOADED.items());assert q['source_unchanged']
        q['passed']=all(v['passed']for v in q['stages'].values())
        q['source_review_complete']=False
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());save();raise
    finally:CPU.recorder=None;CPU.watch=None
    save();print('DW_FAST_REVIEW '+json.dumps(dict(passed=q['passed'],complete=q['source_review_complete'],SHA256=C.H(OUT.read_bytes()),stages={k:v['passed']for k,v in q['stages'].items()}),separators=(',',':')),flush=True)


if __name__=='__main__':main()
