"""Source-owned aliases for four live duplicate blank CHR pages.

No ROM is emitted. The plan patches only the CV3 page constructor, one
Parodius special table pair and the authenticated Ex cold descriptor. It
does not change the common publisher, Sunny's archive or any CHR payload.
The executable tests poison the retired physical pages in memory and compare
the actual constructors/publisher and complete Ex cold copy/verify worker.
"""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
import run_sound_menu_current_1130 as Native

ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
PIN='744aed5c5e2e066e4c4d30d62bdd64f2ed891e6385e33e1bbcd3deb716c8f16b'
OUT=ROOT/'build/music-blanks-1213/receipt.json'
CHR=1048592
TARGETS=(519,523,735,846)
ALIASES={519:512,523:512,735:512,846:21}
LEDGER=ROOT/'build/mini-mario-owner-1103-v15/carrier-audit-v16.json'
LEDGER_SHA='beaef6513ec8471a60d254daacbf30808b6090cf177a378647801c9be98dac01'
PRIOR=ROOT/'docs/qa/celeste-chr-tail-current-1212.json'
LEASES=ROOT/'docs/qa/celeste-chr-tail-leases-current-1212.json'
H=lambda raw:sha256(raw).hexdigest()
off=lambda bank,pc:16+8192*bank+(pc&8191)
at=lambda raw,bank,pc,n:raw[off(bank,pc):off(bank,pc)+n]
page=lambda raw,n:raw[CHR+1024*n:CHR+1024*(n+1)]


@lru_cache(None)
def cv3_code():
    return assemble('''
Cv3Variant=$5fe7
CurrentBankC=$7da1
.segment "BANK_SELECT"
Cv3BlankBankSelect:
 lda #$d3
 ldx Cv3Variant
 cpx #3
 bne Cv3BlankBankReady
 lda #$d5
Cv3BlankBankReady:
 sta CurrentBankC
 sta $5116
 jmp $abe8
Cv3BlankSecondLo:
 .byte 0,9,0
.segment "SECOND_PAGE"
 ldx Cv3Variant
 lda Cv3BlankSecondLo-1,x
 nop
''',{'BANK_SELECT':(0xabc7,33),'SECOND_PAGE':(0xac03,7)})


def plan(raw):
    """Five exact source-owned patches; usable with disjoint compositions."""
    assert len(raw)==2097168
    p=cv3_code();rows=[]
    def put(bank,pc,before,after,role):
        assert at(raw,bank,pc,len(before))==before,(role,bank,hex(pc))
        assert len(before)==len(after)
        rows.append(dict(bank=bank,PC=pc,offset=off(bank,pc),before=before,after=bytes(after),role=role))
    put(84,0xabc7,bytes.fromhex('ade75fc903d0034cdeaba9d38da17da9d38d16514ce8aba9d58da17da9d58d1651'),
        p['images']['BANK_SELECT'].ljust(33,b'\xea'),
        'CV3 equivalent bank selection funds source-owned 3-byte blank-page lookup')
    put(84,0xac03,bytes.fromhex('ade75f0a186905'),p['images']['SECOND_PAGE'],
        'CV3 Grant/Alucard second weapon pages519/523 to blank512; Sypha521 literal')
    put(77,0xad10,b'\x4e',b'\x15','Parodius current packed pool17 special page846 to blank21 low')
    put(77,0xad22,b'\x03',b'\x00','Parodius current packed pool17 special page846 to blank21 upper')
    put(123,0xafe3,b'\xdf\x02',b'\x00\x02','Authenticated Ex descriptor row7 page735 to blank512')
    return tuple(sorted(rows,key=lambda r:r['offset']))


def apply(raw,records=None,reverse=False):
    out=bytearray(raw)
    for r in records if records is not None else plan(raw):
        before,after=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        assert out[r['offset']:r['offset']+len(before)]==before,r['role']
        out[r['offset']:r['offset']+len(after)]=after
    return bytes(out)


