"""Exact fixed-IRQ exclusion for the current reflowed music decoder.

Source-derived domains only; no CPU matrix, NMI reentrancy theorem, ROM output
or runtime mounting. The native vector/stack captures remain Root's gate.
"""
import argparse
from collections import Counter
import ctypes
import json
import os
from pathlib import Path

from py65.devices.mpu6502 import MPU
import compose_shared_music_current_1204 as C
import check_shared_music_long_match_tick_1204 as K

ROOT=C.ROOT;H=C.H
OUT=ROOT/'build/music-long-match-source-1204/receipt.json'
TICK=ROOT/'docs/qa/music-long-match-tick-source-1204.json'
TICK_SHA='4f8e833f7cb73e521ba36561016f7eea4c471208222619c6511661d3a5db3351'
IRQ_SHA='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
E_VIEWS=(43,119,120,125,127)
GET=lambda raw,b,p,n:raw[C.Music.off(b,p):C.Music.off(b,p)+n]
READS={'LDA','LDX','LDY','AND','ORA','EOR','ADC','SBC','CMP','CPX','CPY','BIT'}
WRITES={'STA','STX','STY'}
RMW={'INC','DEC','ASL','LSR','ROL','ROR'}


def physical(address):
    return address&0x7ff if 0<=address<0x2000 else address


def memory_domains(row):
    mode=row['mode'];v=row['operand']
    if mode in('imp','acc','imm','rel'):return[]
    assert mode in('zpg','zpx','zpy','abs','abx','aby'),('Untyped IRQ operand',row)
    if mode in('zpx','zpy'):return sorted({(v+i)&255 for i in range(256)})
    return sorted({physical((v+i)&65535)for i in range(256 if mode in('abx','aby')else 1)})


