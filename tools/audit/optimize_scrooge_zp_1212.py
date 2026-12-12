"""Keep the Scrooge player's direct variables in private RAM between calls.

The DC/DD pointer and frequently referenced DE/DF and E4/E5 pairs stay
in zero page. The only indexed DC pointer is the driver's indirect Y
mode. E4X has X=0 at ScP88F1. Retain public PCs by compacting dead exits
to local BRK guards and padding only the gap before the Init entry.
"""
from functools import lru_cache
from pathlib import Path
import re
import compose_scrooge_core_1212 as Core

H=Core.H


def revise(p,compact=False):
    s=p['symbols']
    text=p['source']
    kernel,entries=text.split('ScNativeInitTrack:\n')
    entry='ScNativeInitTrack:\n'
    assert kernel.count(' jmp ScUnreachable\n')==21
    kernel=kernel.replace(' jmp ScUnreachable\n',' brk\n')
    direct=re.compile(r'^( [a-z]{3} )\$([dD][0-9a-bA-B]|[eE]6)$',re.M)
    def private(m):
        return m[1]+'$%04x'%(0x7400+int(m[2],16)-0xd0)
    kernel,n=direct.subn(private,kernel)
    assert 30<=n<=42,n
    assert not re.search(r'^ [a-z]{3} \(?\$(?:d[0-9a-b]|e6)\b',kernel,re.M|re.I)
    assert kernel.count('jsr ScReadE4X')==1 and 'ScP88F1:\n ldx #$00' in kernel
    start=entries.index('ScBorrow:\n')
    end=entries.index('ScHostReturn:\n')
    old=entries[start:end]
    assert old.count('$d0,x')==4 and old.count('$7400,x')==2
    new=old.replace('$d0,x','$dc,x').replace('$7400,x','$740c,x').replace('ldx #22','ldx #9').replace('cpx #23','cpx #10')
    assert 'ldx #9' in new and 'cpx #10' in new
    if compact:
        # $e0/1 and $e3 are unused. Keep $e2 in its private slot. Pack
        # the last pair directly after $df for one six-byte save loop.
        assert not re.search(r'^ [a-z]{3} \(?\$e[013]\b',kernel,re.M|re.I)
        assert kernel.count(' lda $e2\n')==1 and kernel.count(' adc #$e4\n')==1
        kernel=kernel.replace(' lda $e2\n',' lda $7412\n').replace(' adc #$e4\n',' adc #$e0\n')
        kernel=re.sub(r'^( [a-z]{3} )\$e([45])$',lambda m:m[1]+'$e'+str(int(m[2])-4),kernel,flags=re.M)
        assert not re.search(r'^ [a-z]{3} \(?\$e[23456]\b',kernel,re.M|re.I)
        new=new.replace('ldx #9','ldx #5').replace('cpx #10','cpx #6')
    entries=entries[:start]+new+entries[end:]
    a=Core.assemble(kernel+entry+entries)
    gap=s['ScNativeInitTrack']-a['symbols']['ScNativeInitTrack']
    assert gap>=0,(n,gap)
    source=kernel+' nop\n'*gap+entry+entries
    assembled=Core.assemble(source)
    for key in ('ScNativeInitTrack','ScNativePlay','ScBorrow','ScSave','ScHostReturn','ScBlockBank','ScBlockLo','ScBlockHi'):
        assert s[key]==assembled['symbols'][key],key
    data=assembled['images']['SC_CORE']
    old=p['images']['SC_CORE']
    assert len(old)==len(data)
    for k in ('ScBlockBank','ScBlockLo','ScBlockHi'):
        at=s[k]-Core.START
        assert data[at:at+72]==old[at:at+72]
    pieces=tuple(dict(r,data=data)if r['role']=='Scrooge C49 core'else r for r in p['fragments'])
    assert sum(r['role']=='Scrooge C49 core' for r in pieces)==1
    q=dict(p,source=source,assembly=source,sources=dict(core=source),fragments=pieces,
           images=assembled['images'],instructions=[dict(r,bank=49)for r in assembled['instructions']],
           symbols=dict(s,**assembled['symbols']),private_sites=n,gap=gap)
    if 'observer_points' in p:
        q['observer_points']=[dict(row,PC=q['symbols'][label])for row,label in
                zip(p['observer_points'],('ScFastSweep1','ScFastSweep5','ScFastEnable'),strict=True)]
        for row in q['observer_points']:
            i=row['PC']-Core.START
            assert data[i:i+3]==bytes((0x8d,row['register']&255,row['register']>>8))
    return q


@lru_cache(None)
def program():
    return revise(Core.program())


if __name__=='__main__':
    p=program()
    print('Private sites',p['private_sites'],'spare',p['gap'],H(p['images']['SC_CORE']))
