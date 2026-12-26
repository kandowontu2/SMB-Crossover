"""Independent read-only original outer-order and current SFX closure review.

Reads existing local source/ROM/proofs, executes no schedule or candidate, and
keeps the current full-NMI counterexample separate from the earlier67-call
window. No core/gate/ROM edit, allocation, assembly or native execution.
"""
from pathlib import Path
from hashlib import sha256
from collections import Counter
from unittest.mock import patch
import argparse,json
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
import study_card_music_bpl_1225 as Store
import audit_celeste_mmc5_status_1225 as Status

ROOT=Path(__file__).resolve().parents[2]
KEY='EB8C_Celeste_outer_order_SFX_review_1225'
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)
SOURCE=Path('C:/Users/kando/Documents/ChatGPT/SNES Ports/upstream-nes')


def original():
    qp=ROOT/'docs/qa/celeste-original-source-1212.json';q=json.loads(qp.read_bytes())
    raw=Path("C:/NES/the stash/Celeste Mario's Zap & Dash Deluxe.nes").read_bytes()
    rebuilt=(ROOT/'build/celeste-original-source-1212/reference.nes').read_bytes()
    assert H(raw)==q['original_SHA256']and H(rebuilt)==q['candidate_SHA256']
    mg=(SOURCE/'MG.65s').read_bytes();core=(SOURCE/'src/BankM_MusicCoreKarmic.65s').read_bytes()
    for path,blob in((SOURCE/'MG.65s',mg),(SOURCE/'src/BankM_MusicCoreKarmic.65s',core)):
        assert H(blob)==q['source_SHA256'][str(path)]
    text=mg.decode('latin1');assert text.count('.INCLUDE src\\BankM_MusicCoreKarmic.65s')==1
    assert '.INCLUDE src\\BankM_MusicCore.65s'not in text
    a,b=off(63,0xe00e),off(63,0xe129)
    diffs=[dict(PC=f'{0xe00e+i:04X}',original=x,rebuilt=y)for i,(x,y)in enumerate(zip(raw[a:b],rebuilt[a:b]))if x!=y]
    assert diffs==[dict(PC='E01F',original=0xe0,rebuilt=0xde)]
    a,b=off(63,0xe0ec),off(63,0xe129);assert raw[a:b]==rebuilt[a:b]
    a,b=off(32,0x80f0),off(32,0x8129);assert raw[a:b]==rebuilt[a:b]
    return dict(original_ROM_SHA256=H(raw),retained_rebuild_SHA256=H(rebuilt),reference_proof_SHA256=H(qp.read_bytes()),
        source_SHA256s={str(SOURCE/'MG.65s'):H(mg),str(SOURCE/'src/BankM_MusicCoreKarmic.65s'):H(core)},
        actual_normal_call=dict(physical_PRG=63,PC='E0F6',instruction='JSR80F0',
            context_E0EC_E129_SHA256=H(raw[off(63,0xe0ec):off(63,0xe129)]),
            core_80F0_8129_SHA256=H(raw[off(32,0x80f0):off(32,0x8129)])),
        source_order=['Normal non-lag NMI updatesPPU and readsjoypads/OAMDMA',
            'ClearsVRAMheader/LagFlag, mapsMusicBankA0',
            'CallsMusicQueueHandler80F0, whichpreparesareaeventqueue thenfallsintom_play8124',
            'm_playwrites4017FF once beforeitsinternalSFX/music',
            'Returns, mapsbank80, MoveSpritesOffscreen, PauseRoutine, Main/timers',
            'OnlyexplicitpostMainLagFlagForceMusic maycallm_playagain'],
        source_included='Karmiccore only. Separate legacy BankM_MusicCore.65s is not included; its4015statusRMW is not an original executable reference.',
        literal_scope_gap=dict(full_NMI_prefix_E00E_E129_diffs=diffs,
            role='SpecialPPUIO jump operand differs. Criticalnormal musiccallsection is literal; no wholeoriginalNMI equivalence is asserted.'))


