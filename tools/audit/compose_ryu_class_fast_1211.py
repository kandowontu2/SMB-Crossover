"""Specialize NG score reads using the closed stream, root and envelope ranges.

Reuse the already-mounted FF class playlists. Only the NG core, local caller
save/restore and local dispatch change relative to the first NG experiment.
"""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import json
import re
import compose_ryu_joint_host_1211 as V1
import compose_ff_class_music_1211 as Classes

ROOT, Joint, H, off, Ry = V1.ROOT, V1.Joint, V1.H, V1.off, V1.Ry
Base = V1.Base
PARENT = '470ba0d6115bb0a65901cdf27979ecda68fb81e2bc1196ec0aefe0fca5ca756d'
TRIAL = '8266e495710c55dc5f9a699f6ca42fd87c48c5fa2a0d5ae960ef36f9d831f066'
CPU = ROOT/'docs/qa/ryu-cpu-readers-1211.json'
DMC = ROOT/'docs/qa/ryu-dmc-closure-v2-1211.json'
CHECK = ROOT/'docs/qa/ff-class-music-delivery-1211.json'
assemble_host = V1.program.__wrapped__


def ranges():
    assert H(CPU.read_bytes()) == 'b61a67779df17621c6d8759ca77611337ceb2238186d3950c9d45fb62a22338a'
    assert H(DMC.read_bytes()) == '680b8f84a17de1d4c02f5a2607da583d28b996524077d0944fdf50edda076293'
    reader,closure = [json.loads(p.read_bytes()) for p in (CPU,DMC)]
    for q in (reader,closure):
        assert q['passed'] and q['writer_stopped']
        for path,h in q['bindings'].items():
            assert H((ROOT/path).read_bytes())==h,path
    by_ptr = {0xf0:reader['F0_root_list_half_open'],0xf4:closure['all65_original_songs']['source_data_half_open'],
              0xf6:reader['F6_all256Y_half_open']}
    for ptr,spans in by_ptr.items():
        assert spans and all(0x8044<=lo<hi<=0xc000 for lo,hi in spans),ptr
    assert reader['F0_ROM_sites']==[0x825a,0x828a,0x8290]
    return by_ptr


