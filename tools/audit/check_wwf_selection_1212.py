"""Exhaust the WWF selector and all actor/request/latch combinations.

Run the actual selector bytes. An independent model supplies only the three
driver returns. The real driver, SFX, IRQ and controller checks are separate.
"""
from collections import Counter
from pathlib import Path
import json
from verify_native_relocation import NesMPU
import compose_wwf_continuous_1212 as C

H=C.H
OUT=C.ROOT/'build/wwf-select-1212/receipt.json'


def main():
    raw=C.parent()
    image=C.compose(raw)
    assert C.inverse(image)==raw
    journal=C.Packet.plan(raw,C.program()['rows'])
    cursor=0
    spans=[]
    for r in journal:
        at=r['offset'];stop=at+len(r['after'])
        assert at>=cursor and image[cursor:at]==raw[cursor:at]
        assert raw[at:stop]==r['before'] and image[at:stop]==r['after']
        spans.append(dict(file=[at,stop],role=r['role'],before=H(r['before']),after=H(r['after'])))
        cursor=stop
    assert image[cursor:]==raw[cursor:]
    assert [z['file'][1]-z['file'][0]for z in spans]==[96,32,6,71]
    mem=[0]*65536
    mem[0xa000:0xc000]=image[C.DATA:C.DATA+8192]
    assert bytes(mem[0xa7ac:0xa7b2])==bytes(C.THEMES)
    symbols=C.program()['symbols']
    original=bytes(mem[0xa000:0xbfa7])
    s=0xbfa7
    cpu=NesMPU(memory=mem,pc=0xbfb1)
    costs=Counter()
    calls=Counter()
    cases=0
    high=0
    for i,tracks in enumerate(C.TRACKS):
        assert len(set(tracks))==5
        for current in (0,*tracks):
            for queue in range(256):
                for kind in ('active','stopped','paused'):
                    if not current and kind=='active':continue
                    entry=queue&31
                    # Normally exactly one bit is set. A malformed combined
                    # queue deterministically uses its highest area bit.
                    expected=tracks[entry.bit_length()-1] if entry else current or tracks[0]
                    pause=kind=='paused'
                    expected_calls=[]
                    if not pause:
                        if not current:expected_calls.append(0xa000)
                        if kind=='stopped' or current!=expected:expected_calls.append(0xa01b)
                        expected_calls.append(0xa2e1)
                    cpu.pc,cpu.sp,cpu.p=0xbfb1,0xd7,0x24
                    cpu.a,cpu.x,cpu.y=0xa1,0x99,0xf1
                    mem[0x101],mem[0x102]=queue,(queue*19+7)&255
                    mem[0x777]=(queue&0xfe)|pause
                    mem[0xc02b]=i
                    mem[0xbffd]=queue
                    mem[s:s+4]=[current,8*(current+1)if current else 0,0,bool(current)]
                    for ch in range(4):
                        mem[0xc500+4*ch]=int(ch==(queue&3)and kind=='active')
                    seen=[];before=cpu.processorCycles
                    for _ in range(125):
                        if cpu.pc==0xde78:break
                        if cpu.pc in (0xa000,0xa01b,0xa2e1):
                            seen.append(cpu.pc)
                            if cpu.pc==0xa01b:
                                assert mem[s]==mem[s+1]==expected
                                mem[s+1]=8*(expected+1)
                            cpu.pc=cpu.stPopWord()+1
                            continue
                        assert 0xa077<=cpu.pc<0xa097 or 0xbfb1<=cpu.pc<0xbff8
                        cpu.step()
                    else:raise AssertionError(('Bound',i,current,queue,kind))
                    assert seen==expected_calls,(i,current,queue,kind,seen,expected_calls)
                    assert mem[s]==(current if pause else expected)
                    assert mem[0xc02b]==i and mem[0x101]==queue and mem[0x102]==(queue*19+7)&255
                    assert cpu.sp==0xd7 and mem[0x5116]==mem[0x7da1]==3
                    calls.update(seen)
                    cost=cpu.processorCycles-before
                    if queue==0 and kind=='active':costs[cost]+=1
                    high=max(cost,high);cases+=1
    assert bytes(mem[0xa000:0xbfa7])==original and cases==6*256*17
    q=dict(passed=True,cases=cases,source_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
           spans=spans,changed_bytes=sum(a!=b for a,b in zip(raw,image)),
           all_other_bytes_unchanged=True,all_256_requests=True,actors=6,area_count=5,
           identity_and_stack_preserved=True,driver_call_counts=calls,peak_adapter_cycles=high,
           active_no_queue_cycles=costs,tracks=dict(zip(C.NAMES,C.TRACKS)),
           scope='Actual 6502 adapter and simulated calls to the three driver APIs. No driver or IRQ timing claim.',
           bindings={Path(k).name:H(Path(k).read_bytes()) for k in (__file__,C.__file__,C.First.__file__,C.Packet.__file__)})
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print(q['candidate_SHA256'],cases,costs,high)


if __name__=='__main__':main()
