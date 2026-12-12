"""TMNT data and player only. Exact in-memory layout over the WWF parent.
Keep virtual pointers in the source driver's state. Relocate just the effective
operand on a read. No new score format, event truncation or instruction emulation.
"""
from functools import lru_cache
import json
from pathlib import Path

import study_tmnt_player_1212 as Pilot
import check_tmnt_kirby_holes_1212 as K
import run_wwf_continuous_1212 as Parent

M,H,ROOT=Pilot.M,Pilot.H,Pilot.ROOT
off=M.Joint.off
PARENT=Parent.PIN
LOW,A,C,E=104,107,50,110
TAGS=(LOW+128,A+128)
FULL=ROOT/'docs/qa/tmnt-full-space-1212.json'
DW=ROOT/'docs/qa/dw-space-1212.json'
EVENTS=ROOT/'docs/qa/tmnt-e110-current-1212.json'
HOLES=ROOT/'docs/qa/tmnt-kirby-holes-1212.json'
SLOTS={'TN_TAIL':(0xc000,280),'TN_MAP':(0xccb0,68),'TN_CORE':(0xcf20,2930),'TN_HELPERS':(0xda92,1256)}


def translate(at):
    assert 0x8000<=at<0xc200
    page=at>>8
    # 104:$8000 and 107:$a000 are the two replacement windows.
    # Shift the $a0..a9 score pages below $a000. Keep $9a..9f and
    # $aa..bf literal. The two small tables below $8f fit in the gaps.
    if page==0x89:return at+0x900
    if page==0x8d:return at+0x800
    if 0x8f<=page<=0x93:return at+0x600
    if 0xa0<=page<=0xa9:return at-0x1500
    return at


@lru_cache(None)
def plan():
    q=json.loads(FULL.read_bytes())
    assert H(FULL.read_bytes())=='db1b0b94b9200d905e90d66d6fee63a1d1d5bfc0644f241212d2a78e6be4dd07'
    assert q['passed'] and q['roles']==M.Roles.ROLES and q['native_parser_cases']==19654
    source={v for a,z in q['exact_conditional_virtual_ranges'] for v in range(a,z)}
    actual={translate(v):v for v in source}
    assert len(actual)==len(source)==7229
    assert all(a<0xc118 and (a>=0xc000 or K.proposed(LOW if a<0xa000 else A,a))for a in actual)
    assert all(translate(a)==a for a in range(0xc000,0xc118))
    return source,actual


def reader(p,body):
    # Save/restore N/V/C as necessary. ORA #0 sets N/Z from the result.
    # Add Y before the lookup so that even the $9fff/$a000 and $a9ff/$aa00
    # crossings use the destination page. The existing caller saves $03/$04.
    for ptr in p['pointers']:
        label=f'TnRead{ptr:02X}:'
        first=body.index(label)
        limit=body.index('\n rts\n',body.index(f'TnHead{ptr:02X}:',first))+5
        z=M.ZP[ptr]
        text=f'''{label}
 php
 tya
 clc
 adc ${z:02x}
 sta $03
 lda ${z+1:02x}
 adc #0
 jmp TnReadEffective'''
        body=body[:first]+text+body[limit:]
    a=body.index('TnReadEffective:')
    z=body.index('TnNativePoll:',a)
    body=body[:a]+'''TnReadEffective:
 sty $74bc
 tay
 lda TnPageBias-$80,y
 sta $04
 ldy #0
 lda ($03),y
 ldy $74bc
 plp
 ora #0
 rts
'''+body[z:]
    body=body[:body.index('TnOriginalHead:')]+'.segment "TN_MAP"\nTnPageBias:\n .byte '+','.join(
        str(translate(i*256)>>8)for i in range(0x80,0xc2))+'\n'+body[body.index('.segment "TN_TAIL"'):]
    # The immediate operands in the original code still construct virtual
    # pointers. Only direct data operands are fixed up, never flow targets.
    fixed=[]
    for pc,row in p['code'].items():
        at=row['value']
        if row['mode']not in('abs','abx','aby') or at<0x8000 or row['name']in('JMP','JSR'):continue
        assert row['name']not in ('STA','STX','STY')
        suffix={'abs':'','abx':',x','aby':',y'}[row['mode']]
        line=f' {row["name"].lower()} ${at:04x}{suffix} ; source{pc:04X}'
        body=M.one(body,line,line.replace(f'${at:04x}',f'${translate(at):04x}'))
        fixed.append((pc,at,translate(at)))
    assert len(fixed)==24
    return body,fixed