def qualify(raw,candidate=None):
    raw=bytes(raw);assert H(raw)==C.PARENT
    image=C.compose(raw)if candidate is None else bytes(candidate)
    assert H(image)==C.CANDIDATE and C.inverse(image)==raw
    data=TICK.read_bytes();assert H(data)==TICK_SHA
    tick=json.loads(data);assert tick['passed']and tick['registered_Tick_source_semantics_qualified']
    assert tick['all66_actual_source_roots_observed']and tick['complete_counts']['total_registered_Update_pairs']==20133
    bindings=dict(tick['bindings']);bindings[TICK.relative_to(ROOT).as_posix()]=TICK_SHA
    code=GET(raw,126,0x8000,68)
    assert H(code)==IRQ_SHA and GET(image,126,0x8000,68)==code
    heads=C.Music.listing(code,0x8000)
    assert [r['op']for r in heads[:3]]==['PHA','TXA','PHA']
    assert [r['op']for r in heads[-4:]]==['PLA','TAX','PLA','RTI']
    assert Counter(r['op']for r in heads)['PHA']==2 and Counter(r['op']for r in heads)['PLA']==2
    assert all(r['op']not in('JSR','JMP','BRK','PHP','PLP','TXS','TSX','LDY','TAY','INY','DEY')and r['mode']!='rel'for r in heads)
    assert heads[-1]['pc']==0x8043
    with K.T.context():bundle=K.T.W.Symbols.bundle()
    fields={name:K.T.W.address(bundle,name)for name in('XgAudioPtr','XgLzFlags','XgLzBits','XgLzRemaining',
        'XgLzPosition','XgLzCopy','XgLzDistance','XgLzValue','XgLzSavedX','XgLzSavedY',
        'XgAudioBank','XgAudioDepth','XgAudioStackLo','XgAudioStackHi','XgAudioStackBank',
        'AreaMusicQueue','EventMusicQueue','Square1SoundQueue','Square2SoundQueue','NoiseSoundQueue',
        'SelectedCharacter','CurrentBank','CurrentBankC','NmiDisable','IrqNewScroll','R0')}
    assert fields['XgAudioPtr']==0xde and fields['XgLzSavedY']==0xeb
    assert fields['XgAudioBank']==0x6f39
    protected=set(range(0xde,0xec))|set(range(0x7400,0x7c00))
    for name in('XgAudioBank','XgAudioDepth','AreaMusicQueue','EventMusicQueue','Square1SoundQueue',
                 'Square2SoundQueue','NoiseSoundQueue','SelectedCharacter','CurrentBank','CurrentBankC','NmiDisable'):
        protected.add(physical(fields[name]))
    for name in('XgAudioStackLo','XgAudioStackHi','XgAudioStackBank'):
        protected.update(range(fields[name],fields[name]+32))
    readers=[];writers=[]
    for r in heads:
        domain=memory_domains(r)
        assert not protected.intersection(domain),('IRQ workspace/cue/owner/map intersection',r)
        row=dict(PC=r['pc'],op=r['op'],mode=r['mode'],operand=r['operand'],physical_domain=domain)
        if r['op']in READS|RMW and domain:readers.append(row)
        if r['op']in WRITES|RMW and domain:writers.append(row)
    written={a for r in writers for a in r['physical_domain']}
    assert written=={0x2006,0x5128,0x2005,fields['IrqNewScroll']}
    assert not written.intersection((0x5100,0x5113,0x5114,0x5115,0x5116,0x5117))
    vectors=[]
    for bank in E_VIEWS:
        word=GET(raw,bank,0xfffe,2)
        assert GET(image,bank,0xfffe,2)==word==bytes.fromhex('0080')
        vectors.append(dict(physical_E_bank=bank,vector_FFFE=word.hex(),target_fixed_bank=126,target=0x8000))
    # C38's changed code cannot change IRQ-visible RAM. The sole indirect
    # writer is the original typed history output; all index values are
    # conservatively admitted when classifying direct/indexed writers.
    codec_writers=[]
    for kind,body,start in(('old',C.Music.program()['old_code'],0xc858),
                           ('new',C.Music.program()['new_code'],0xc854)):
        for r in C.Music.listing(body,start):
            if r['op']not in WRITES|RMW or r['mode']in('imp','acc'):continue
            if r['mode']=='iny':
                assert r['op']=='STA'and r['operand']==fields['XgLzPosition']
                domain=list(range(0x7400,0x7c00))
            else:domain=memory_domains(r)
            assert not set(domain).intersection({physical(fields['R0']),physical(fields['IrqNewScroll'])}),('Codec changes IRQ-visible input',kind,r)
            codec_writers.append(dict(kind=kind,PC=r['pc'],op=r['op'],mode=r['mode'],operand=r['operand'],
                domain_min=min(domain),domain_max=max(domain),typed_history=r['mode']=='iny'))
    assert GET(raw,126,0x915b,15)==GET(image,126,0x915b,15)==bytes.fromhex('ad450148a9a68da17da9a68d165120e8df')[:15]
    assert GET(raw,126,0x916c,5)==GET(image,126,0x916c,5)==bytes.fromhex('ad0260c909')
    assert GET(raw,126,0x9a0d,3)==bytes.fromhex('4c58c8')
    assert GET(image,126,0x9a0d,3)==bytes.fromhex('4c54c8')
    paths=[Path(__file__),Path(C.__file__),Path(K.__file__),ROOT/'src/reset.s',ROOT/'src/game.s',
        ROOT/'src/expanded_audio.s',ROOT/'src/guest_audio.s',ROOT/'src/sound_test.s',
        ROOT/'src/music_drivers/audio.s',ROOT/'smb1base-mmc5-expanded.cfg']
    for path in paths:bindings[path.relative_to(ROOT).as_posix()]=H(path.read_bytes())
    for name,digest in bindings.items():
        p=Path(name);p=p if p.is_absolute()else ROOT/p
        assert H(p.read_bytes())==digest,('Current flat binding',name)
    return dict(passed=True,source_domain_lemma_only=True,CPU_cases=0,Mesen=False,ROM_files=0,
        parent_SHA256=C.PARENT,candidate_SHA256=C.CANDIDATE,bindings=bindings,
        fixed_IRQ=dict(bank=126,PC_half_open=[0x8000,0x8044],SHA256=IRQ_SHA,
            actual_heads=[dict(PC=r['pc'],op=r['op'],mode=r['mode'],operand=r['operand'],bytes=r['code'].hex())for r in heads],
            reads=readers,writes=writers,E_vector_origins=vectors),
        protected_fields=fields,protected_native_physical_bytes=sorted(protected),codec_writer_domains=codec_writers,
        IRQ_has_no_decoder_cursor_history_cue_owner_or_PRGmapper_access=True,
        codec_never_changes_IRQ_R0_or_scroll_inputs=True,
        implicit_stack_contract='OnlyhardwarePC/P plusPHA(A),TXA/PHA(X) andmatchingPLA/TAX/PLA/RTI. Y untouched. EntrySP>=7F ensuresallfivepushes stay17B..1FF andavoidallocatednative0100..017A. ActualcapturedSP, individualRTIflags includinghardwareB, orderedIRQhardware andfuture-retired-stack lifetime are Rootvector gates.',
        asynchronous_scope='RegisteredTick executeswithinAudioUpdate fromnormal/lag NMI. Foreground Main is suspendedwhileNMI executes. ActualIRQ canpreemptafterexecutedCLI/I0; thislemma provesitsworkspace/cursor/mappingexclusion forinitializedcoherent8=FE andcurrentEviews. ItdoesnotinventorforceNI/I states.',
        NMI_scope='NMI intentionallyadvancesaudio andis NOTworkspace-preserving. BusyNMI duringMain isdistinctfromnestedNMI insideaudio. No nestedNMI/reentrantdecoder theorem orcompleteNMI peak boundisclaimedhere.',
        remaining=['Rootactualchanged-cutIRQ/individualRTI andfuture-stack qualification.',
            'Rootnormal/lagNMI perrun post916C codecworkspace restore andactualcurrentparent/nativegates.',
            'Fullsong/NMIcadence andallroster/sourceAPI contexts remainbounded bytheiractualseparatereceipts.'])


if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
    ap=argparse.ArgumentParser();ap.add_argument('--write',action='store_true');args=ap.parse_args()
    raw=C.Sonic.ROM.read_bytes();q=qualify(raw)
    if args.write:
        assert not OUT.exists(),'Onefreshsoleaggregate; donotoverwritecompletedTick'
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print('MUSIC_ASYNC_DOMAIN '+json.dumps(dict(passed=True,SHA256=H(OUT.read_bytes()),bytes=OUT.stat().st_size,bindings=len(q['bindings']))),flush=True)
    else:print(json.dumps(q,separators=(',',':')),flush=True)
