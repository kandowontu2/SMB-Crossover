"""Native parser-front IRQ/NMI lifetime; original distant branch retained.

Parameter vectors are explicitly source-API fixtures over genuine captured
Main or completed-world SFC frames. Enemy bytes are read from immutable native
bank2, never synthesized code/RAM buffers. No NmiDisable/Main marker is forced.
"""
import argparse
from collections import Counter
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import check_shared_parser_native_funding_1203 as Q
import check_shared_header_pair_1130 as Shared
import check_shared_parser_front_ingress_1203 as Ingress
import check_shared_parser_native_primitives_1203 as Primitive

C,T,J,N,W,B,P=Q.C,Q.T,Q.J,Q.N,Q.W,Q.B,Q.P
ROOT=Q.ROOT
OUT=ROOT/'build/shared-parser-front-1203/receipt.json'
H=Q.H
point=Q.point
regs=Q.regs
peek=Q.peek
NAMES=('MARIO','HULK HOGAN','SONIC')


def images(raw):
    base,proof=C.prototype(raw,parser=False)
    full,_=C.prototype(raw,parser=True)
    at=C.off(2,0xa679);code,_=C.front_program()
    assert full[at:at+91]==code
    trial=bytearray(base);trial[at:at+91]=code;trial=bytes(trial)
    assert trial[C.off(2,0xa6fc):C.off(2,0xa6fe)]==bytes.fromhex('9041')
    assert trial[C.off(2,0xbfdd):C.off(2,0xbfee)]==b'\xea'*17
    assert trial[1048592:]==base[1048592:]
    return base,trial


