"""Formal nested34B release after the frozen canonical auxiliary's final RTS.

The parent192B names envelope remains unchanged. A future nested worker must
compose AFTER names, and its inverse must run BEFORE names' frozen inverse.
"""
from hashlib import sha256
from pathlib import Path
from collections import deque
import argparse,inspect,json
from py65.devices.mpu6502 import MPU
import compose_roster_canonical_names_1214 as Names

H=lambda b:sha256(b).hexdigest()
BANK,START,END=111,0xbf98,0xbfba
SIZE={'imp':1,'acc':1,'imm':2,'zpg':2,'zpx':2,'zpy':2,'inx':2,'iny':2,'rel':2,'abs':3,'abx':3,'aby':3,'ind':3}


def review(raw):
    image=Names.compose(raw);_,_,auxiliary,metadata=Names.program()
    used=metadata['auxiliary_bytes'];assert used==158 and Names.AUX+used==START and Names.AUX_END==END
    assert auxiliary[used:]==bytes([255])*34 and auxiliary[used-1]==0x60
    assert image[Names.off(BANK,START):Names.off(BANK,START)+34]==bytes([255])*34
    pending=deque([Names.AUX]);heads={};exits=[];external=[];A_window_data=[]
    memory={'ADC','AND','ASL','BIT','CMP','CPX','CPY','DEC','EOR','INC','LDA','LDX','LDY','LSR','ORA','ROL','ROR','SBC','STA','STX','STY'}
    while pending:
        pc=pending.popleft()
        if pc in heads:continue
        assert Names.AUX<=pc<START,('Auxiliary leaves its158B code lease',pc)
        at=pc-Names.AUX;opcode=auxiliary[at];mn,mode=MPU.disassemble[opcode];n=SIZE[mode]
        assert mn not in('BRK','???','RTI')and pc+n<=START
        value=int.from_bytes(auxiliary[at+1:at+n],'little')if n>1 else None
        heads[pc]=(opcode,mn,mode,value)
        if mn in memory and mode in('abs','abx','aby'):
            domain=range(value,value+(256 if mode in('abx','aby')else 1))
            if any(0xa000<=address<0xc000 for address in domain):A_window_data.append((pc,mn,mode,value))
        if mode in('inx','iny','ind'):raise AssertionError(('Unexpected indirect auxiliary control/data',pc,mn,mode))
        if mn=='RTS':exits.append(pc);continue
        if mn=='JMP':
            assert mode=='abs';pending.append(value);continue
        if mn=='JSR':
            assert value==0x15a,('Only existing typed SFC call is external',pc,value)
            external.append(pc)
        if mode=='rel':pending.append((pc+2+(value if value<128 else value-256))&65535)
        pending.append(pc+n)
    assert not A_window_data,('Canonical auxiliary data access in its own A111 window',A_window_data)
    occupied={byte for pc,(op,mn,mode,value)in heads.items()for byte in range(pc,pc+SIZE[mode])}
    assert occupied==set(range(Names.AUX,START)),('All actual auxiliary code accounted for',len(occupied),used)
    assert max(exits)==START-1 and len(external)==3
    source=inspect.getsource(Names.matrix)
    before="if self.read_watch and isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==0x83 and(PREFIX&8191)<=(at&8191)<(PREFIX_END&8191):"
    after="if self.read_watch and isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==0xef and 0x1f98<=(at&8191)<0x1fba:"
    assert source.count(before)==1
    source=source.replace(before,after)
    assert source.count('if not candidate:prefix_reads.extend(m.prefix_reads)')==1
    source=source.replace('if not candidate:prefix_reads.extend(m.prefix_reads)','prefix_reads.extend(m.prefix_reads)')
    space=dict(vars(Names));exec(compile(source,__file__+'::aux-tail-read-watch','exec'),space)
    # Poison only the unexecuted padding. Read watch excludes opcode fetches;
    # the CFG independently proves that no valid auxiliary code fetch enters it.
    poison=bytearray(image);at=Names.off(BANK,START)
    poison[at:at+34]=bytes((73*i+29)&255 for i in range(34))
    observed=space['matrix'](raw,bytes(poison))
    assert observed['actual_native_text_cases']==1010 and observed['old_prefix_data_reads']==0
    grant=json.loads((Names.ROOT/'docs/qa/ui-prg111-grant-1214.json').read_bytes())
    assert any(o['start']==Names.AUX and o['end_exclusive']==END and o['capacity']==192 for o in grant['owners'])
    return dict(evidence_passed=True,granted=False,physical_PRG=BANK,start=START,end_exclusive=END,capacity=34,
        parent_names_envelope=[Names.AUX,END],parent_capacity=192,parent_envelope_unchanged=True,
        exact_preimage=bytes([255]*34).hex(),preimage_SHA256=H(bytes([255]*34)),
        parent_ROM_SHA256=H(raw),names_candidate_SHA256=H(image),names_source_SHA256=H(Path(Names.__file__).read_bytes()),
        source_SHA256=H(Path(__file__).read_bytes()),auxiliary_code_SHA256=H(auxiliary[:used]),
        code_CFG=dict(entry=Names.AUX,end_exclusive=START,bytes=used,heads=len(heads),RTS_exits=sorted(exits),external_typed_SFC_calls=sorted(external),all158_code_bytes_accounted_for=True,fallthrough_to_tail=False,A111_data_memory_heads=[]),
        external_calls='Existing typed76:B979 FmPending,76:BBA0 FmQueueName,66:ACB9 QueueSelectName; their own A-window data is mapped by SFC. Mini/GetSu direct data is in C-window banks66/91, not111.',
        actual_cases=1010,actual_data_reads_all_CPU_window_aliases_of_physical111_tail=0,
        poison_padding_all_native_name_nonname_palette_state_comparisons_pass=True,
        original_music_reader_closure='Inherited exact PRG111 grant: music pool endsBE19; complete typed current producers/readers exclude BE1A..<BFFA. Only this names auxiliary subsequently owns the requested subrange.',
        composition='Names FIRST, nested worker SECOND. Inverse nested worker FIRST, frozen names inverse SECOND. No commutation with the whole192B names writer is claimed.',
        normal_initialized_typed_producer_domain=True,source_only=True,Mesen=False,ROM_files=0)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    q=review(Names.ROM.read_bytes());path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['canonical_aux_tail_release_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CANONICAL_AUX_TAIL_RELEASE '+json.dumps(dict(passed=True,granted=False,start=START,capacity=34,heads=q['code_CFG']['heads'],cases=1010,data_reads=0),separators=(',',':')),flush=True)


if __name__=='__main__':main()
