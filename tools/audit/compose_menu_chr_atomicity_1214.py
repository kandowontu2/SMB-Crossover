"""Shared busy-CHR guard for initialized character-select/BGM publication.

Only the physical E127 busy call is redirected. The preceding current
Selected/MarioVariant admission and the complete normal NMI remain literal.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json

H=lambda b:sha256(b).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
GRANT=ROOT/'docs/qa/bgm-ui-grants-1214.json'
BANK,HOOK,START,END=127,0xe372,0xe4f0,0xe4ff
OLD_HOOK=bytes.fromhex('209280')
NEW_HOOK=bytes.fromhex('20f0e4')
OLD=bytes.fromhex('2424241c181911120a241c0c1b1818')
CODE=bytes.fromhex('ad07734902f007490af0034c928060')
off=lambda b,pc:16+b*8192+(pc&8191)
assert len(OLD)==len(CODE)==END-START==15

def allocation():
    q=json.loads(GRANT.read_bytes());fixed=q['fixed_names']
    assert q['granted']and fixed['physical_PRG']==BANK
    assert any((r['start'],r['end_exclusive'],r['capacity'])==(START,END,15)for r in fixed['assigned'])
    return fixed

def transform(raw,reverse=False):
    raw=bytes(raw);allocation()
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    assert raw[off(126,0x85a5):off(126,0x85a5)+13]==bytes.fromhex('ad0260d006ad0a73c902603860'), 'Keep actual native0/MarioVariant busy admission'
    assert raw[off(BANK,HOOK-5):off(BANK,HOOK)]==bytes.fromhex('20a585b003'), 'Genuine E127 busy-only caller'
    out=bytearray(raw)
    for pc,before,after in((HOOK,OLD_HOOK,NEW_HOOK),(START,OLD,CODE)):
        if reverse:before,after=after,before
        at=off(BANK,pc);actual=raw[at:at+len(before)]
        if actual==after:continue
        assert actual==before,('Exact busyCHR owned preimage',hex(pc),actual.hex(),before.hex())
        out[at:at+len(before)]=after
    assert out[off(BANK,0xe4e2):off(BANK,START)]==raw[off(BANK,0xe4e2):off(BANK,START)], 'Remote-copy leaf literal'
    assert out[1048592:]==raw[1048592:]
    return bytes(out)

def compose(raw):return transform(raw)
def inverse(raw):return transform(raw,True)

def leaf(raw):
    """All byte states/physical flags; four reload values after originalLDA.

    Tailcalling the exact original8092 with identical machine state after
    its firstLDA establishes the rest of the non-menu ABI without copying
    or reimplementing the mapper publisher.
    """
    from py65.devices.mpu6502 import MPU
    assert raw[off(126,0x8092):off(126,0x8092)+3]==bytes.fromhex('ad4601')
    m=[0]*65536;m[START:END]=CODE;m[0x8092:0x8095]=[0xad,0x46,1]
    cpu=MPU(memory=m);cases=0;skip=0;maximum=0
    for state in range(256):
        m[0x7307]=state
        for bits in range(64):
            flags=0x30|(bits&15)|((bits&0x30)<<2)
            for reload in(0,1,128,255):
                m[0x146]=reload;cpu.pc=START;cpu.sp=224;cpu.a,cpu.x,cpu.y,cpu.p=83,71,109,flags;cpu.processorCycles=0
                cpu.stPushWord(0x5aff);frame=bytes(m[0x1df:0x200]);before=bytes(m)
                for steps in range(12):
                    if cpu.pc in(0x5b00,0x8092):break
                    cpu.step()
                else:raise AssertionError(('Guard leaf bound',state,hex(cpu.pc)))
                assert cpu.x==71 and cpu.y==109 and bytes(m)==before and bytes(m[0x1df:0x200])==frame
                assert cpu.p&0x7d==flags&0x7d,('C/V/D/I/BU retained',state,flags,cpu.p)
                if state in(2,8):
                    assert(cpu.pc,cpu.sp,cpu.a,cpu.p&0x82)==(0x5b00,224,0,2)
                    skip+=1
                else:
                    assert(cpu.pc,cpu.sp)==(0x8092,222)
                    cpu.step()
                    expected=(flags&~0x82)|(2 if reload==0 else 0)|(reload&128)
                    assert(cpu.pc,cpu.sp,cpu.a,cpu.x,cpu.y,cpu.p)==(0x8095,222,reload,71,109,expected),('Original helper reentryAXYP',state,flags,reload)
                maximum=max(maximum,cpu.processorCycles);cases+=1
    return dict(passed=True,cases=cases,all256_menu_state_bytes=True,all64_physical_flags=True,
        reload_samples=[0,1,128,255],skip_cases=skip,non_menu_cases=cases-skip,no_memory_writes=True,
        normal_helper_reentry='All non2/8 states tailcall exact8092; after its source-boundLDA0146, rawAXYP/SP/livecallerframe are identical. Original normalNMI and126:85A5 remain literal.',
        proof_scope='Leaf classification and public nonmenu reentry. The genuine current interruptedMini/audio/finalpublication test is separate.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=ROM.read_bytes();image=compose(raw);assert inverse(image)==raw and compose(image)==image
    q=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),grant_SHA256=H(GRANT.read_bytes()),
        physical_PRG=BANK,hook_PC=HOOK,hook_before=OLD_HOOK.hex(),hook_after=NEW_HOOK.hex(),
        guard_PC=START,guard_end_exclusive=END,guard=CODE.hex(),guard_before=OLD.hex(),
        changed_bytes=sum(x!=y for x,y in zip(raw,image)),
        contract='Actual E127 busy-only call after current126:85A5 admits native0/MarioVariant<2. MenuState2 or8 retains hardwareCHR/reload until complete normalNMI. Other states tailcall the exact original8092; XORs preserveC/V/D/I, and8092 overwritesA/N/Z.',
        pending='Actual current Mini cut/audio and exhaustive nonmenu leaf proof recorded separately; native physical scheduling and visual checks remain root-owned.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['menu_chr_atomicity_component_1214']=q
    q['public_leaf']=leaf(raw)
    actual=outer.get('character_select_atomicity_1214',{})
    if actual.get('source_model_candidate_SHA256')==H(image)and actual.get('source_qualified'):
        cuts=[r for row in actual['rows'].values()for r in row['bad_old_busy_cuts']]
        assert any(row['final_selected']==41 and row['bad_old_busy_cuts']for row in actual['rows'].values())
        q.update(source_qualified=True,actual_cut_evidence='character_select_atomicity_1214',actual_cut_source_SHA256=actual['source_SHA256'],
            genuine_actual_bad_cuts=len(cuts),native_qualified=False,pending='Root native physical scheduling/visual controls; all505 naturalbaseline samples did not reproduce the source-admitted phase race.')
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print(json.dumps(q,separators=(',',':')))

if __name__=='__main__':main()
