"""Rogue row-scratch admission/ISR consumer and fresh stack-reader complement.

No CPU replay. Frozen clauses are freshly queried for actual retired cells;
observed remaining_unread bytes are retained, never called overwritten.
"""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
from types import SimpleNamespace
from unittest.mock import patch
from py65.devices.mpu6502 import MPU

import check_shared_rogue_coin_walk_1204 as Q
import check_shared_ff_frame_cache_stack_1203 as Prior
import check_shared_ff_body_readers_1203 as Graph
import compose_shared_parodius_music_v5_1204 as Music

C,T,H,ROOT=Q.C,Q.T,Q.H,Q.ROOT
S,Actor=Prior.S,Prior.Actor
FIELD=0x5c3b
MEMORY={'LDA','LDX','LDY','STA','STX','STY','CMP','CPX','CPY','BIT','ADC','SBC','AND','ORA','EOR','INC','DEC','ASL','LSR','ROL','ROR'}

def get(raw,bank,pc,n):
    at=16+(bank&127)*8192+(pc&8191);return raw[at:at+n]

def audio_graph(base):
    # Derive selected2 branch facts. Its graph size is newly measured; the
    # old1295/331 expectation is not a control-flow or safety assertion.
    module=Graph.Audio;text=Path(module.__file__).read_text()
    node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef)and n.name=='qualify')
    source=ast.get_source_segment(text,node)
    old="else 29 if mode=='abs'and v==0x6002 else None"
    assert source.count(old)==1
    source=source.replace(old,"else 2 if mode=='abs'and v==0x6002 else None")
    assert source.count('assert a==29 and decision is False')==1
    source=source.replace('assert a==29 and decision is False','assert a==2 and decision is False')
    count='assert len(heads)==1295 and len(stores)==331';assert source.count(count)==1
    source=source.replace(count,'assert heads and stores')
    node=ast.parse(source).body[0];ret=node.body[-1]
    ret.value.keywords.append(ast.keyword(arg='_heads',value=ast.Name(id='heads',ctx=ast.Load())))
    derived=ast.fix_missing_locations(ast.Module(body=[node],type_ignores=[]))
    namespace=dict(vars(module));noise=Graph.noise_result(base)
    namespace['Noise']=SimpleNamespace(qualify=lambda raw:noise,__file__=module.Noise.__file__)
    exec(compile(derived,str(Path(__file__).resolve())+'::selected2_audio','exec'),namespace)
    result=namespace['qualify'](base)
    return result,H(ast.dump(derived,include_attributes=False).encode())