def source_domains(raw,image,bundle):
    assert H(LEDGER.read_bytes())==LEDGER_SHA
    prior=json.loads(PRIOR.read_bytes());leases=json.loads(LEASES.read_bytes())
    assert H(PRIOR.read_bytes())=='b0f5609dbcdd22b0836d3e3bb4410d6efc95810576b57bcff71e8bfe592c43c0'
    assert H(LEASES.read_bytes())=='1845e3ca905143abc76f4832f9f217845ddcc4cfed555059513f9a80e90bc603'
    assert prior['local_render_checks_passed'] and leases['passed']
    old=json.loads(LEDGER.read_bytes());domains=dict(old['exact_finite_domains'])
    hits={name:sorted(set(values)&set(TARGETS))for name,values in domains.items()if set(values)&set(TARGETS)}
    assert hits=={'CV3 weapons':[519,523],'CV3 nonzero alternates weapons':[519,523],
        'Parodius Special':[846],'ExMapRow current cold source':[735],
        'Current shared Ex common descriptor':[735]},hits
    tables=[];changed=[]
    for row in old['current_table_bindings']:
        good=H(raw[row['offset']:row['offset']+row['bytes']])==row['SHA256']
        (tables if good else changed).append(row['name'])
    assert len(tables)==44 and set(changed)==set(prior['typed_keepers']['changed_tables_source_rebound'])
    # The changed legacy tables do not contain any of these four targets.
    # Their current source domains are taken from the independently executed
    # prior rebinding and their current selector/table bytes are checked below.
    for row in prior['typed_keepers']['current_authority']['changed_tables_rebound'].values():
        if 'pages'in row:assert not set(row['pages'])&set(TARGETS)
    # Current Celeste tables/one-window publisher and body records are literal.
    W=Native.E.W
    cp=W.location(bundle,'CmDraw');body=bytes.fromhex(prior['typed_keepers']['actual_CmDraw_changed_body_hex'])
    assert raw[cp:cp+len(body)]==body
    banks=raw[W.location(bundle,'CmArtBanks'):W.location(bundle,'CmArtBanks')+26]
    assert list(banks)==prior['typed_keepers']['actual_Celeste_frame_bank_values'] and set(banks)=={0,1,2}
    assert not {740+n for n in banks}&set(TARGETS)
    # Sunny's current body source and renderer remain the four original pages.
    assert set(at(raw,94,0xd18c,35))=={212,213,214,215}
    assert at(raw,81,0xb586,35).hex()==prior['Sunny_tail_negative']['current_Draw_hex']
    assert set(range(724,728)).isdisjoint(TARGETS)
    # Current installed Sunny music archive has its own granted range.
    archive=raw[CHR+743*1024:CHR+756*1024]
    assert H(archive[:13243])=='4f1ff4247380bc8e7e93b7b6e1c517c1c2e8733dd8a0d9cd11f5269a12e6f8ba'
    assert archive==image[CHR+743*1024:CHR+756*1024]
    # All current source-loader descriptors are rebound, including Ex's row7.
    descriptor_rows=leases['current_shared_descriptors']['owners37_43']
    assert descriptor_rows[0]['owner']==37 and descriptor_rows[0]['immutable_PC']==0xafd2
    for row in descriptor_rows:
        blob=bytes.fromhex(row['bytes'])
        assert at(raw,row['immutable_bank'],row['immutable_PC'],len(blob))==blob
        if row['owner']!=37:assert set(row['pages']).isdisjoint(TARGETS)
    ex=at(raw,123,0xafd2,19)
    assert ex==bytes.fromhex('080620d802d902da02db02dc02dd02de02df02')
    assert raw[16:CHR].count(ex)==1
    ex_after=at(image,123,0xafd2,19)
    assert ex_after[:-2]==ex[:-2] and ex_after[-2:]==b'\x00\x02'
    assert at(raw,65,0xaf03,30)==bytes.fromhex('38e925c907b017aabd91ab8506bd98ab8507bdafab8508bdb7ab85093860')
    assert at(raw,65,0xab91,1)==b'\xd2' and at(raw,65,0xab98,1)==b'\xaf'
    return dict(passed=True,prior_source_domains=hits,current_table_bindings=54,
        exact_current_tables=44,changed_legacy_table_names=changed,
        old_ExMapRow_domain_is_conservative=True,current_authenticated_Ex_descriptor_PC=0xafd2,
        all_other_current_shared_descriptors_disjoint=True,
        Celeste_body_pages=[740,741,742],Sunny_body_pages=[724,725,726,727],
        Sunny_music_archive_pages=list(range(743,756)),Sunny_archive_13243B_and_reserved_tail_literal=True,
        current_Sunny_archive_payload_SHA256=H(archive[:13243]),
        current_Sunny_reserved_13312B_SHA256=H(archive),
        scope='Inherited typed normal initialized source producers, current table/descriptor and named caller rebinding; not arbitrary corrupted tuples, detached callbacks or old savestates.')


