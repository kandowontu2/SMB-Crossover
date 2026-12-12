"""Whole-host V3 source controls with exact six-cell loan and source hook."""
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_darkwing_joint_host_v3_1211 as C
import check_darkwing_joint_host_1211 as Frozen

T,D=Frozen.T,Frozen.D


class Recorder(Frozen.Recorder):
    def __init__(self):
        super().__init__();self.lower_open=False;self.lower_calls=0;self.loan_refs=set()
        self.lower_stores={r['pc']for r in self.dw['instructions']if r.get('op')=='STA'and r.get('operand')==0x5114}
        assert len(self.lower_stores)==4
        self.heads={r['pc']:r for r in self.dw['instructions']}
    def watch(self,c):
        m=c.memory;tag,pc=T.point(c)
        if self.status and(pc,c.sp)==self.status['stop']:
            assert(c.a,c.x,c.y,c.p&0xcf)==self.status['cpu']and m.rawtags[1]==self.status['A']
            self.status=None;self.statuses+=1
        if self.bridge and(pc,c.sp)==self.bridge['stop']:
            b=self.bridge
            assert T.peek(m,0xde,0xec)==b['ZP']and T.peek(m,3,5)==b['0304']
            assert m.rawtags[2]==b['C']and T.N.get(m,'CurrentBankC')==b['C']and m.rawtags[1]==0xe6
            assert (c.a,c.x,c.y,c.p&0xcf)==(0xe6,14,b['Y'],(b['P']&0x4c)|0x81),'Old E bridge return AXYP ABI'
            self.bridge=None;self.bridges+=1
        if tag in(0xed,0xee)and pc==self.s['JDwCallBridge']:
            assert self.bridge is None
            ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.bridge=dict(stop=((ret+1)&65535,c.sp+2),ZP=T.peek(m,0xde,0xec),C=m.rawtags[2],**{'0304':T.peek(m,3,5)})
        if tag==0xb3 and pc==self.s['JDwCoreReturn']and self.pending:
            assert not self.lower_open and m.rawtags[0]==0xfe
            b=self.pending;ref=b['cpu']
            assert b['events']==self.reference.events and b['mapper']==self.reference.mapper
            assert T.peek(m,0x7400,0x74a0)==D.projection(self.reference)
            assert(c.a,c.x,c.y,c.p&0xcf)==(ref.a,ref.x,ref.y,ref.p&0xcf),'Original Darkwing physical AXYP'
            self.bridge.update(Y=c.y,P=c.p)
            for at,v in b['events']:self.digest.update(bytes((at-0x4000,v)))
            self.stores+=len(b['events']);self.maps+=len(b['mapper']);self.pending=None
        if tag!=0xb3:return
        row=self.heads[pc]
        # All direct/private driver ZP references and both indexed loan loops
        # stay in the admitted six cells, except the saved original03/04.
        operand=row.get('operand')
        if isinstance(operand,int)and 0xde<=operand<0xec:
            actual=operand+c.x if operand==0xde and row['op']in('LDA','STA')and pc>=self.ds['DwLoanBridge']else operand
            assert 0xde<=actual<0xe4,('Six-cell loan escaped',hex(pc),hex(actual))
            self.loan_refs.add(actual)
        if pc in self.lower_stores:
            if c.a==0xb1:
                assert not self.lower_open and m.rawtags[0]==0xfe;self.lower_open=True
            else:
                assert c.a==0xfe and self.lower_open and m.rawtags[0]==0xb1
                self.lower_open=False;self.lower_calls+=1
        if self.lower_open and pc in self.writers:assert m.rawtags[1]==0xb2
        if pc in(self.ds['DwNativeInit'],self.ds['DwNativePlay']):
            assert self.pending is None and(c.x,c.y)==(0,0)and not c.p&0xcb
            init=pc==self.ds['DwNativeInit']
            if init:
                assert T.peek(m,0x7400,0x74a4)==bytes(164)
                self.reference=D.Memory(self.dw['source_payload']);self.inits.append(c.a)
            else:assert self.reference is not None;self.plays+=1
            ref=Frozen.original_call(self.reference,0x8003 if init else 0x8000,c.a,c.p)
            self.pending=dict(cpu=ref,events=[],mapper=[])
        if pc in self.writers:
            at,mode=self.writers[pc];at+=c.x if mode=='abx'else c.y if mode=='aby'else 0
            assert self.pending is not None and(at==0x4015 and c.a==15 or 0x4000<=at<=0x400f)
            self.pending['events'].append((at,c.a))
        if pc in self.mapper:
            assert self.pending is not None;self.pending['mapper'].append((self.mapper[pc],c.a))
        if pc==self.ds['DwNoDmcStatus']:
            assert self.status is None;ret=m[0x101+c.sp]|m[0x102+c.sp]<<8
            self.status=dict(stop=((ret+1)&65535,c.sp+2),cpu=(c.a,c.x,c.y,c.p&0xcf),A=m.rawtags[1])
    def result(self):
        q=super().result();assert not self.lower_open
        q.update(lower49_scoped_API_calls=self.lower_calls,lower126_restored_at_every_return=True,
            six_cell_references=sorted(self.loan_refs),all14_native_ZP_plus03_04_restored=True,
            old_E_return_AXYP_ABI_exact=True)
        return q