def sfx(raw):
    memory=[0]*65536;memory[0xa000:0xc000]=raw[off(5,0xa000):off(5,0xa000)+8192]
    cpu=MPU(memory=memory);dis=Disassembler(cpu)
    def instruction(p):
        n,text=dis.instruction_at(p);op,mode=cpu.disassemble[memory[p]]
        value=memory[p+1]+256*memory[p+2]if n==3 else None
        return n,text,op,mode,value
    assert bytes(memory[0xab08:0xab0c])==bytes.fromhex('a204d0e0')
    assert bytes(memory[0xae18:0xae1f])==bytes.fromhex('a20fb96db7d0b6')
    assert all(memory[0xb76d+y]for y in range(33))
    rows=[]
    for root in(0xab7a,0xaced,0xadf0):
        todo=[root];seen=set();gaps=[];external=[];reads=[];io=[];stack=[]
        while todo:
            p=todo.pop()
            if p in seen:continue
            if not 0xa000<=p<0xc000:external.append(p);continue
            seen.add(p);n,text,op,mode,value=instruction(p)
            if op in('???','BRK'):gaps.append([p,text]);continue
            if mode in('inx','iny','ind'):reads.append([p,text,'Indirect'])
            if value is not None and op not in('JSR','JMP'):
                if value>=0xc000 or mode in('abx','aby')and value+255>=0xc000:reads.append([p,text,'C/Epotential'])
                if 0x4000<=value<=0x5015:io.append([p,text])
            if op in('TSX','TXS','PHA','PLA','PHP','PLP'):stack.append([p,text])
            if op in('RTS','RTI'):continue
            if op=='JMP':
                if mode=='ind':gaps.append([p,text])
                else:todo.append(value)
            elif op=='JSR':todo.extend([value,p+n])
            elif mode=='rel':
                todo.append(p+n+(memory[p+1]if memory[p+1]<128 else memory[p+1]-256))
                if p not in(0xab0a,0xae1d):todo.append(p+n)
            else:todo.append(p+n)
        assert not gaps and not external and not reads,(root,gaps,external,reads)
        rows.append(dict(root=f'{root:04X}',instructions=len(seen),first=f'{min(seen):04X}',last=f'{max(seen):04X}',
            reached_instruction_SHA256=H(b''.join(p.to_bytes(2,'little')+bytes(memory[p:p+instruction(p)[0]])for p in sorted(seen))),
            IO_instruction_sites=sorted(io),explicit_stack_operations=stack,no_C_E_or_indirect_reads=True,no_external_calls=True))
    assert [r['instructions']for r in rows]==[145,149,41]
    # OnlyA/N/Z differ if the one clock is moved after the identical pause
    # tests. AB7ALDY killsNZ; all remaining initialA paths killA before use.
    todo=[0xab7a];seen=set();kills=[];bad=[]
    while todo:
        p=todo.pop()
        if p in seen:continue
        seen.add(p);n,text,op,mode,value=instruction(p)
        if op in('LDA','PLA','TXA','TYA'):kills.append([p,text]);continue
        if op in('ADC','SBC','CMP','AND','ORA','EOR','BIT','STA','TAX','TAY','PHA','RTS','RTI','BRK','???')or mode=='acc':bad.append([p,text]);continue
        if op=='JMP':todo.append(value)
        elif op=='JSR':bad.append([p,text])
        elif mode=='rel':todo.extend([p+n,p+n+(memory[p+1]if memory[p+1]<128 else memory[p+1]-256)])
        else:todo.append(p+n)
    assert not bad and len(seen)==29 and len(kills)==9
    return dict(roots=rows,conditional_CFG_prunings=[
        dict(PC='AB0A',proof='BNE followsLDX4, sofallthroughAB0C cannotexecute'),
        dict(PC='AE1D',proof='FlameNoiseLen starts64 thenDECclearsbufferat0; live1..64 indexesB76D+[0..32], all33literalbytesnonzero',table_SHA256=H(bytes(memory[0xb76d:0xb76d+33])))],
        initial_A_P_first_use=dict(changed=['A','N','Z'],same=['C','V','I','D','X','Y'],NZ_kill='AB7A LDY0105 beforefirstbranch',
            A_transport_heads=29,A_first_overwrites=sorted(kills),semantic_consumers_before_overwrite=[]),
        preserve_native_SFX_4015=['AC1D STX4015=0E','AC22 STX4015=0F','ACE4 STX4015=0D','ACE9 STX4015=0F'],
        scope='ExactunchangedA5 SFX code and normal validflamecounter domain. EarlyC6 mapping cannotchangeitsinstruction/datafetches. Stackdepth/candidateIRQ and finalreturnABI need actual assembledwholeentry qualification.')


