"""Adapt the current shared host without replaying the historical allocator."""
from functools import lru_cache
from pathlib import Path
import json
import re
from unittest.mock import patch
import compose_tmnt_joint_1212 as Current
import optimize_ryu_readers_1212 as Native

ROOT,H,off,Joint=Current.ROOT,Current.H,Current.off,Current.Host.Joint
PARENT='0ccae9e2db61ea462ff40cb7136fb21a31d7d830ce50cf797d3374e3b6f9b144'
OUT=ROOT/'build/ryu-host-current-1212/receipt.json'
OWNER=0xf9
one=Current.Host.one
SLOTS=Current.Host.SLOTS


@lru_cache(None)
def program():
    # A102 source is independent of the installed image and packed scores.
    base=Current.Fast.program()
    ry=Native.component()
    s=dict(base['symbols'],**{k:v for k,v in ry['symbols'].items()if k.startswith('Ry')or k=='JRyCoreReturn'})
    # The native component publishes the same source ABI as the preceding
    # original-driver experiment. This adapter has no allocator.
    s.update(RyOwner=OWNER)
    s.update(RyBridge=0xfd52,RyMuxBridge=0xfd66,RyCurrentWrapper=0xcf14,RyStatusReturn=0xfc81)
    source=base['sources']['a']
    source=one(source,'JPaType:\ncmp #19','JPaType:\ncmp #10\nbeq JRyType\ncmp #19')
    source=one(source,'.segment "JPRE"','JRyType:\nlda #RyOwner\nrts\n.segment "JPRE"')
    source=one(source,'JInitSmb3:\ncmp #19','JInitSmb3:\ncmp #10\nbne JRyOtherInit\njmp JRyInit\nJRyOtherInit:\ncmp #19')
    source=one(source,'JPaOriginalE:\ncmp #19','JPaOriginalE:\ncmp #10\nbeq JRyCommitE\ncmp #19')
    source=one(source,'lda #TnETag\nbne JPaCommitBank','JRyCommitE:\nlda #TnETag\nbne JPaCommitBank')
    source=one(source,'JPaCheck:\ncmp #19','JPaCheck:\ncmp #10\nbeq JRyPre\ncmp #19')
    source=one(source,'JTnInit:\n','JRyPre:\njmp JPre\nJRyInit:\nlda #6\nsta JMode\njsr RyBridge\njmp JInitDone\nJTnInit:\n')
    source=one(source,'JPaMenuOther:\ncmp #19','JPaMenuOther:\ncmp #10\nbeq JRyMenu\ncmp #19')
    source=one(source,'JPaPlayChoice:\ncmp #19','JPaPlayChoice:\ncmp #10\nbeq JRyPlay\ncmp #19')
    # Raw10 takes JStatus's existing low-family branch, alongside Pit/duck.
    # Its discriminator belongs there rather than in the high-family tail.
    source=one(source,'JPaPlayChoice:\ncmp #10\nbeq JRyPlay\n','JPaPlayChoice:\n')
    source=one(source,'JDwPlay:\njmp JPiOrDw','JDwPlay:\ncmp #10\nbeq JRyPlay\njmp JPiOrDw')
    source+='\nJRyMenu:\nlda #RyOwner\nbne JMenuTag\nJRyPlay:\nlda #7\nsta JMode\njsr RyBridge\njmp JPlayReturn\n'
    source=one(source,'JRyPre:\njmp JPre','''JRyPre:
lda CrossoverMenuState
cmp #8
bne JRyPreGood
lda SoundTestKind
beq JRyPreGood
jmp JInactive
JRyPreGood:
jmp JPre''')
    pre=source[source.index('JRyPre:'):source.index('JRyInit:')]
    source=one(source,pre,'')
    source=one(source,'.segment "JUNIVERSAL"',pre+'.segment "JUNIVERSAL"')
    source=one(source,'JRyInit:\nlda #6\nsta JMode\njsr RyBridge\njmp JInitDone\nJTnInit:\nlda #TnInitMode\nsta JMode\njsr JTnBridge\njmp JInitDone',
        'JRyInit:\nlda #6\nbne JRyTnInit\nJTnInit:\nlda #TnInitMode\nJRyTnInit:\nsta JMode\njsr RyMuxBridge\njmp JInitDone')
    source=one(source,'lda #TnPlayMode\nsta JMode\njsr JTnBridge\njmp JPlayReturn','lda #TnPlayMode\njmp JRyTnPlay')
    source=one(source,'JRyPlay:\nlda #7\nsta JMode\njsr RyBridge\njmp JPlayReturn',
        'JRyPlay:\nlda #7\nJRyTnPlay:\nsta JMode\njsr RyMuxBridge\njmp JPlayReturn')
    for blob,segment in (
        ('JRyMenu:\nlda #RyOwner\nbne JMenuTag\n','JUNIVERSAL'),
        ('JTnMenu:\nlda #TnOwner\njmp JMenuTag\n','JUNIVERSAL'),
        ('JRyPlay:\nlda #7\nJRyTnPlay:\nsta JMode\njsr RyMuxBridge\njmp JPlayReturn\n','JSTATUS')):
        source=one(source,blob,'')
        next_segment={'JUNIVERSAL':'JSTATUS','JSTATUS':'JPA'}[segment]
        source=one(source,'.segment "'+next_segment+'"',blob+'.segment "'+next_segment+'"')
    tables=re.findall(r'(?m)^\w+:\n(?:[ \t]*\.byte[^\n]*\n)+',source)
    assert len(tables)>=8,[x.split(':')[0]for x in tables]
    for table in tables:source=one(source,table,'')
    legacy=source[source.index('JPaLegacy:'):source.index('JPiMenu:')]
    source=one(source,legacy,'')
    source=one(source,'.segment "JUNIVERSAL"',legacy+'.segment "JUNIVERSAL"')
    asm=Joint.Kirby.V1.assemble
    for n in range(64):
        try:
            a=asm(Joint.declarations(s)+source,SLOTS)
            break
        except AssertionError as exc:
            detail=exc.args[0]
            if not isinstance(detail,tuple)or not isinstance(detail[0],dict):
                roomy=asm(Joint.declarations(s)+source,{k:(pc,4096)for k,(pc,_)in SLOTS.items()})
                print('DIAGNOSTIC ONLY',[(k,len(v),SLOTS[k][1])for k,v in roomy['images'].items()],flush=True)
                raise
            row,_=detail
            assert row['op']in Native.Ry.Base.B.BRANCH
            line=Joint.declarations(s).count('\n')
            lines=source.splitlines()
            lines[row['line']-1-line]=Native.Ry.Base.B.INVERSE[row['op']].lower()+' RyHostLong'+str(n)+'\njmp '+row['operand']+'\nRyHostLong'+str(n)+':'
            source='\n'.join(lines)+'\n'
    else:raise AssertionError('Host branch bound')
    # Literal tables can occupy any remaining source-owned host bytes.
    # Pack the longest table first into the largest remaining segment gap.
    gaps={k:[pc+len(a['images'][k]),cap-len(a['images'][k])]for k,(pc,cap)in SLOTS.items()}
    ordered=sorted(tables,key=lambda t:-t.count(','))
    sizes=[sum(len(line.split(','))for line in t.splitlines()[1:])for t in ordered]
    def pack(i,caps):
        if i==len(sizes):return []
        seen=set()
        for j,cap in enumerate(caps):
            if cap<sizes[i]or cap in seen:continue
            seen.add(cap)
            next_caps=list(caps)
            next_caps[j]-=sizes[i]
            rest=pack(i+1,tuple(next_caps))
            if rest is not None:return[j,*rest]
        return None
    choices=pack(0,tuple(v[1]for v in gaps.values()))
    assert choices is not None,(sizes,gaps)
    for i,table in enumerate(ordered):
        size=sum(len(line.split(','))for line in table.splitlines()[1:])
        slot=list(gaps)[choices[i]]
        pc,cap=gaps[slot]
        assert size<=cap,(table.split(':')[0],size,gaps)
        seg='RY_TABLE_'+str(i)
        SLOTS_LOCAL={seg:(pc,cap)}
        code=asm(Joint.declarations(s)+'.segment "'+seg+'"\n'+table,SLOTS_LOCAL)
        a['images'][seg]=code['images'][seg]
        # Imported symbols in an isolated data assembly include stale parent
        # addresses. Only this table's newly defined label is authoritative.
        table_name=table.split(':')[0]
        a['symbols'][table_name]=code['symbols'][table_name]
        gaps[slot]=[pc+size,cap-size]
    # Reassemble instructions with the now-concrete relocated data addresses.
    s.update(a['symbols'])
    all_slots={**SLOTS,**{'RY_TABLE_'+str(i):(a['symbols'][t.split(':')[0]],sum(len(line.split(','))for line in t.splitlines()[1:]))for i,t in enumerate(sorted(tables,key=lambda t:-t.count(',')))}}
    a=asm(Joint.declarations(s)+source+''.join('.segment "RY_TABLE_'+str(i)+'"\n'+t for i,t in enumerate(sorted(tables,key=lambda t:-t.count(',')))),all_slots)
    s.update(a['symbols'])
    wrapper_source='''.segment "RY_WRAPPER"
RyCurrentWrapper:
lda JMode
cmp #6
bne RyCurrentPlay
lda #0
ldx #0
RyClearWork:
sta $7600,x
inx
bne RyClearWork
ldx #19
RyClearPrivate:
sta $7400,x
dex
bpl RyClearPrivate
ldx JParam
lda RyCurrentTracks,x
bmi RyCurrentSilent
sta JParam
jsr RyLoanBridge
rts
RyCurrentSilent:
lda #0
sta GuestNativeEnable
sta GuestCombinedEnable
sta $4015
lda #1
sta RgAudioSilenced
lda CurrentBankC
rts
RyCurrentPlay:
lda AvAudioOldMask
beq RyCurrentAdvance
ldx #15
RyRestoreMusic:
lda AvAudioMusic,x
sta GuestNativeApu,x
dex
bpl RyRestoreMusic
RyCurrentAdvance:
jsr RyLoanBridge
pha
lda AvAudioOldMask
beq RyCurrentReturn
ldx #15
RySaveMusic:
lda GuestNativeApu,x
sta AvAudioMusic,x
txa
lsr a
lsr a
tay
lda RyChannelBits,y
and AvAudioOldMask
beq RyCurrentNext
lda AvAudioSfx,x
sta GuestNativeApu,x
RyCurrentNext:
dex
bpl RySaveMusic
RyCurrentReturn:
pla
rts
RyChannelBits:
.byte 1,2,4,8
RyCurrentTracks:
.byte 14,12,8,18,10,5,255,25,25,27,21,9
'''
    bundle=Joint.Old.T.W.Symbols.bundle()
    for name in('AvAudioOldMask','AvAudioMusic','AvAudioSfx'):
        s[name]=Joint.Old.T.W.address(bundle,name)
    wrapper=asm(Joint.declarations(s)+wrapper_source,{'RY_WRAPPER':(0xcf14,0xd000-0xcf14)})
    s.update(wrapper['symbols'])
    bridge_source='''.segment "RY_BRIDGE"
RyBridge:
lda #$b7
sta $5116
jsr RyCurrentWrapper
sta CurrentBankC
sta $5116
lda #$e6
sta $5115
rts
.segment "RY_MUX"
RyMuxBridge:
lda JMode
cmp #14
bcc RyBridge
jmp JTnBridge
'''
    bridge=asm(Joint.declarations(s)+bridge_source,{'RY_BRIDGE':(0xfd52,20),'RY_MUX':(0xfd66,0xfd80-0xfd66)})
    assert bridge['symbols']['RyBridge']==s['RyBridge']
    status_source='''.segment "RY_STATUS_RETURN"
RyStatusReturn:
pha
txa
pha
tsx
php
lda $0105,x
cmp #$f5
bne RyReturn9d
lda $0106,x
cmp #$ec
bne RyReturn9d
lda $0109,x
bne RyReturn9d
lda $010a,x
cmp #$b5
bne RyReturn9d
lda #$87
bne RyReturnMap
RyReturn9d:
lda #$9d
RyReturnMap:
sta $5115
plp
pla
tax
pla
pla
sta $0145
pla
rts
'''
    status=asm(Joint.declarations(s)+status_source,{'RY_STATUS_RETURN':(0xfc81,0xfcc0-0xfc81)})
    for key in('JEntry','JPre','JUniversal','JStatus','JPaPre'):
        assert s[key]==base['symbols'][key],('Public host entry moved',key,hex(s[key]),hex(base['symbols'][key]))
    return dict(base,a=a,symbols=s,ry=ry,bridge=bridge,wrapper=wrapper,status=status,host_slots=all_slots,
        sources=dict(base['sources'],a=source,ry_bridge=bridge_source,ry_wrapper=wrapper_source,ry_status=status_source))


def main():
    p=program()
    q=dict(passed=True,source_only=True,parent_SHA256=PARENT,owner=OWNER,APIs=p['ry']['APIs'],
           sections={k:dict(bytes=len(v))for k,v in p['a']['images'].items()},
           bridge_bytes=len(p['bridge']['images']['RY_BRIDGE']),
           bindings={Path(x).name:H(Path(x).read_bytes())for x in (__file__,Current.__file__,Native.__file__)})
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print(q['sections'])


if __name__=='__main__':main()
