"""Faster source-owned NG readers; no score, tick, mapper or host rewrite.

Keep the 2521-byte C55 public core footprint, CC13 loan and CEE2 dispatcher.
Generic boundary readers move into existing loan-section slack. Optional
8044..<8153 compatibility uses the layout worker's C9D9 displaced source.
"""
from functools import lru_cache
import re
import compose_ryu_music_cycles_1212 as Old

ROOT,H,Joint,Ry=Old.ROOT,Old.H,Old.Joint,Old.Ry
CORE_BYTES=2521
DISPLACED_SOURCE=(0x8044,0x8153)
DISPLACED_CPU=0xc9d9


@lru_cache(None)
def component(displaced=True,swapped=True):
    if swapped:return swapped_component(component(displaced,False),displaced)
    old=Old.component();body=old['source'];code=old['source_code']
    assert len(old['images']['RY_CORE'])==CORE_BYTES
    start=body.index('RyReadF0:');end=body.index('RyNativeInit:')
    generic=body[start:end];body=body[:start]+body[end:]
    constants=[];f6=[];thunks=[]
    predecessors={pc:set()for pc in code}
    for pc,r in code.items():
        nxt=pc+r['bytes'];op=r['name']
        dest=r['value']
        edges=old['tables'][pc]['targets']if op=='JMP'and r['mode']=='ind'else(dest,)if op=='JMP'else(nxt,dest)if op in Ry.Base.B.BRANCH else()if op in('RTS','RTI','BRK')else(nxt,)
        for target in edges:
            if target in predecessors:predecessors[target].add(pc)
    ordered=sorted(code)
    for pc,r in code.items():
        if r['name']=='STA'and r['mode']=='zpg'and r['value']==0xf1:
            i=ordered.index(pc);previous=ordered[i-1]if i else None
            prev=code.get(previous,{})
            if predecessors[pc]=={previous}and prev.get('name')=='LDA'and prev.get('mode')=='imm'and prev.get('value')==6:
                before=' sta $df\n jsr RyCacheHigh ; source%04X'%pc
                after=' jmp RyCurrentCache%04X\n nop\n nop ; source%04X'%(pc,pc)
                body=Old.C.V1.one(body,before,after);constants.append(pc)
                thunks.append('RyCurrentCache%04X:\n sta $df\n lda #$76\n sta $04\n lda #6\n jmp RyP%04X\n'%(pc,pc+r['bytes']))
        if r['mode']=='iny'and r['value']==0xf6:
            assert r['name']=='LDA'
            before=' jsr RyCyclesReadF6 ; source%04X'%pc
            after=' jmp RyCurrentF6Entry%04X ; source%04X'%(pc,pc)
            thunk='''RyCurrentF6Entry%04X:
 lda $e5
 bmi RyCurrentF6Rom%04X
 ora $e4
 bne RyCurrentF6Slow%04X
 tya
 and #$f0
 eor #$f0
 beq RyCurrentF6Slow%04X
 lda #0
 jmp RyP%04X
RyCurrentF6Slow%04X:
 jsr RyReadSlowF6
 jmp RyP%04X
RyCurrentF6Rom%04X:
 lda ($e4),y
 jmp RyP%04X
'''%(pc,pc,pc,pc,pc+r['bytes'],pc,pc+r['bytes'],pc,pc+r['bytes'])
            thunks.append(thunk)
            body=Old.C.V1.one(body,before,after);f6.append(pc)
    assert constants and f6
    if displaced:
        generic=Old.C.V1.one(generic,' cmp #68\n bcs RyReadNative\n tay', ''' cmp #68
 bcc RyCurrentOldHead
 sec
 sbc #68
 clc
 adc #$d9
 sta $03
 lda #$c9
 adc #0
 sta $04
 jmp RyReadNative
RyCurrentOldHead:
 tay''')
        generic=Old.C.V1.one(generic,'RyReadNotHead:\n cmp #$c0','''RyReadNotHead:
 cmp #$81
 bne RyCurrentNotEarly
 lda $03
 cmp #$53
 bcs RyReadNative
 clc
 adc #$95
 sta $03
 lda #$ca
 adc #0
 sta $04
 jmp RyReadNative
RyCurrentNotEarly:
 cmp #$c0''')
    # The new routines remain in the already source-owned CC13..<CEE2
    # section. No byte is taken from root's CF14+ init/track wrappers.
    marker='.segment "RY_DISPATCH"'
    body=Old.C.V1.one(body,marker,generic+'\n'+''.join(thunks)+marker)
    names=('JMode','JParam','CurrentBankC','JZpImage','GuestNativeApu','GuestNativeDirty',
           'GuestNativeEnable','GuestCombinedEnable','GuestMixMask')
    imports={k:old['host_fields'][k]for k in names}
    p=Old.assemble(body,imports)
    gap=CORE_BYTES-len(p['images']['RY_CORE']);assert gap>=0
    if gap:
        body=Old.C.V1.one(body,'RyOriginalHead:',
            ' .byte '+','.join('$ea'for _ in range(gap))+'\nRyOriginalHead:')
        p=Old.assemble(body,imports)
    assert len(p['images']['RY_CORE'])==CORE_BYTES
    for key,value in old.items():p.setdefault(key,value)
    s=p['symbols']
    p.update(source=body,reader_optimization=dict(constant_06_cache_source_sites=constants,
        inlined_F6_source_sites=f6,generic_helpers_moved=True,padding_before_original_head=gap,
        displaced_source=list(DISPLACED_SOURCE)if displaced else[],displaced_CPU=DISPLACED_CPU if displaced else None),
        extra_images={'RY_DISPLACED_271':bytes(old['data_images'][0][68:0x153])}if displaced else{},
        APIs=dict(Init=s['RyNativeInit'],Play=s['RyNativePlay'],LoanBridge=s['RyLoanBridge'],
                  CoreReturn=s['JRyCoreReturn'],Dispatch=s['RyHostDispatch']))
    assert s['RyLoanBridge']==0xcc13 and s['RyHostDispatch']==0xcee2
    assert s['JRyCoreReturn']==old['symbols']['JRyCoreReturn']
    assert p['images']['RY_CORE'].endswith(old['source_head']+old['source_tail'])
    assert p['data_images']==old['data_images']and p['sample_image']==old['sample_image']
    assert len(p['images']['RY_LOAN'])<=0xcee2-0xcc13
    return p