def source_cpu(raw,image,bundle):
    N,W=Native.E.N,Native.E.W
    def memory(code,bank):
        m=N.Bus(dict(bundle,raw=code));m.raw_page(1,128|bank);N.put(m,CurrentBank=128|bank)
        W.clear_logs(m);return m
    def cpu(m,pc,p,x=0,y=0):
        c=N.NesMPU(memory=m,pc=pc);c.p,c.a,c.x,c.y,c.sp=p,83,x,y,224;c.stPushWord(0x5aff);return c
    def run(c,stop,bound=10000):
        for _ in range(bound):
            if c.pc==stop:return
            assert c.memory[c.pc],('Alias CPU BRK',hex(c.pc));c.step()
        raise AssertionError(('Alias CPU bound',hex(c.pc)))
    def regs(c):return(c.a,c.x,c.y,c.p,c.sp)
    def state(m,except_ram=()):
        return(bytes(m[:0x100]),bytes(m[i]if i not in except_ram else 0 for i in range(0x147,0x17b)),bytes(m[0x200:0x800]),
            bytes(m[i]if i not in except_ram else 0 for i in range(0x5c00,0x8000)),
            tuple(map(bytes,m.ram)),tuple(m.rawtags))
    cv3_pairs=pn_pairs=0;pages_observed=Counter()
    for variant in (1,2,3):
        for flags in range(256):
            ms=[memory(code,84)for code in(raw,image)];cs=[]
            for m in ms:
                N.put(m,Cv3Variant=variant)
                cs.append(cpu(m,0xabc7,flags,x=(flags*17+variant)&255,y=(flags*53)&255))
            for c in cs:run(c,0xabf1)
            assert regs(cs[0])==regs(cs[1]) and state(ms[0])==state(ms[1])
            assert ms[0].writes==ms[1].writes
            for c in cs:run(c,0xac20)
            assert regs(cs[0])==regs(cs[1]),('CV3 final registers',variant,flags,regs(cs[0]),regs(cs[1]))
            old=517+2*variant;new=ALIASES.get(old,old)
            assert ms[0][0x14c]+256*(ms[0][0x73e5]&3)==old
            assert ms[1][0x14c]+256*(ms[1][0x73e5]&3)==new
            # FarCall's saved input A is the intentionally aliased low page.
            # Every subsequent typed FarCall writes this operand before use;
            # it is not claimed literal at this intermediate setup boundary.
            assert ms[0][0x16a]==old&255 and ms[1][0x16a]==new&255
            assert state(ms[0],(0x14c,0x16a))==state(ms[1],(0x14c,0x16a))
            for m in ms:N.invoke(m,'X5PublishChr')
            assert ms[0].chr_latches[5]==old and ms[1].chr_latches[5]==new
            assert ms[0][0x16a]==ms[1][0x16a]
            assert page(raw,old)==page(image,new)
            assert ms[0].chr_latches[:5]+ms[0].chr_latches[6:]==ms[1].chr_latches[:5]+ms[1].chr_latches[6:]
            cv3_pairs+=1;pages_observed['CV3 '+str(old)+'->'+str(new)]+=1
    for pool in range(18):
        for flags in range(256):
            ms=[memory(code,77)for code in(raw,image)]
            for m in ms:N.put(m,PnPool=pool)
            outs=[N.invoke(m,'PnPublish',p=flags)for m in ms]
            assert tuple(outs[0][k]for k in('A','X','Y','P'))==tuple(outs[1][k]for k in('A','X','Y','P'))
            assert state(ms[0],(0x14d,0x73e6))==state(ms[1],(0x14d,0x73e6))
            for m in ms:N.invoke(m,'X5PublishChr')
            old=ms[0].chr_latches[6];new=ms[1].chr_latches[6]
            assert new==ALIASES.get(old,old) and page(raw,old)==page(image,new)
            assert ms[0].chr_latches[:6]+ms[0].chr_latches[7:]==ms[1].chr_latches[:6]+ms[1].chr_latches[7:]
            pn_pairs+=1;pages_observed['Parodius '+str(old)+'->'+str(new)]+=1
    # Complete current trusted Ex cold clear/copy/verify, not only a mapper leaf.
    ms=[memory(code,123)for code in(raw,image)]
    for m in ms:
        m.ram[2][:]=bytes([0xa5])*8192;m.ram[3][:]=bytes([0x5a])*8192
        m[6],m[7]=0xd2,0xaf
    cs=[cpu(m,0xaf40,0x65)for m in ms]
    for c in cs:run(c,0x5b00,300000)
    assert regs(cs[0])==regs(cs[1]) and cs[0].p&1
    assert tuple(map(bytes,ms[0].ram))==tuple(map(bytes,ms[1].ram))
    assert state(ms[0])==state(ms[1])
    assert ms[0].ppu_reads==ms[1].ppu_reads
    assert ms[0].chr_latches[3]==735 and ms[1].chr_latches[3]==512
    assert ms[0].ppu_log==ms[1].ppu_log
    return dict(passed=True,CV3_all3_valid_variants_all256_incoming_P_pairs=cv3_pairs,
        CV3_first_FarCall_seam_full_AXYP_SP_RAM_and_ordered_writes_exact=True,
        CV3_final_setup_AXYP_SP_exact_window5_low_and_saved_FarCall_input_A_change=True,
        CV3_saved_input_operand_016A_overwritten_by_next_typed_FarCall=True,
        Parodius_all18_pools_all256_incoming_P_pairs=pn_pairs,
        Parodius_final_AXYP_exact_only_pool17_window6_low_upper_changes=True,
        actual_common_publisher_executed_every_pair=True,actual_page_pairs=dict(pages_observed),
        Ex_complete_8row_cold_clear_copy_verify=dict(passed=True,source_bytes=8192,
            PPU_reads=ms[0].ppu_reads,all32KiB_physical_WRAM_bytes_exact=True,
            final_AXYP_SP_exact=True,final_source_map=[735,512],PPU_write_stream_exact=True))


