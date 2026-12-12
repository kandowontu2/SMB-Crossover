"""Bound the A63 scheduler entry and the cloud flag used by its area decision."""
import json
from pathlib import Path
from unittest.mock import patch

import check_rogue_sky_gate_1212 as Gate

C,T,F=Gate.C,Gate.T,Gate.F
OUT=C.ROOT/'build/rogue-audio-entries-1212/receipt.json'
E=(43,109,110,119,120,125,127)
A=C.Old
LO,HI=A.START,A.END


def check_rom(image,syms):
    prg=memoryview(image)[16:16+128*8192]
    assert len(prg)==128*8192
    fixed=[bank for bank in range(128) if prg[bank*8192+8186:(bank+1)*8192]==prg[-6:]]
    assert tuple(fixed)==E
    bounds=lambda bank:0xa000 if bank==63 else 0xe000
    entrances=[]
    context=[]
    for bank in (63,*E):
        for i in range(bank*8192,(bank+1)*8192-2):
            pc=bounds(bank)+i%8192
            if prg[i] not in (0x20,0x4c):continue
            dest=prg[i+1]|(prg[i+2]<<8)
            if not LO<=dest<HI:continue
            if bank==63 and LO<=pc<HI:
                if dest==syms['CommitContext']:
                    assert prg[i]==0x20
                    context.append(pc)
                continue
            entrances.append((bank,pc,prg[i],dest))
    assert entrances==[(bank,0xfe38,0x4c,LO) for bank in E],entrances
    assert len(context)==1 and context[0]==syms['Stable']
    # Direct absolute stores anywhere in PRG. The only one sets the flag
    # immediately after comparing the rotated header's two high bits with 3.
    cloud=C.program()['cloud']
    assert cloud==0x746
    stores=[i for i in range(len(prg)-2) if prg[i] in (0x8c,0x8d,0x8e) and prg[i+1]==70 and prg[i+2]==7]
    assert stores==[2*8192+0x7c]
    at=stores[0]
    assert bytes(prg[at-9:at+5])==bytes.fromhex('c0182a2a2ac903d0058d4607a900')
    return dict(scheduler_entries=entrances,private_context_call=context[0],
                header_store_bank=2,header_store_offset=124,header_value=3)


def observe(seed,syms):
    T.clear(seed)
    T.N.put(seed,NmiDisable=0)
    cpu=F.CurrentCPU(memory=seed,pc=0x5b00)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=0xa7,23,61,0x31,224
    before=T.regs(cpu)
    cpu.nmi()
    first=previous=None
    context=[]
    inside=0
    for _ in range(500000):
        if (cpu.pc,cpu.sp)==(0x5b00,224):break
        tag,pc=T.point(cpu)
        if tag==0xbf and LO<=pc<HI:
            if not inside:first=previous
            inside+=1
            if pc==syms['CommitContext']:
                context.append(previous)
                assert previous==(0xbf,syms['Stable'])
        previous=(tag,pc)
        cpu.step()
    else:raise AssertionError('NMI did not return')
    assert T.regs(cpu)==before and inside and first[0]&127 in E and first[1]==0xfe38,(first,inside)
    return dict(fixed_caller=list(first),context_callers=context,gate_instructions=inside)


def qualify(image,syms):
    result=check_rom(image,syms)
    cases=result['NMI']={}
    with T.context(),patch.object(T.N,'NesMPU',F.CurrentCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentCPU):
        for name in ('ROGUE DAWN','SAMUS ARAN','MINI MARIO','FF FIGHTER'):
            seed=T.Q.P.start(image,name)
            for kind in (('ground','cloud','pause','busy','cold','cold-busy') if name=='ROGUE DAWN' else ('normal',)):
                m=T.N.fork(seed)
                if kind=='cloud':T.N.put(m,CloudTypeOverride=3,WorldNumber=7,AreaType=1,AreaMusicQueue=16)
                if kind=='pause':T.N.put(m,GamePauseStatus=1)
                if 'busy' in kind:list.__setitem__(m,0x5fff,1)
                if 'cold' in kind:T.N.put(m,GuestAudioCharacter=0xff)
                case=cases[name+' '+kind]=observe(m,syms)
                assert len(case['context_callers'])==int(name=='ROGUE DAWN' and 'busy' not in kind)
    return result


def main():
    raw=C.ROM.read_bytes()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    q=dict(passed=False,parent_SHA256=C.PARENT,candidate_SHA256=C.H(image),
           scope='Direct entries in A63 and fixed E vector banks, absolute cloud writes and nine reached NMI paths per ROM. Does not claim arbitrary indirect calls or arbitrary RAM inputs.',
           bindings={str(Path(p).resolve()):C.H(Path(p).read_bytes()) for p in
                     (__file__,C.__file__,A.__file__,A.SOURCE,C.ROOT/'src/level_tiles.s',F.__file__,Gate.__file__)})
    try:
        for key,code,symbols in [('current',raw,'old_symbols'),('trial',image,'symbols')]:
            q[key]=qualify(code,C.program()[symbols])
            print('ENTRY',key,q[key]['private_context_call'],len(q[key]['NMI']),flush=True)
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:480]
        raise
    finally:
        OUT.parent.mkdir(exist_ok=True,parents=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('AUDIO_ENTRY',q['passed'],C.H(OUT.read_bytes()),flush=True)


if __name__=='__main__':
    main()
