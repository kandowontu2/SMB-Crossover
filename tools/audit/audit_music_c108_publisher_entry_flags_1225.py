"""Static original publisher CFG: incoming flags cannot affect CHR/returnA."""
from pathlib import Path
from hashlib import sha256
from collections import deque
import argparse,json
from py65.devices.mpu6502 import MPU

ROOT=Path(__file__).resolve().parents[2];H=lambda b:sha256(b).hexdigest()
KEY='Music_C108_original_publisher_entry_flags_1225'
PIN='aec2b8664a5d7de259098605aeb0a421e35042ed9cc1b4e3bfea6fdb952de1b8'
SIZE=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)
BITS=dict(C=1,Z=2,I=4,D=8,V=64,N=128);ENTRY=sum(BITS.values());NZ=BITS['N']|BITS['Z']


def assert_inputs(inputs):
    modes=bytes.fromhex(inputs['X5_modes_upper'])[:12]
    assert len(modes)==12 and all(v not in(0x84,0x85)for v in modes),modes.hex()
    return modes.hex()


def audit(raw,inputs):
    modes=assert_inputs(inputs)
    rows={};pending=[0xa03d];decoder=MPU.disassemble
    while pending:
        pc=pending.pop()
        if pc in rows:continue
        assert 0xa03d<=pc<0xa154,hex(pc)
        at=16+62*8192+(pc&8191);op,mode=decoder[raw[at]];assert op!='???',(pc,raw[at])
        size=SIZE[mode];operand=raw[at+1]if size==2 else raw[at+1]|raw[at+2]<<8 if size==3 else None
        nextpc=pc+size
        if op=='RTS':successors=[]
        elif op=='JMP':assert mode=='abs';successors=[operand]
        elif mode=='rel':
            target=(nextpc+(operand if operand<128 else operand-256))&65535
            successors=[nextpc,target]
            if pc in(0xa0df,0xa0e3):
                assert op=='BEQ'and target==0xa129
                expected=0x84 if pc==0xa0df else 0x85
                assert raw[at-2:at]==bytes((0xc9,expected))
                # Only special modes84/85 call foreign A9C0 and consume itsC.
                # This is an explicit actual-input precondition, not a deleted
                # generic edge or a whole-roster flag claim.
                successors=[nextpc]
        else:
            assert op not in('JSR','BRK','RTI'),(pc,op)
            successors=[nextpc]
        rows[pc]=dict(pc=pc,op=op,mode=mode,operand=operand,bytes=raw[at:at+size].hex(),successors=successors)
        pending.extend(successors)
    assert [r['pc']for r in rows.values()if r['op']=='PHP']==[0xa0d3]
    assert [r['pc']for r in rows.values()if r['op']=='PLP']==[0xa118]
    incoming={0xa03d:ENTRY};todo=deque([0xa03d]);hazards=[];PHP_masks=set();return_masks={};branches=[]
    setNZ={'LDA','LDX','LDY','TAX','TAY','TXA','TYA','TSX','INX','INY','DEX','DEY','AND','ORA','EOR','PLA'}
    branches_flags=dict(BCC='C',BCS='C',BEQ='Z',BNE='Z',BMI='N',BPL='N',BVC='V',BVS='V')
    while todo:
        pc=todo.popleft();r=rows[pc];mask=incoming[pc];op=r['op']
        consumed=branches_flags.get(op)
        if consumed:
            branches.append(dict(pc=pc,op=op,entry_flag_tainted=bool(mask&BITS[consumed])))
            if mask&BITS[consumed]:hazards.append(dict(pc=pc,op=op,flag=consumed))
        if op in('ADC','SBC')and mask&(BITS['C']|BITS['D']):hazards.append(dict(pc=pc,op=op,flags=mask&(BITS['C']|BITS['D'])))
        if op in('ROL','ROR')and mask&BITS['C']:hazards.append(dict(pc=pc,op=op,flag='C'))
        if op=='PHP':PHP_masks.add(mask)
        if op in setNZ:mask&=~NZ
        elif op in('CMP','CPX','CPY','ASL','LSR','ROL','ROR'):mask&=~(NZ|BITS['C'])
        elif op in('ADC','SBC'):mask&=~(NZ|BITS['C']|BITS['V'])
        elif op=='BIT':mask&=~(NZ|BITS['V'])
        elif op in('CLC','SEC'):mask&=~BITS['C']
        elif op in('CLD','SED'):mask&=~BITS['D']
        elif op in('CLI','SEI'):mask&=~BITS['I']
        elif op=='CLV':mask&=~BITS['V']
        elif op=='PLP':mask=ENTRY&~NZ
        if op=='RTS':return_masks[pc]=mask
        for nextpc in r['successors']:
            old=incoming.get(nextpc);new=mask if old is None else old|mask
            if old!=new:incoming[nextpc]=new;todo.append(nextpc)
    assert PHP_masks=={ENTRY&~NZ},PHP_masks
    assert not hazards,hazards
    # Publisher has no zero-page addressing, so NMI-owned00..02 cannot affect
    # its live effective addresses/data. All reads indexed by X follow LDX74;
    # inputX is saved/restored as an echo by PHP/TXA/PHA ... PLA/TAX/PLP.
    zp=[r for r in rows.values()if r['mode']in('zpg','zpx','zpy','inx','iny')];assert not zp,zp
    assert rows[0xa0d4]['op']=='TXA'and rows[0xa0d5]['op']=='PHA'and rows[0xa0d6]['op']=='LDX'and rows[0xa0d6]['operand']==0x74
    assert rows[0xa116]['op']=='PLA'and rows[0xa117]['op']=='TAX'and rows[0xa118]['op']=='PLP'
    assert not any(r['op']in('ADC','SBC','ROL','ROR','BCC','BCS','BVC','BVS')for r in rows.values())
    return dict(passed=True,static_only=True,CPU_executions=0,entry=0xa03d,physical_PRG=62,reachable_instructions=len(rows),
        actual_publisher_inputs=inputs,actual_Mode12_hex=modes,
        typed_excluded_edges=[dict(pc=0xa0df,condition='CMP84/BEQ',target=0xa129),dict(pc=0xa0e3,condition='CMP85/BEQ',target=0xa129)],
        external_specialmode_exclusion='Other owners modes84/85 can callA9C0 andBCS; no claim is made for that inputdomain. Every diagnostic must assert the actual publisher mode array contains neither84 nor85 before applying this proof.',
        flags_taint_entry_mask=ENTRY,PHP_saved_entry_taint_mask=next(iter(PHP_masks)),return_entry_taint_masks=return_masks,
        semantic_entry_flag_consumers=hazards,branch_checks=branches,
        incoming_C_P_contract='Every typed control branch reads N/Z defined by the publisher itself. No ADC/SBC/ROL/ROR or C/V branch exists in the complete mode-conditioned reachableCFG. PHP/PLP echoes entryC/V/D/I only; final native publisherLDA definesN/Z and returnA independently. EntryI remains1 on both actual callers; no asynchronous IRQ/hardware claim.',
        actual_input_relation='Old Cold PopZ CPX8 givesC1. New SEC/SBC99/LSR givesC0 forJay(tag99), C1 forSteve(tag100); SaveZ leavesC unchanged. Different entryC is only echoed in returnP, not used for CHR/address/data/returnA. Wrapper PopZ CPX8 redefinesC1 for typedA14skip; original outerLoad PLP restores publicP.',
        X_contract='EntryX is echoed via TXA/PHA ... PLA/TAX; LDX74 defines effective loopindex before any X-indexed mappingread/write. Echo-onlyFF versus8 is private/dead until wrapper/outerRestore definesX. Publisher has no zero-page addressing on ANY reachable path.',
        code_SHA256=H(raw[16+62*8192+0x3d:16+62*8192+0x154]),CFG=[rows[pc]for pc in sorted(rows)],
        remaining='Actual NMI preservation oflive5130/CHR/SMC/frames/input and public continuation remains separate. Static flag closure is an independent original-publisher baseline, not interrupted-vs-uncut selfcomparison.')


def run(output):
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    path=output/'receipt.json';old=path.read_bytes();d=json.loads(old);assert KEY not in d
    diagnostic=d['Music_C108_prepub_forced_NMI_heads_1225_start10']
    inputs=diagnostic['rows'][0]['before']['publisher_inputs']
    assert all(r['before']['publisher_inputs']==inputs and r['after']['publisher_inputs']==inputs for r in diagnostic['rows'])
    q=audit(raw,inputs);q.update(source_SHA256=H(Path(__file__).read_bytes()),ROM_SHA256=H(raw),
        actual_inputs_source_key='Music_C108_prepub_forced_NMI_heads_1225_start10',
        setup_history='First genericCFG attempt stopped at specialmodeA129 JSR before claiming flagclosure; revised proof explicitly limits itself to observed non84/85 modes.')
    end=old.rfind(b'}');extra=json.dumps(KEY).encode()+b':'+json.dumps(q,separators=(',',':')).encode()
    temp=path.with_suffix('.tmp');temp.write_bytes(old[:end]+b','+extra+old[end:]);temp.replace(path)
    print('ORIGINAL_PUBLISHER_FLAGS',q['reachable_instructions'],q['passed'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