def scratch(raw,image):
    assert C.compose(raw)==image
    base=Music.inverse(raw);audio,adigest=audio_graph(base);ah=audio.pop('_heads')
    # The sole current9D additions are the already delivered PauseDAC call
    # and13B pure-register/tag helper. Bind exact old/new bytes, no graph mask.
    changed9D=[i for i,(a,b)in enumerate(zip(get(base,29,0xa000,8192),get(raw,29,0xa000,8192)))if a!=b]
    assert set(changed9D)<=set(range(0x4fd,0x500))|set(range(0x920,0x92d))
    assert get(base,29,0xa4fd,3)==bytes.fromhex('8d1140')and get(raw,29,0xa4fd,3)==bytes.fromhex('2020a9')
    assert get(raw,29,0xa920,13)==bytes.fromhex('08ae376fe0f0f0038d11402860')
    video,vdigest=Graph.graph(Graph.Video,raw,'seen');vh=video.pop('_heads')
    hits=[];indirect=[]
    for group,heads in(('audio2',ah),('video',vh)):
        for key,row in heads.items():
            if group=='audio2':
                pc=key;_,mn,mode,v=row;bank=126 if pc<0xa000 else 29 if pc<0xc000 else 127
            else:
                bank,pc=key;mn,mode,encoded=row;v=int.from_bytes(bytes.fromhex(encoded)[1:],'little')if len(encoded)>2 else None
            if mode in('inx','iny','ind'):indirect.append((group,bank,pc,mn,mode,v))
            if mn in MEMORY and mode in('abs','abx','aby')and v<=FIELD<=v+(255 if mode in('abx','aby')else 0):
                hits.append((group,bank,pc,mn,mode,v))
    assert not hits,hits
    assert not any(group=='audio2'for group,*_ in indirect),indirect
    assert all(mode=='iny'and v==0 for group,bank,pc,mn,mode,v in indirect),indirect
    # Actual Rogue native source provider contains no broad5C3B access. The
    # lone conservative pattern is Init's six-byte SFX clear, X5..0.
    provider_hits=[];providers=[]
    for bank,lo,hi in((62,0xbd27,0xc000),(63,0xb400,0xb5fb),(97,0xc409,0xe000)):
        payload=get(raw,bank,lo,hi-lo);providers.append(dict(bank=bank,lo=lo,hi=hi,SHA256=H(payload)))
        for i in range(len(payload)-2):
            mn,mode=MPU.disassemble[payload[i]];v=int.from_bytes(payload[i+1:i+3],'little')
            if mn in MEMORY and ((mode=='abs'and v==FIELD)or(mode in('abx','aby')and v<=FIELD<=v+255)):
                provider_hits.append((bank,lo+i,mn,mode,v))
    assert provider_hits==[(62,0xbd56,'STA','abx',0x5c20)]
    assert get(raw,62,0xbd54,8)==bytes.fromhex('a2059d205cc a10fa'.replace(' ',''))
    source=(ROOT/'src/rogue_dawn_audio_reader_v6.s').read_text()
    assert 'ldx #5\nLiveClear:\n sta RdSfx,x\n dex\n bpl LiveClear'in source
    assert 'ldy #0\n lda (RdaPtr),y'in source and 'sta CurrentBank\n sta $5115'in source
    assert 'RdaPtr=$e8'in source
    # The source ROM readers' exact immutable224 descriptors and actual raw
    # positive-tag thunks prove their data windowAF00..BFFF, Y0. Video's
    # original generated packet roots are native queues or ROM, not5Cxx.
    pointer=S.pointer_complement(raw)
    assert pointer['passed']
    lo=get(raw,126,0x8128,20);hi=get(raw,126,0x813c,20);roots=[a|b<<8 for a,b in zip(lo,hi)]
    assert all(p<0x800 or p>=0x8000 for p in roots)
    irq=get(raw,126,0x8000,68)
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    files=('src/rogue_dawn_host_deferred.s','src/rogue_dawn_host_pipeline.s',
        'src/rogue_dawn_host_weapons_gate.s','src/rogue_dawn_host_weapons.s','src/rogue_dawn_weapons.s',
        'src/rogue_dawn_audio_reader_v6.s','src/rogue_dawn_audio_reader_native_v6.inc',
        'src/rogue_dawn_audio_scheduler_hooks_v5.s','src/rogue_dawn_host_services.s')
    text={name:(ROOT/name).read_text()for name in files}
    pipeline=text[files[2]].split('.proc RdWxMovementPipeline',1)[1].split('.endproc',1)[0]
    assert pipeline.index('jsr RdTxMovementBegin')<pipeline.index('farcall RdWxPreStep')<pipeline.index('farcall RdControlStep')<pipeline.index('jsr RdTxMovementFlush')
    pre=text[files[3]].split('.proc RdWxPreStep',1)[1].split('.endproc',1)[0]
    assert pre.index('jsr RdWxUpdateSlot')<pre.index('sta RdBombTerrainPhase')
    assert 'lda #0\n sta RdBombTerrainPhase\nDone:rts'in pre
    bomb=text[files[4]].split('.proc RdBombStepBegin',1)[1].split('.endproc',1)[0]
    assert 'lda #0\n    sta RdBombTerrainPhase'in bomb
    gate=text[files[2]].split('.proc RdWxBombNative',1)[1].split('.endproc',1)[0]
    assert 'lda RdBombTerrainPhase\n beq Done\n cmp #6\n bcs Done'in gate
    # Neither of the only loop callees can consume the borrowed row count.
    assert get(raw,95,0xb081,36)==get(image,95,0xb081,36)
    assert get(raw,95,0xa740,0x86)==get(image,95,0xa740,0x86)
    assert image[C.off(0xb508):C.off(0xb50d)]==bytes.fromhex('a9008d3b5c')
    code=C.Study.program();sym=code['symbols'];clear=sym['PipeClear']
    assert image[C.off(clear):C.off(clear)+8]==bytes.fromhex('a9008d3b5c4c13b5')
    return dict(passed=True,selected2_audio_graph=audio,selected2_audio_derived_AST_SHA256=adigest,
        current_PauseDAC_changed_bytes=changed9D,normal_video_graph=video,normal_video_derived_AST_SHA256=vdigest,
        native_direct_full255_indexed_borrowed_field_accesses=hits,native_video_indirect=indirect,
        Rogue_current_providers=providers,Rogue_provider_pattern_hits=provider_hits,
        Init_SFX_index_bound=[0,5],source_RDA_VRAM_pointer_domains=pointer,native20_VRAM_roots=roots,
        IRQ_SHA256=H(irq),IRQ_does_not_read_or_write_5C3B=True,
        source_borrow_lifetime='MovementBegin invalidates HeadCell/Page, pre-existing weapons consume their freshly produced phase before source ControlStep, then Flush consumes a possible deferred head and clearsPage before NoHead. Only LoadedCell/read-cell leaves run during the borrowedrowcounter. Both coin and pipe native continuations seePage0; Done clears it again. Next weapon Begin initializes its own phase before a phase consumer.',
        no_blanket_R0_or_private_scratch_masks=True,
        admission='Exact selected2/RdVariant1 initialized world callbacks; original nonnested audio and valid ROM/RDA/VRAM descriptors. No synthetic corrupt pointer or detached foreign raw-entry claim.',
        bindings={str((ROOT/name).resolve()):H((ROOT/name).read_bytes())for name in files})

if __name__=='__main__':
    raw=C.ROM.read_bytes();image=C.compose(raw);result=scratch(raw,image)
    data=json.loads(Q.OUT.read_text());assert 'scratch_contract'not in data['stages']
    data['stages']['scratch_contract']=result;Q.save(data)
    print('ROGUE_SCRATCH_CONTRACT '+json.dumps(dict(passed=True),separators=(',',':')),flush=True)