@lru_cache(None)
def program():
    raw=Parent.C.compose(Parent.C.parent())
    assert H(raw)==PARENT
    proof=json.loads(HOLES.read_bytes())
    assert proof['passed'] and proof['ROM_SHA256']==PARENT and proof['play_calls']==35970
    study=json.loads(DW.read_bytes())
    assert study['passed'] and study['current_SHA256']==PARENT
    source,actual=plan()
    base=M.program(TAGS)
    body,fixed=reader(base,base['source'])
    def assemble(text):
        return M.T.assemble(M.Joint.declarations(base['fields'])+text,SLOTS)
    # Keep the init/play ABI stable for the separate host. Leave excess
    # helper capacity at the front of the API rather than shifting callers.
    p=assemble(body)
    diff=0xddc5-p['symbols']['TnNativeInit']
    assert 0<=diff<128,diff
    if diff:
        body=M.one(body,'TnNativeInit:', ' .byte '+','.join('$ea'for _ in range(diff))+'\nTnNativeInit:')
        p=assemble(body)
    poll_gap=0xdf57-p['symbols']['TnNativePoll']
    assert 0<=poll_gap<=16
    if poll_gap:
        body=M.one(body,'TnNativePoll:', ' .byte '+','.join('$ea'for _ in range(poll_gap))+'\nTnNativePoll:')
        p=assemble(body)
    apis={k:p['symbols']['TnNative'+k]for k in ('Init','Play','Poll')}
    assert apis==dict(Init=0xddc5,Play=0xde80,Poll=0xdf57)
    records=[]
    def add(b,pc,value,role):
        at=off(b,pc)
        assert len(value) and (pc&8191)+len(value)<=8192
        records.append(dict(bank=b,PC=pc,offset=at,before=raw[at:at+len(value)],after=bytes(value),role=role))
    for k,(pc,cap)in SLOTS.items():
        v=p['images'][k]
        assert len(v)<=cap,(k,len(v))
        assert any(r['bank']==C and r['C'][0]<=pc and pc+len(v)<=r['C'][1] for r in study['candidate_spans'])
        add(C,pc,v,k)
    data=M.T.original()[2]
    add(LOW,0x8000,base['fixed_irq'],'Existing IRQ entry')
    for lo,hi in M.T.ranges({a for a in actual if a<0xc000}):
        assert hi<=0xa000 or lo>=0xa000
        add(LOW if lo<0xa000 else A,lo,bytes(data[actual[at]-0x8000]for at in range(lo,hi)),'Score')
    e=json.loads(EVENTS.read_bytes())
    sample=data[0x4040:0x40c1]
    assert H(sample)==e['sample_SHA256'] and H(raw[off(E,0xe000):off(E,0xe000)+8192])==e['live_E110_SHA256']
    add(E,0xfcc0,sample,'DMC')
    records.sort(key=lambda r:r['offset'])
    for left,right in zip(records,records[1:]):
        assert left['offset']+len(left['before'])<=right['offset']
    image=apply(raw,records)
    assert apply(image,records,True)==raw
    low,high,view=(image[off(b,0x8000):off(b,0x8000)+8192]for b in (LOW,A,C))
    assert low[:68]==base['fixed_irq']
    linear=low+high+view
    assert all(linear[translate(v)-0x8000]==data[v-0x8000]for v in source)
    assert image[off(E,0xfcc0):off(E,0xfcc0)+129]==sample
    return dict({**base,**p},APIs=apis,source=body,raw_images=(low,high),view=view,fixed=fixed,records=tuple(records),
                old=raw,packed=image,gap=diff)


def apply(raw,records,reverse=False):
    out=bytearray(raw)
    for r in records:
        x,y=r['before'],r['after']
        if reverse:x,y=y,x
        a=r['offset']
        assert len(x)==len(y) and raw[a:a+len(x)]==x
        out[a:a+len(x)]=y
    assert len(out)==len(raw)==2097168 and out[:16]==raw[:16] and out[1048592:]==raw[1048592:]
    return bytes(out)


if __name__=='__main__':
    p=program()
    print(p['APIs'],p['gap'],len(p['records']),H(p['packed']))
