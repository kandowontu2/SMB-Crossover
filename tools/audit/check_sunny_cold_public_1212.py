"""Minimal cold context and five-byte public ZP loan, without a host grant."""
from pathlib import Path
import json
import component_sunny_native_1212 as Native

ROOT,H=Native.ROOT,Native.H
OUT=ROOT/'build/sunny-cold-public-1212/receipt.json'
IMAGE=0x74fa
REGS=0x74fd
TARGET=0x7501


def component():
    p=Native.component();text=f'''
.segment "SY_PUBLIC"
SyPublic:
php
sta ${REGS:04x}
stx ${REGS+1:04x}
sty ${REGS+2:04x}
pla
sta ${REGS+3:04x}
'''
    for at in range(0xde,0xe3):text+='lda $%02x\npha\n'%at
    for i in range(3):text+='lda $%04x\nsta $%02x\n'%(IMAGE+i,0xde+i)
    restore=f'''lda ${REGS+3:04x}
pha
ldx ${REGS+1:04x}
ldy ${REGS+2:04x}
lda ${REGS:04x}
plp
'''
    text+=restore+f'''jsr SyCall
php
sta ${REGS:04x}
stx ${REGS+1:04x}
sty ${REGS+2:04x}
pla
sta ${REGS+3:04x}
'''
    for i in range(3):text+='lda $%02x\nsta $%04x\n'%(0xde+i,IMAGE+i)
    for at in range(0xe2,0xdd,-1):text+='pla\nsta $%02x\n'%at
    text+=restore+f'''rts
SyCall:
jmp (${TARGET:04x})
'''
    a=Native.Mixer.Joint.Kirby.V1.assemble(text,{'SY_PUBLIC':(0xd780,0xc0)})
    return dict(p,images=dict(p['images'],**a['images']),slots=dict(p['slots'],SY_PUBLIC=(0xd780,0xc0)),
        public=a['symbols']['SyPublic'],loan_source=text)


def project(m):
    result=[]
    for at in(*range(0x100,0x1c8),*range(0x300,0x31f),*Native.ZP,*Native.SCRATCH):
        result.append(m[IMAGE+list(Native.ZP).index(at)]if at in Native.ZP else m[Native.private(at)])
    return bytes(result)


def finite(p,raw):
    p=dict(p,images=dict(p['images'],SY_IDENTITY=b'\x60'),slots=dict(p['slots'],SY_IDENTITY=(0xd900,1)))
    count=0
    for sp in(0x9f,0xdf,0xfd):
        for flags in range(256):
            for regs in((0,0,0),(255,128,254),(95,71,109),(128,255,0)):
                m=Native.Memory(raw,p,12)
                caller=bytes((flags*17+i*29+sp)&255 for i in range(5))
                canonical=bytes((flags*13+i*7)&255 for i in range(3))
                for i,v in enumerate(caller):list.__setitem__(m,0xde+i,v)
                for i,v in enumerate(canonical):list.__setitem__(m,IMAGE+i,v)
                list.__setitem__(m,TARGET,0);list.__setitem__(m,TARGET+1,0xd9)
                for at in range(0x100,0x200):list.__setitem__(m,at,(at*7+flags)&255)
                live=bytes(m[0x101+sp:0x200]);smc=bytes(m[0x15a:0x17b])
                c=Native.NesMPU(memory=m,pc=p['public']);c.a,c.x,c.y=regs;c.p=flags;c.sp=sp;c.stPushWord(0x5afe)
                for _ in range(500):
                    if c.pc==0x5aff:break
                    c.step()
                else:raise AssertionError('Public identity call bound')
                assert(c.a,c.x,c.y,c.p&0xcf,c.sp)==(*regs,flags&0xcf,sp)
                assert bytes(m[0xde+i]for i in range(5))==caller and bytes(m[IMAGE:IMAGE+3])==canonical
                assert bytes(m[0x101+sp:0x200])==live and bytes(m[0x15a:0x17b])==smc
                count+=1
    return dict(passed=True,cases=count,all256P=True,entry_stack_pointers=[0x9f,0xdf,0xfd],
        live_stack_and_five_SMC_bytes_literal=True,identity_source_AXYP_SP_and_five_ZP_exact=True)


def main():
    p=component();raw,*_=Native.inputs();rows=[]
    q=dict(passed=False,source_only=True,host=False,Mesen=False,ROM_files=0,rows=rows,
        canonical_ZP_image=[IMAGE,IMAGE+3],temporary_registers=[REGS,REGS+4],indirect_target=[TARGET,TARGET+2])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        q['finite_public']=finite(p,raw)
        for cue,(bank,index)in enumerate(zip(Native.Source.CUE_BANKS,Native.Source.CUE_INDICES)):
            old=Native.Original(raw);old.regs[6]=bank;old.regs[7]=61;old._map_all()
            new=Native.Memory(raw,p,bank)
            # No native snapshot: both private source states start entirely zero.
            assert Native.projection(old)==Native.projection(new,True)
            previous=(0,0,0,0x24);count=intents=0
            calls=[('Init',0xad17,128,0,128),('PlaySong',0xadad,index,0,0)]+[('Update',0xae69,None,None,None)]*64+[('Stop',0xad6f,None,None,None)]
            for tick,(kind,pc,a,x,y)in enumerate(calls):
                for at,value in((0x2a,bank),(0x40,index),(0x42,bank)):
                    list.__setitem__(old,at,value);list.__setitem__(new,Native.private(at),value)
                target=p['APIs'][kind]
                list.__setitem__(new,TARGET,target&255);list.__setitem__(new,TARGET+1,target>>8)
                caller=bytes((cue*17+tick*3+i*29)&255 for i in range(5))
                for i,v in enumerate(caller):list.__setitem__(new,0xde+i,v)
                regs=(previous[0]if a is None else a,previous[1]if x is None else x,previous[2]if y is None else y,previous[3])
                old.events=[];new.events=[]
                ref=Native.invoke(old,pc,*regs);got=Native.invoke(new,p['public'],*regs)
                previous=(ref.a,ref.x,ref.y,ref.p)
                assert(got.a,got.x,got.y,got.p&0xcf,got.sp)==(ref.a,ref.x,ref.y,ref.p&0xcf,ref.sp)
                assert bytes(new[0xde+i]for i in range(5))==caller
                assert Native.projection(old)==project(new),(cue,tick,kind)
                assert old.events==new.events,(cue,tick,kind,'Ordered source intents')
                count+=1;intents+=len(old.events)
            rows.append(dict(cue=cue,bank=bank,index=index,source_calls=count,ordered_intents=intents));save()
        q.update(passed=True,public_code_bytes=len(p['images']['SY_PUBLIC']),public_code_SHA256=H(p['images']['SY_PUBLIC']),
            source_calls=sum(r['source_calls']for r in rows),cold_zero_state_without_native_snapshot=True,
            five_caller_ZP_preserved=True,canonical_source_state_AXYP_SP_and_ordered_intents_exact=True,
            bindings={str(Path(k).relative_to(ROOT)):H(Path(k).read_bytes())for k in(__file__,Native.__file__)},
            scope='Original zeroed source state, explicit bank/track caller fields,14 tracks,64updates each. Actual five-ZP stack loan and source register/state/APU comparison. No IRQ injection, active original SFX or hardware cadence claim.')
    except BaseException as e:q['failure']=repr(e)[:650];raise
    finally:save();print('Sunny cold public',q.get('passed'),q.get('failure'),flush=True)


if __name__=='__main__':main()
