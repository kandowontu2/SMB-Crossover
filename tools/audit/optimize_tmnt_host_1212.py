"""Use the common DMC status path and unroll the bank-local scratch save."""
from functools import lru_cache
import component_tmnt_host_1212 as Host

one=Host.one


@lru_cache(None)
def program():
    base=Host.program()
    s=base['symbols'].copy()
    asm=Host.Joint.Kirby.V1.assemble
    h=base['sources']['helper']
    # The common path tests $4015, updates the two enables, and merges SFX.
    # Avoid switching C, borrowing ZP and polling the hardware a second time.
    h=h[:h.index('ldx #13')]+''.join('lda $%02x\npha\n'%z for z in range(0xeb,0xdd,-1))+h[h.index('lda JMode'):]
    h=h[:h.index('ldx #0\nTnHostClear:')]+'''ldx #46
TnHostClear:
sta $7400,x
sta $742f,x
sta $745e,x
sta $748d,x
dex
bpl TnHostClear
'''+h[h.index('ldx JParam'):]
    h=h[:h.index('TnHostNotInit:')]+'''TnHostNotInit:
lda #0
jsr TnNativePlay
TnHostReturn:
'''+''.join('pla\nsta $%02x\n'%z for z in range(0xde,0xec))+h[h.index('lda #$e6'):]
    helper=asm(Host.Joint.declarations(s)+h,{'TN_HOST_HELPER':(0xc3da,0xc76f-0xc3da)})
    s.update(helper['symbols'])
    a=base['sources']['a']
    a=a[:a.index('JPoll:\n')]+'JPoll:\n'+a[a.index('JTnPollOld:\n')+len('JTnPollOld:\n'):]
    a=one(a,'jsr JIsOwner\nbcs JTnStatusOwned\njmp JStatusOld\nJTnStatusOwned:',
          'jsr JIsOwner\nbcc JStatusOld')
    a=one(a,'JType:\nlda SelectedCharacter\ncmp #19\nbeq JTnType','JType:\nlda SelectedCharacter')
    a=one(a,'JPaType:\ncmp #18','JPaType:\ncmp #19\nbeq JTnType\ncmp #18')
    # Preserve the original Pit/duck ingress paths. SelectedCharacter
    # is still in A immediately after the non-duck branch.
    start,end=a.index('cmp #19\nbne JTnOtherPre'),a.index('JTnOtherPre:\n')
    test=a[start:end+len('JTnOtherPre:\n')]
    a=one(a,test,'')
    a=one(a,'JPaCheck:\nlda VvVariant','JPaCheck:\n'+test+'lda VvVariant')
    compiled=asm(Host.Joint.declarations(s)+a,Host.SLOTS)
    s.update(compiled['symbols'])
    for k in ('JEntry','JPre','JUniversal','JStatus','JPaPre','TnHostDispatch'):
        assert s[k]==base['symbols'][k]
    return dict(base,helper=helper,a=compiled,symbols=s,sources=dict(base['sources'],a=a,helper=h))