def swapped_component(old,displaced):
    """Keep original virtual pointers; cached physical views use B6/B5."""
    body=old['source'];code=old['source_code'];one=Old.C.V1.one
    # Four unused native cells cache F4/F6, while all 270 source cells retain
    # original virtual values. The public loan restores all ten host cells.
    marker=' lda #$b7\n sta CurrentBankC\n'
    body=one(body,marker,marker+' lda $e9\n pha\n lda $e8\n pha\n lda $e7\n pha\n lda $e6\n pha\n')
    body=one(body,' sec\n pla\n ldx #14\n rts\n',' pla\n sta $e6\n pla\n sta $e7\n pla\n sta $e8\n pla\n sta $e9\n sec\n pla\n ldx #14\n rts\n')
    assert body.count(' lda #$b5\n sta $5114')==2 and body.count(' lda #$b6\n sta $5115')==2
    body=body.replace(' lda #$b5\n sta $5114',' lda #$b6\n sta $5114').replace(' lda #$b6\n sta $5115',' lda #$b5\n sta $5115')
    body=one(body,'RyCacheHigh:\n pha\n bmi RyCacheRom\n ora #$70\nRyCacheRom:\n sta $04',
        'RyCacheHigh:\n pha\n bmi RyCacheRom\n ora #$70\n bne RyCurrentCacheStore\nRyCacheRom:\n eor #$20\nRyCurrentCacheStore:\n sta $04')
    for pc in(0x825a,0x828a,0x8290):
        body=one(body,' lda ($de),y ; source%04X'%pc,' lda ($03),y ; source%04X'%pc)
    for pc,value,mode in old['direct_readers']:
        if pc==0xbfe3:continue
        suffix=',x'if mode=='abx'else',y'if mode=='aby'else''
        body=one(body,' lda $%04x%s ; source%04X'%(value,suffix,pc),
            ' lda $%04x%s ; source%04X'%(value^0x2000,suffix,pc))
    body=one(body,' lda $bf00,y',' lda $9f00,y')
    # Generic entry points keep their original independent boundary contract.
    for ptr in(0xf0,0xf4,0xf6):
        pattern=r'(?ms)^RyRead%02X:\n.*?(?=^RyReadSlow%02X:)'%(ptr,ptr)
        body,n=re.subn(pattern,'RyRead%02X:\n jmp RyReadSlow%02X\n'%(ptr,ptr),body);assert n==1
    body,n=re.subn(r'(?ms)^RyCyclesReadF6:\n.*?(?=^RyReadF0:)',
        'RyCyclesReadF6:\n jmp RyReadSlowF6\n',body);assert n==1
    body=one(body,'RyCurrentNotEarly:\n cmp #$c0','''RyCurrentNotEarly:
 cmp #$a0
 bne RyCurrentNotHighHead
 lda $03
 cmp #68
 bcs RyReadNative
 tay
 lda $cae8,y
 sta $7410
 rts
RyCurrentNotHighHead:
 cmp #$c0''')
    body=one(body,'RyReadNative:\n ldy #0','''RyReadNative:
 lda $04
 cmp #$80
 bcc RyCurrentPhysical
 cmp #$c0
 bcs RyCurrentPhysical
 eor #$20
 sta $04
RyCurrentPhysical:
 ldy #0''')
    f4sites=[];cachewrites=[]
    write_ops={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
    for pc,r in code.items():
        if r['mode']=='iny'and r['value']==0xf4:
            body=one(body,' lda ($e2),y ; source%04X'%pc,' jsr RyCurrentReadF4 ; source%04X'%pc);f4sites.append(pc)
        if r['mode']!='zpg' or r['name']not in write_ops:continue
        v=r['value'];name=r['name'].lower()
        # F6 data loads have one straight-line pair before both 808E/8094.
        # Other F6 writes are source scratch/dispatch, not instrument reads.
        if v in(0xf6,0xf7)and pc not in(0x807c,0x8081):continue
        if v not in(0xf4,0xf5,0xf6,0xf7):continue
        native=0xde+v-0xf0
        before=' %s $%02x ; source%04X'%(name,native,pc)
        if v in(0xf4,0xf6)and name in('sta','stx','sty'):
            after=' %s $%02x\n %s $%02x ; source%04X'%(name,native,name,0xe6 if v==0xf4 else 0xe8,pc)
        else:
            label={0xf4:'RyCurrentCacheF4Low',0xf5:'RyCurrentCacheF4High',0xf7:'RyCurrentCacheF6High'}[v]
            after=' %s $%02x\n jsr %s ; source%04X'%(name,native,label,pc)
        body=one(body,before,after);cachewrites.append(pc)
    # Source F6 tail paths alone use the cached ROM pointer.
    for pc in old['reader_optimization']['inlined_F6_source_sites']:
        body=one(body,'RyCurrentF6Rom%04X:\n lda ($e4),y'%pc,'RyCurrentF6Rom%04X:\n lda ($e8),y'%pc)
    assert body.count(' jsr RyCacheHigh\n pla\n plp')==2
    body=body.replace(' jsr RyCacheHigh\n pla\n plp',' jsr RyCacheHigh\n jsr RyCurrentPrimeF4\n pla\n plp')
    helpers='''RyCurrentReadF4:
 lda $e7
 eor #$80
 beq RyCurrentReadF4Slow
 eor #$3f
 beq RyCurrentReadF4Slow
 eor #$20
 beq RyCurrentReadF4Slow
 lda ($e6),y
 rts
RyCurrentReadF4Slow:
 jmp RyReadSlowF4
RyCurrentPrimeF4:
 lda $e2
 sta $e6
 lda $e3
 eor #$20
 sta $e7
 rts
'''
    for label,src,dst,flip in(('RyCurrentCacheF4Low',0xe2,0xe6,False),('RyCurrentCacheF4High',0xe3,0xe7,True),('RyCurrentCacheF6High',0xe5,0xe9,True)):
        helpers+=label+':\n php\n pha\n lda $%02x\n'%src
        if flip:helpers+=' eor #$20\n'
        helpers+=' sta $%02x\n pla\n plp\n rts\n'%dst
    # Remove the previous EA fill, then use only the same core budget.
    body,n=re.subn(r'(?m)^ \.byte \$ea(?:,\$ea)*\n(?=RyOriginalHead:)',helpers,body);assert n==1
    names=('JMode','JParam','CurrentBankC','JZpImage','GuestNativeApu','GuestNativeDirty','GuestNativeEnable','GuestCombinedEnable','GuestMixMask')
    imports={k:old['host_fields'][k]for k in names}
    p=Old.assemble(body,imports);gap=CORE_BYTES-len(p['images']['RY_CORE']);assert gap>=0,('Swapped core budget',len(p['images']['RY_CORE']))
    if gap:body=one(body,'RyOriginalHead:',' .byte '+','.join('$ea'for _ in range(gap))+'\nRyOriginalHead:');p=Old.assemble(body,imports)
    for k,v in old.items():p.setdefault(k,v)
    s=p['symbols'];p.update(source=body,tags=(0xb6,0xb5),
        borrowed_native_ZP=sorted(set(old['borrowed_native_ZP'])|set(range(0xe6,0xea))),
        extra_images=dict(old['extra_images'],RY_DISPLACED_HIGH_68=bytes(old['data_images'][1][:68])),
        APIs=dict(Init=s['RyNativeInit'],Play=s['RyNativePlay'],LoanBridge=s['RyLoanBridge'],CoreReturn=s['JRyCoreReturn'],Dispatch=s['RyHostDispatch']),
        reader_optimization=dict(old['reader_optimization'],swapped_windows=True,physical_F4_cache=[0xe6,0xe7],physical_F6_cache=[0xe8,0xe9],
            F4_guarded_source_sites=f4sites,physical_cache_source_writes=cachewrites,padding_before_original_head=gap))
    assert len(p['images']['RY_CORE'])==CORE_BYTES and len(p['images']['RY_LOAN'])<=0x2cf
    assert p['data_images']==old['data_images']and p['sample_image']==old['sample_image']
    return p


program=component
