"""Run the ownership-change IRQ cases without adding synthetic status reads.

The initial instrumentation used a traced read of $4015 to inspect every
$5117 store. That changed the uninterrupted reference log. Inspect the model
with list.__getitem__ instead and keep the strict IRQ vector comparator.
"""
from pathlib import Path
from unittest.mock import patch
import inspect
import json
import sys
import check_parodius_music_irq_1212 as Q
import compose_parodius_area_1212 as C

T,N,CPU,STOP,H=Q.T,Q.N,Q.CPU,Q.STOP,Q.H


def full(m,watch=None,loan_contract=True):
    T.clear(m);N.put(m,NmiDisable=0)
    c=CPU(memory=m,pc=STOP[0]);c.a,c.x,c.y,c.p,c.sp=0xa7,23,61,0x31,STOP[1]
    before=T.regs(c);smc=T.peek(m,0x15a,0x17b)
    borrowed=(3,4,0x45,*range(0xe0,0xf0));loan=None;loan_count=0
    pa=C.program()['pa']['symbols']if loan_contract else {}
    minimum=255;E=[]
    c.nmi()
    for _ in range(600000):
        if(c.pc,c.sp)==STOP:break
        assert m.rawtags[0]==0xfe,'Physical126 fixed IRQ remains resident'
        minimum=min(minimum,c.sp)
        point=T.point(c)
        if loan_contract and point==(0xab,pa['JPaCallBridge']):
            assert loan is None,'No nested Parodius bridge loan'
            loan=dict(zp=bytes(m[a]for a in borrowed),smc=T.peek(m,0x15a,0x17b),
                      live=T.peek(m,0x101+c.sp,0x200),sp=c.sp)
        if loan_contract and point==(0xab,pa['JPaCoreReturn']):
            assert loan is not None,'Core return has the dedicated bridge frame'
            actual=bytes(m[a]for a in borrowed)
            assert actual==loan['zp'],('Exact19 bridge loan',
                [(hex(i),a,b)for i,a,b in zip(borrowed,loan['zp'],actual)if a!=b])
            assert T.peek(m,0x15a,0x17b)==loan['smc'],'Bridge retains33 live SMC bytes'
            assert c.sp==loan['sp']-1 and T.peek(m,0x101+loan['sp'],0x200)==loan['live']
            loan=None;loan_count+=1
        op=list.__getitem__(m,c.pc)
        if op==0x8d:
            target=list.__getitem__(m,c.pc+1)|list.__getitem__(m,c.pc+2)<<8
            if target==0x5114:raise AssertionError('NMI wrote5114')
            if target==0x5117:
                old=m.rawtags[3];new=c.a
                if old!=new and 0xab in(old,new):
                    assert not(list.__getitem__(m,0x4015)&16),('E43 ownership changes only after DMC stop',T.point(c),old,new)
                E.append([T.point(c),old,new,list.__getitem__(m,0x4015)])
        if watch:watch(c)
        assert m[c.pc],('NMI BRK',T.point(c))
        c.step()
    else:raise AssertionError(('Mounted native Parodius NMI bound',T.point(c)))
    assert T.regs(c)==before,('NMI exact endpoint',before,T.regs(c))
    assert T.peek(m,0x15a,0x17b)==smc,('33 SMC bytes restored',
        [(hex(0x15a+i),a,b) for i,(a,b) in enumerate(zip(smc,T.peek(m,0x15a,0x17b))) if a!=b])
    assert loan is None,'No outstanding native19-byte bridge loan'
    assert not m.blocked
    c.pa_irq_summary=dict(cycles=c.processorCycles,minimum_SP=minimum,E_publications=E,
                          exact19_bridge_loans=loan_count)
    return c


def main():
    assert inspect.getsource(full)==inspect.getsource(Q.full).replace(
        'm[0x4015]','list.__getitem__(m,0x4015)')
    name=sys.argv.pop(1)
    cases={'a':Q.CASES[8:11],'b':Q.CASES[11:14],'early':Q.CASES[:8]}[name]
    out=C.ROOT/f'build/pa-area-irq-{name}-1212/receipt.json'
    prior=json.loads(out.read_bytes()) if out.exists() else {}
    with patch.multiple(Q,C=C,OUT=out,CASES=cases,full=full):
        Q.main()
    result=json.loads(out.read_bytes())
    if prior.get('failure'):
        result['prior_observer_failure']=prior['failure']
        result['unchanged_completed_cases']=list(prior['cases'])
        assert all(result['cases'][k]==v for k,v in prior['cases'].items())
    result['bindings'][str(Path(__file__).resolve())]=H(Path(__file__).read_bytes())
    out.write_text(json.dumps(result,separators=(',',':'))+'\n')


if __name__=='__main__':main()