def dmc():
    path=ROOT/'build/celeste-dmc-context-1225/receipt.json';blob=path.read_bytes();q=json.loads(blob)
    assert q['passed']and q['ROM_SHA256']==PIN
    for key,name in(('observer_adapter_source_SHA256','probe_celeste_dmc_context_1225.py'),('engine_source_SHA256','probe_celeste_bgm_registers_1225.py')):
        assert H((ROOT/'tools/audit'/name).read_bytes())==q[key]
    d=q['receipt']['diagnostic'];events=d['registers']
    starts=[r for r in events if r['kind']=='write'and r['address']==0x4015 and r['value']&16]
    assert starts
    first=starts[0];i=events.index(first)
    dac=next(r for r in events[i+1:]if r['kind']=='write'and r['address']==0x4011)
    off=next(r for r in events[i+1:]if r['kind']=='write'and r['address']==0x4015 and not r['value']&16)
    setup={a:next(r for r in reversed(events[:i])if r['kind']=='write'and r['address']==a)for a in(0x4010,0x4012,0x4013)}
    assert [setup[a]['value']for a in(0x4010,0x4012,0x4013)]==[15,224,3]
    assert (first['PC'],first['physical_type'],first['physical_address']//8192)==(0xc234,49,6)
    assert (dac['PC'],dac['physical_type'],dac['physical_address']//8192,dac['value'])==(0xaadf,47,5,0)
    assert dac['cycle']-first['cycle']==3280
    assert (off['PC'],off['physical_type'],off['physical_address']//8192,off['value'])==(0xaa36,47,5,15)
    return dict(path=path.relative_to(ROOT).as_posix(),SHA256=H(blob),host_calls=len(d['host_calls']),DMC_starts=len(starts),
        first_setup=setup,first_start=first,first_post_attack_DAC=dac,DAC_delay_CPU_cycles=3280,
        first_later_4015_off=off,off_delay_CPU_cycles=off['cycle']-first['cycle'],
        sample_bytes=49,NTSC_cycles_per_bit=54,nominal49B_bit_time_CPU_cycles=21168,
        conclusion='ActualsampleattackisfollowedbyvanillaDAClevelwritewellbefore49Bbitstreamcouldfinish. ThelaternextNMI4015=0Fcomesafterthenominalfastsampleduration: donotclaimthisspecificwriteactivelytruncatedtheattack.',
        scope='NativeCPUregistereventorder, notanalogwaveformorhardwarecapture. Thepotential4015cutoflonger/sloweroriginalattacks remains a separate semantic consequence.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    banks,archive=Status.decode(raw);assert banks[1][0x124:0x129]==bytes.fromhex('a9ff8d1740')
    q=dict(source_only=True,ROM_changed=False,CPU_schedule_executions=0,Mesen=False,new_allocation=False,
        source_SHA256=H(Path(__file__).read_bytes()),ROM_SHA256=PIN,archive=archive,original_outer_reference=original(),
        current_SFX=sfx(raw),retained_native_attack=dmc(),
        planned_review_contract='OnlyactualtypedCelesteplayroute mayomitvanilla4015preamble/DACwrite. Keepnativepause/SFX/otherowners andsourcecoreinit/note/cut ownership. No4015statusRMW; norepeated5015invalidations.',
        clock_order_scope='One4017FF beforeunchangednativeSFX retainscurrentfirstclockorder. Suppressingcoreduplicate mustnotaddatick. Itsclockthenoccurs earlierthanoriginalcoreentry bynativeSFX/hostinitcost; notcycleequivalent. Rootmustreviewactualassembledentry/order.',
        final_candidate_ABI_qualified=False,original_pause_fields_lifetime_proved=False,
        fixture_correction='InitialauthoringrunstoppedbeforeCFGbecauseoff(5,C000)aliasesoffset0. Correctedendtooff(5,A000)+8192; nocandidateorscheduleexecuted.',
        remaining=['Preciseassembledwholeentry/header/nativeenginebytebudget/preimages',
            'AllincomingnativepauseedgesandhoistedA0fundingABI',
            'ActualcandidateSFXmix/publicreturn/interruptcuts',
            'Header/art/archiveboundpreimageandcompressedstoragefit',
            'Rootnativeandhardwareacceptance'])
    with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('CELESTE_OUTER_SFX_REVIEW',KEY,H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