def main():
    raw=ROM.read_bytes();assert H(raw)==PIN
    records=plan(raw);image=apply(raw,records);assert apply(image,records,True)==raw
    assert raw[CHR:]==image[CHR:]
    blank=bytes(1024);assert page(raw,21)==page(raw,512)==blank
    for target,alias in ALIASES.items():assert page(raw,target)==page(raw,alias)==blank
    # Prove executable readers against deliberately nonblank retired storage.
    poisoned=bytearray(image)
    for target in TARGETS:poisoned[CHR+target*1024:CHR+(target+1)*1024]=bytes([target&255])*1024
    bundle=Native.E.W.Symbols.bundle()
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,
        parent_SHA256=H(raw),alias_only_SHA256=H(image),inverse_exact=True,
        CHR_payload_unchanged=True,aliases=ALIASES,retired_storage_bytes=4096,
        allocation_granted=False,poisoned_retired_page_source_tests=True)
    q['source_domains']=source_domains(raw,image,bundle)
    q['CPU']=source_cpu(raw,bytes(poisoned),bundle)
    q['journal']=[{k:v.hex()if isinstance(v,bytes)else v for k,v in row.items()}for row in records]
    q['bindings']={str(p.relative_to(ROOT)):H(p.read_bytes())for p in(Path(__file__),LEDGER,PRIOR,LEASES,
        ROOT/'src/cv3_core.s',ROOT/'src/cv3_draw.s',ROOT/'src/parodius_render.s',
        ROOT/'src/parodius_art.inc',ROOT/'docs/qa/music-resource-map-1212.md')}
    q.update(passed=True,scope='Initialized source-owned CV3/Parodius page constructors and authenticated shared Ex cold descriptor. Native Mesen, IRQ insertion, final storage grant and delivery remain root-owned. No shared publisher alias or CHR rewrite is installed.')
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_BLANKS PASS 519/523/735->512,846->21; 4096B conditional source storage',flush=True)


if __name__=='__main__':main()