def bindings():
    result=Q.bindings()
    for path in (__file__,Ingress.__file__,Primitive.__file__,ROOT/'src/level_tiles.s',ROOT/'src/object.s'):
        path=Path(path).resolve();result[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    return result


def flush(key,row,raw):
    base,trial=images(raw);OUT.parent.mkdir(parents=True,exist_ok=True)
    r=json.loads(OUT.read_text()) if OUT.exists() else dict(passed=False,source_CPU_only=True,
        Mesen=False,ROM_files=0,parent_SHA256=H(raw),isolated_funder_SHA256=H(base),
        front_only_SHA256=H(trial),stages={})
    assert (r['parent_SHA256'],r['isolated_funder_SHA256'],r['front_only_SHA256'])==(H(raw),H(base),H(trial))
    r['stages'][key]=row;r['source_SHA256']=bindings()
    OUT.write_text(json.dumps(r,indent=2)+'\n')
    print('PARSER_FRONT_STAGE '+json.dumps(dict(key=key,result=row),separators=(',',':')),flush=True)


class Capture:
    def __init__(self):self.seeds={}
    def run(self,c,stop):
        pending=[]
        for _ in range(2500000):
            if (c.pc,c.sp)==stop:
                for seed in pending:seed.memory.front_Main_stop=stop
                c.memory.joint_last_Main=regs(c);return
            if point(c)==(0x82,0xa5e6) and c.x not in self.seeds:
                seed=Shared.clone(c);self.seeds[c.x]=seed;pending.append(seed)
            c.memory.funding_running_pc=point(c);c.step()
        raise AssertionError(('Actual native parser capture bound',point(c)))


def sources(raw):
    b=W.Symbols.bundle();q=raw[C.off(2,0xa000):C.off(2,0xa000)+8192]
    rows=[]
    for name,s in b['syms'].items():
        if not name.startswith('E_') or 'seg' not in s:continue
        try:at=W.location(b,name)
        except (KeyError,ValueError):continue
        if (at-16)//8192!=2:continue
        addr=W.address(b,name);delta=0
        for _ in range(180):
            byte=q[(addr+delta)&8191]
            if byte==255:break
            size=3 if byte&15==14 else 2
            rec=q[(addr+delta)&8191:((addr+delta)&8191)+size]
            assert len(rec)==size
            rows.append((name,addr+delta,bytes(rec)));delta+=size
    ordinary=next(r for r in rows if r[0]=='E_GroundArea6' and r[2]==bytes.fromhex('6b06'))
    rowe=next(r for r in rows if r[0]=='E_GroundArea6' and r[2]==bytes.fromhex('1ec200'))
    rowf=next(r for r in rows if r[0]=='E_GroundArea6' and r[2]==bytes.fromhex('0f05'))
    wrap=next(r for r in rows if r[2][0]&15==15 and
        q[(r[1]-255)&8191]<128 and q[(r[1]-255)&8191]&63>=2 and
        q[(r[1]-254)&8191]&15!=15)
    # The sixth-slot2E arm is residual in the published enemy records. Keep
    # it as an explicit typed service vector, using contiguous native enemy
    # data bytes even though this is not a published record boundary.
    lows=min(r[1] for r in rows);highs=max(r[1]+len(r[2]) for r in rows)
    residual=next(a for a in range(lows,highs-1)
        if q[a&8191]!=255 and q[a&8191]&15!=14 and q[(a+1)&8191]&63==46)
    return dict(ordinary=ordinary,rowe=rowe,rowf=rowf,wrap=wrap,
                residual=('native_enemy_data_nonrecord_boundary',residual,q[residual&8191:(residual&8191)+2]))


def cases(raw,group):
    s=sources(raw);rows=[]
    if group in ('first','all'):
        rows += [dict(name='first5_'+str(x),x=x,offset=3,record=s['ordinary']) for x in range(5)]
        rows += [dict(name='row0E_sixth',x=5,offset=0,record=s['rowe']),
                 dict(name='sixth2E',x=5,offset=0,record=s['residual']),
                 dict(name='sixth_reject',x=5,offset=3,record=s['ordinary'])]
    if group in ('rowf','all'):
        rows += [dict(name='row0F_'+str(i),x=0,offset=i,record=s['wrap'] if i==255 else s['rowf'])
                 for i in (0,1,254,255)]
    return rows


def typed(seed,case,code):
    c=Shared.clone(seed,code);m=c.memory
    name,record_addr,data=case['record'];offset=case['offset']
    pointer=(record_addr-offset)&65535
    fields=dict(EnemyDataOffset=offset,EnemyObjectPageSel=0,EnemyObjectPageLoc=2,
                ObjectOffset=case['x'],LoopCommand=0,EnemyFrenzyQueue=0)
    N.put(m,**fields)
    ptr=W.address(m.bundle,'EnemyData');m[ptr]=pointer&255;m[ptr+1]=pointer>>8
    c.x=case['x']
    assert point(c)==(0x82,0xa5e6)
    assert m[pointer+offset]==data[0]
    return c


def api_seed(memory):
    m=N.fork(memory)
    assert N.get(m,'NmiDisable')==0
    m[0x16a]=0;m[0x16c:0x16e]=(0xa5e6).to_bytes(2,'little')
    c=N.NesMPU(memory=m,pc=0x15a)
    c.a,c.x,c.y,c.p,c.sp=0x82,0,0,0x31,224;c.stPushWord(0x5aff)
    for _ in range(100):
        if point(c)==(0x82,0xa5e6):return c
        c.step()
    raise AssertionError('Canonical source parser SFC entry bound')


def callback_stop(seed):
    s=seed.sp;m=seed.memory
    assert peek(m,0x101+s,0x103+s)==bytes.fromhex('6d01')
    return (list.__getitem__(m,0x104+s)|(list.__getitem__(m,0x105+s)<<8))+1,s+5


def path(seed,code,capture=False):
    c=Shared.clone(seed,code);stop=callback_stop(seed);cuts={};iteration=0
    for _ in range(200000):
        if (c.pc,c.sp)==stop:return c,cuts,stop
        if point(c)==(0x82,0xa679):iteration+=1
        if capture and point(c)[0]==0x82 and 0xa679<=c.pc<0xa6d4:
            key=(iteration,c.pc,c.p&5)
            if key not in cuts:cuts[key]=Shared.clone(c)
        c.memory.funding_running_pc=point(c);c.step()
    raise AssertionError(('Typed native parser callback bound',point(c),c.sp,stop))


def reference(seed,code,key,new_to_old):
    iteration,pc,status=key
    if new_to_old:
        want=0xa68d if pc==0xa690 else 0xa690 if pc==0xa691 else pc-1 if 0xa692<=pc<=0xa6c8 else {
            0xa6c9:0xa6c8,0xa6ca:0xa6cb,0xa6cd:0xa6ce}.get(pc,pc)
    else:
        want=0xa690 if pc==0xa68d else 0xa691 if pc==0xa690 else pc+1 if 0xa691<=pc<=0xa6c7 else {
            0xa6c8:0xa6c9,0xa6cb:0xa6ca}.get(pc,pc)
    c=Shared.clone(seed,code);step=0
    for _ in range(200000):
        if point(c)==(0x82,0xa679):step+=1
        if point(c)==(0x82,want) and step==iteration:return c
        c.step()
    raise AssertionError(('Missing parser logical cut',key,hex(want),step,point(c)))


def interrupt(c,kind):
    m=c.memory;typ=type(m);get=typ.__getitem__;put=typ.__setitem__
    reads=[];writes=[]
    before=regs(c);resume=c.pc,c.sp
    live=peek(m,0x101+c.sp,0x200);smc=peek(m,0x15a,0x17b)
    def address(key):return isinstance(key,int) and 0<=key<0x2000 and key&0x7ff==0x73c
    def read(q,key):
        if q is m and address(key):reads.append((getattr(m,'funding_running_pc',None),key))
        return get(q,key)
    def write(q,key,value):
        if q is m and address(key):writes.append((getattr(m,'funding_running_pc',None),key,value))
        return put(q,key,value)
    with patch.object(typ,'__getitem__',read),patch.object(typ,'__setitem__',write):
        getattr(c,kind)();Q.run(c,resume,1000000)
    arch=lambda r:r[:3]+(r[3]&0xef,)+r[4:]
    assert arch(before)==arch(regs(c)),(kind,'RTI AXYP/SP/PC',before,regs(c))
    assert live==peek(m,0x101+c.sp,0x200),(kind,'own interrupted liveframe')
    assert smc==peek(m,0x15a,0x17b),(kind,'all33 transport SMCs restored')
    assert not reads and not writes,('ISR observed foreground parser offset',kind,reads,writes)
    return dict(reads=0,writes=0)


def continuation(pair,seed,domain,label):
    with Q.dead_watch(pair,label) as history:
        if domain=='busy':
            for c in pair:Q.run(c,seed.memory.front_Main_stop)
            Q.equal(*pair,(label,'current complete Main'))
        for c in pair:
            J.clear(c.memory);B.main_step(c.memory,0,Q.Recorder())
            c.a,c.x,c.y,c.p,c.sp,c.pc=c.memory.joint_last_Main
        Q.equal(*pair,(label,'next genuine normal NMI/Main'))
    return history


def qualify(raw,name='MARIO',group='rowf',domain='busy'):
    base,trial=images(raw);rows=[]
    with T.context():
        m=P.start(base,name);capture=Capture();B.main_step(m,0,capture)
        assert set(capture.seeds)==set(range(6)),(name,'six genuine native parser calls',list(capture.seeds))
        for case in cases(raw,group):
            seed=capture.seeds[case['x']] if domain=='busy' else api_seed(m)
            expected=255 if domain=='busy' else 0
            assert N.get(seed.memory,'NmiDisable')==expected
            oldseed=typed(seed,case,base);newseed=typed(seed,case,trial)
            old,oldcuts,stop=path(oldseed,base,True)
            new,newcuts,_=path(newseed,trial,True)
            Q.equal(old,new,(name,case['name'],domain,'complete native parser callback'))
            plain=continuation([old,new],seed,domain,(name,case['name'],domain,'plain'))
            pairs=[('new',key,reference(oldseed,base,key,True),cut) for key,cut in newcuts.items()]
            for key,cut in oldcuts.items():
                if cut.pc in (0xa68d,0xa6c8,0xa6cb):
                    pairs.append(('old_changed',key,cut,reference(newseed,trial,key,False)))
            count=Counter();changedvalues=[];histories=set(plain['tracked'])
            for origin,key,left,right in pairs:
                for kind in ('irq','nmi'):
                    if kind=='irq' and (left.p|right.p)&4:count['masked_irq']+=1;continue
                    a,z=Shared.clone(left,base),Shared.clone(right,trial)
                    for c in (a,z):
                        J.clear(c.memory);interrupt(c,kind);Q.run(c,stop)
                    Q.equal(a,z,(name,case['name'],domain,origin,key,kind))
                    history=continuation([a,z],seed,domain,(name,case['name'],domain,key,kind))
                    histories.update(history['tracked']);count[kind]+=1
                lo=list.__getitem__(left.memory,0x73c);hi=list.__getitem__(right.memory,0x73c)
                if lo!=hi:changedvalues.append(dict(origin=origin,cut=key,old=lo,new=hi))
            row=dict(passed=True,name=name,case=case['name'],domain=domain,
                source_record=dict(name=case['record'][0],native82_address=case['record'][1],bytes=case['record'][2].hex()),
                source_API_parameter_vector_not_natural_stage=True,offset=case['offset'],input_X=case['x'],
                real_NmiDisable=expected,cut_pairs=len(pairs),vectors=dict(count),
                intermediate_offset_differences=changedvalues,
                ISR_073C_and_internal_RAM_mirror_reads=0,ISR_073C_writes=0,
                native0100_017A_all_SMC_liveframe_full_WRAM_all_ordered_IO_exact=True,
                callback_current_Main_next_normal_NMI_Main=True,dead_history=sorted(histories),
                read_before_overwrite=0,blanket_masks=0)
            rows.append(row);flush(name+'_'+domain+'_'+case['name'],row,raw)
    return dict(passed=True,name=name,domain=domain,group=group,rows=rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--name',default='MARIO');ap.add_argument('--group',choices=('first','rowf','all'),default='rowf')
    ap.add_argument('--domain',choices=('busy','normal'),default='busy');args=ap.parse_args()
    ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    result=qualify(T.ROM.read_bytes(),args.name,args.group,args.domain)
    print('PARSER_FRONT_RESULT '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
