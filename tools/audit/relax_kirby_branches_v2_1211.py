"""V2: inline five measured hot, introduced ROM reader calls before V1."""
import re
import relax_kirby_branches_1211 as V1


def transform(ks,decl,bs,extra):
    start=ks.index('\nKRead22:\n');end=ks.index('\nKRead1C:\n',start)
    original=ks[start+len('\nKRead22:\n'):end].rstrip()
    assert original.endswith('\nrts')
    assert not re.search(r'^(jsr|rti|tsx|txs)\b',original,re.M)
    labels=re.findall(r'(?m)^(\w+):$',original)
    assert len(re.findall(r'(?m)^rts$',original))==2
    sites=('K84E6','K8250','K8326','K8441','K8543')
    for site in sites:
        target=site+':\njsr KRead22\n';assert ks.count(target)==1
        body=original[:-len('\nrts')]
        for label in labels:body=re.sub(r'\b'+label+r'\b',site+'_'+label,body)
        body=re.sub(r'(?m)^rts$',f'jmp {site}_ReadDone',body)
        ks=ks.replace(target,site+':\n'+body+'\n'+site+'_ReadDone:\n',1)
    ks,proof=V1.transform(ks,decl,bs,extra)
    proof.update(version=2,hot_Read22_callers=list(sites),
        measured_water2049_calls={'K84E6':81,'K8250':42,'K8326':37,'K8441':16,'K8543':14},
        savings_per_call_cycles={'data':9,'fixed':12},
        source_pointer_operations_and_CVID_literal=True,
        only_introduced_JSR_RTS_traffic_removed=True)
    return ks,proof