class CPU(Frozen.CPU):recorder=None


def loan_reference_closure():
    dw=C.program()['dw'];rows=[]
    for row in dw['instructions']:
        mode,operand=row['mode'],row['operand']
        if mode in('zpg','zpx','zpy','inx','iny','ind')or mode in('abs','abx','aby')and operand<0x100:
            assert operand in(3,4,*range(0xde,0xe4)),('Unowned C51 low-memory helper reference',row)
            if mode in('zpx','zpy'):
                assert operand==0xde and row['pc']>=dw['symbols']['DwLoanBridge']
            rows.append(row)
    return dict(passed=True,all_C51_core_and_dispatch_instruction_heads=len(dw['instructions']),
        low_memory_reference_heads=rows,allowed_direct=[3,4,*range(0xde,0xe4)],
        only_indexed_ZP_base=0xde,index_domain=[0,5],unused_loan=[0xe4,0xec],
        source_no_indexed_ZP_or_absolute_aliases=dw['producer_closure']['indirect_absolute_or_indexed_ZP_aliases']is False,
        source03_04_saves='Each complete Init/Play saves03/04 in74A1/74A2 and restores them before API return.')


def fresh_inverse(raw,image):
    class ROM:
        def read_bytes(self):return image
    funcs=(C.program,C.plan,C.FROZEN_PROGRAM,C.FROZEN_PLAN,C.Base.FROZEN_PROGRAM,C.Base.FROZEN_PLAN,
        C.Base.Base.FROZEN_FF_PROGRAM,C.Base.Base.FROZEN_FF_PLAN,C.FF.FROZEN_PROGRAM,C.FF.FROZEN_PLAN,
        C.Dw.program,C.Dw.Base.program,C.Dw.Base.Fast.program,C.Dw.Base.Fast.Base.program,
        C.Joint.program,C.Joint.plan,C.FF.Ui.program)
    for f in funcs:f.cache_clear()
    with patch.object(C.Joint,'ROM',ROM()):assert C.inverse(image)==raw and C.parent()==raw
    return dict(passed=True,cold_all_versioned_component_caches=True,fake_installed_inverse_exact=True,actual_Downloads_untouched=True)


def main():
    Frozen.C=C;Frozen.Recorder=Recorder;Frozen.CPU=CPU
    prior=json.loads(C.OUT.read_bytes())if C.OUT.exists()else{}
    core=prior.get('proven_core',prior)if 'paired'in prior or 'proven_core'in prior else None
    raw=C.parent();image=C.compose(raw);q=C.describe(raw);q['passed']=False;q['stages']={}
    if core:
        q['proven_core']=core
        q['proven_core_receipt_SHA256']=C.H((json.dumps(core,separators=(',',':'))+'\n').encode())
    q['rejected_preliminary_checks']=list(prior.get('rejected_preliminary_checks',[]))
    if prior.get('error'):
        disposition='Unqualified V3 check; exact failure retained.'
        if prior['candidate_SHA256'].startswith('41ad'):
            disposition='V3 41ad omitted the relocated dispatch journal row and entered data; corrected V3 journal publishes the new50B table.'
        elif all(prior.get('stages',{}).get(name,{}).get('passed')for name in('opening','lifecycle','menu','foreign','fresh_inverse')):
            disposition='All runtime stages passed, but the checker was extended with a static helper-reference closure during execution; final source binding correctly rejected that run. Frozen rerun below.'
        q['rejected_preliminary_checks'].append(dict(candidate_SHA256=prior['candidate_SHA256'],
            receipt_SHA256=C.H(C.OUT.read_bytes()),error=prior['error'],
            disposition=disposition))
    q['six_loan_reference_closure']=loan_reference_closure()
    for path in(Path(__file__),Path(Frozen.__file__)):q['bindings'][str(path.resolve())]=C.H(path.read_bytes())
    def save():C.OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['stages']['opening'],m=Frozen.opening(image);save();print('DW_V3_OPENING_PASS',flush=True)
            q['stages']['lifecycle']=Frozen.lifecycle(m);save();print('DW_V3_LIFECYCLE_PASS',flush=True)
            q['stages']['menu']=Frozen.menu(image);save();print('DW_V3_MENU_PASS',flush=True)
            q['stages']['foreign']=Frozen.foreign(raw,image);save();print('DW_V3_FOREIGN_PASS',flush=True)
        q['stages']['fresh_inverse']=fresh_inverse(raw,image)
        q['bindings_unchanged_at_end']=all(C.H(Path(name).read_bytes())==value for name,value in q['bindings'].items())
        assert q['bindings_unchanged_at_end'];q['passed']=True;save()
        print('DW_V3_SOURCE '+C.H(C.OUT.read_bytes()),flush=True)
    except Exception as error:
        q['error']=repr(error);q['traceback']=traceback.format_exc();save();raise
    finally:CPU.recorder=None


if __name__=='__main__':main()