@lru_cache(None)
def fast():
    assert H(Path(Ry.__file__).read_bytes())=='a0ba35c2365054376b1d84f3354dc95d998e69db16881574183be3a666c2669e'
    by_ptr=ranges()
    prev=Ry.program()
    source=prev['source'].split('.segment "RY_LOAN"')[0]
    sites={}
    for pc,r in prev['source_code'].items():
        if r['mode']!='iny':
            continue
        name,ptr=r['name'],r['value']
        assert ptr in by_ptr
        # A channel can start with a null instrument pointer. In particular,
        # source $808E on the very first play reads virtual $0000. It must
        # never see the game's live zero page.
        if ptr==0xf6:
            continue
        rom = ptr!=0xf0 or pc in (0x825a,0x828a,0x8290)
        if rom:
            assert name=='LDA'
        # The virtual $06xx work pointer has its own cached $76xx translation.
        zp = Ry.Base.F.zp(ptr) if rom else 3
        block = rf'(?ms)^RyP{pc:04X}:\n.*? ; source{pc:04X}$'
        new = 'RyP%04X:\n %s ($%02x),y ; source%04X'%(pc,name.lower(),zp,pc)
        source,n = re.subn(block,new,source)
        assert n==1,hex(pc)
        sites[pc]=(ptr,zp)
    # Preserve carry and overflow on LDA. For null pointers the original
    # virtual $00..EF region is zero. $F0..FF still needs the full reader.
    source=V1.one(source,'RyReadF6:\n','''RyReadF6:
 lda $e5
 bmi RyReadF6Nonzero
 ora $e4
 bne RyReadSlowF6
 tya
 and #$f0
 eor #$f0
 beq RyReadSlowF6
 lda #0
 rts
RyReadF6Nonzero:
''')
    # Keep generic reader entry points for independent boundary tests.
    # Init and Play load all fourteen cells from $7400 before any source
    # instruction. The redundant prior JZpImage load can therefore be omitted.
    for kind in ('Init','Play'):
        prefix=source.split('RyNative'+kind+':')[1].split(' pla\n plp')[0]
        assert all((' lda $%04x\n sta $%02x'%(0x7400+i,0xde+i)) in prefix for i in range(14))
    loan = Ry.LOAN.split(' ldx #13')[0]
    for i in reversed(range(14)):
        loan+=' lda $%02x\n pha\n'%(0xde+i)
    loan+=' jsr RyHostDispatch\nJRyCoreReturn:\n'
    for i in range(14):
        loan+=' lda $%02x\n sta JZpImage+%d\n pla\n sta $%02x\n'%(0xde+i,i,0xde+i)
    # The previous restore loop finished with CPX #14 (C set).
    loan+=' sec\n pla\n ldx #14\n rts\n'
    tail=Joint.WRITERS.split('JDispatch:',1)[1].split('JSmb3Start:',1)[0]
    tail='.segment "RY_DISPATCH"\nRyHostDispatch:'+tail.replace('JCallHi','RyCallHi').replace('JCallLo','RyCallLo')
    for label,op in [('Lo','<'),('Hi','>')]:
        tail+='RyCall%s:\n.byte 0,0,0,0,0,0,%s(RyNativeInit-1),%s(RyNativePlay-1)\n'%(label,op,op)
    imports={name:prev['host_fields'][name] for name in
             ('JMode','JParam','CurrentBankC','JZpImage','GuestNativeApu','GuestNativeDirty',
              'GuestNativeEnable','GuestCombinedEnable','GuestMixMask')}
    p=Ry.D.assemble(Joint.declarations(imports)+source+loan+tail,
                    {'RY_CORE':(0xc000,0xc13),'RY_LOAN':(0xcc13,0x2cf),'RY_DISPATCH':(0xcee2,128)})
    for key,value in prev.items():
        p.setdefault(key,value)
    s=p['symbols']
    p.update(source=source+loan,typed_sites=sites,APIs=dict(Init=s['RyNativeInit'],Play=s['RyNativePlay'],
             LoanBridge=s['RyLoanBridge'],CoreReturn=s['JRyCoreReturn'],Dispatch=s['RyHostDispatch']))
    assert p['images']['RY_CORE'].endswith(prev['source_head']+prev['source_tail'])
    return p


@lru_cache(None)
def program():
    component=fast()
    with patch.object(Ry,'program',lambda:component):
        return assemble_host()


@lru_cache(None)
def plan():
    assert H(CHECK.read_bytes())=='cc8c33f30fa53aae0796c8b7bdd095b08f7e3dfa026d092c8260345c6414a258'
    with patch.object(V1,'program',program),patch.object(V1,'funding',V1.funding.__wrapped__):
        rows=V1.plan.__wrapped__()
    assert all(r['bank']!=47 for r in rows)
    return rows


def compose(raw):
    assert H(raw)==PARENT
    prior=V1.compose(Classes.inverse(raw))
    assert H(prior)==TRIAL
    image=bytearray(raw)
    for r in plan():
        a=r['offset']
        assert raw[a:a+len(r['before'])]==r['before']
        image[a:a+len(r['after'])]=r['after']
    for bank in range(128):
        at=off(bank,0x8000)
        control=raw if bank==47 else prior
        if bank!=55:
            assert image[at:at+8192]==control[at:at+8192],bank
    assert image[:16]==raw[:16] and image[1048592:]==raw[1048592:]
    return bytes(image)


def inverse(image):
    raw=bytearray(image)
    for r in plan():
        a=r['offset']
        assert image[a:a+len(r['after'])]==r['after']
        raw[a:a+len(r['before'])]=r['before']
    assert H(raw)==PARENT and compose(raw)==image
    return bytes(raw)


def parent():
    raw=Joint.ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)
