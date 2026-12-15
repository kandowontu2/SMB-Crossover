"""Bind shared Jay/Steve current cold, bit, failure and ISR qualifications."""
from pathlib import Path
import argparse,json
import compose_jay_steve_cold_bit_reader_1215 as Change
import study_jay_steve_cold_bit_reader_1215 as Study

ROOT=Path(__file__).resolve().parents[2]
SOURCES=('compose_jay_steve_cold_bit_reader_1215.py','study_jay_steve_cold_bit_reader_1215.py',
    'qualify_jay_steve_cold_bit_reader_1215.py','qualify_jay_steve_reader_primitive_1215.py',
    'qualify_jay_steve_cold_reader_faults_1215.py','qualify_jay_steve_cold_reader_isr_1215.py')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Study.T.ROM.read_bytes();image=Change.compose(raw);old,new=Change.inspect(raw),Change.inspect(image)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    stages=[outer[key]for key in('Jay_Steve_cold_bit_reader_1215','Jay_Steve_reader_primitive_1215',
        'Jay_Steve_cold_reader_faults_1215','Jay_Steve_cold_reader_ISR_1215')]
    for q,source in zip(stages,SOURCES[2:],strict=True):
        assert q['passed']and q['source_SHA256']==Change.H((ROOT/'tools/audit'/source).read_bytes())
        assert q['composer_source_SHA256']==Change.H(Path(Change.__file__).read_bytes())
        if 'parent_SHA256'in q:assert(q['parent_SHA256'],q['candidate_SHA256'])==(Change.H(raw),Change.H(image))
    full,primitive,fault,isr=stages
    assert full['study_source_SHA256']==Change.H(Path(Study.__file__).read_bytes())
    assert len(full['rows'])==2 and all(r['cycles_saved']==1752454 and r['no_post_cold_private_reads_or_writes']for r in full['rows'])
    for row in full['rows']:
        assert [p['compare']for p in row['parent']['passes']]==[0,1]==[p['compare']for p in row['candidate']['passes']]
        assert row['parent']['returns'][0]['AXYP_SP']==row['candidate']['returns'][0]['AXYP_SP']
        assert row['parent']['returns'][0]['private'][2]==row['candidate']['returns'][0]['private'][2]
        assert len(row['retired_RAM1_differences'])==40
    assert primitive['cases']==12288
    assert len(fault['faults'])==7 and len(fault['transitions'])==2
    assert all(r['retry_exact']for r in fault['faults'])
    assert any(r['fault']=='second-pass-source-byte'and r['parent']['source_fault_observed']and r['candidate']['source_fault_observed']for r in fault['faults'])
    assert len(isr['rows'])==2 and all(r['reached_cuts']==1098 and r['actual_NMI_executions']==2196 and r['minimum_SP']==164 for r in isr['rows'])
    assert Change.inverse(image)==raw and Change.compose(image)==image and Change.inverse(raw)==raw
    assert(old['packed'],old['decoded'],old['rows'],old['used'])==(new['packed'],new['decoded'],new['rows'],new['used'])
    assert len(new['decoded'])==10855 and new['used']==9780
    assert [(address,size)for address,bank,size in new['rows']if bank==1]==[(0xc000,0x778)]
    at=Change.CHR+371*1024;allowed=set(range(at+0x1e8,at+0x20c))|{at+0xf5,at+0x133,at+0x138}
    for site in Change.COOKIE_SITES:allowed.update(range(site,site+16))
    changes=[i for i,(a,b)in enumerate(zip(raw,image,strict=True))if a!=b]
    assert len(changes)==77 and set(changes)<=allowed
    # Exact current successors consume only carry. Every non-flag X consumer
    # is dominated by X4/8; raw byte and dictionary nibble reads discard any
    # unrelated Value residue from the new private flag reader.
    assert new['carrier'][0x132:0x151]==bytes.fromhex('20ffb9b02020ffb9b008a20820e8b94c51b9a20420e8b94a4a4a4aaabdd7ba')
    assert new['carrier'][0x157:0x164]==bytes.fromhex('a20820e8b98dd4baa20820e8b9')
    assert new['carrier'][0x1ff:0x206]==bytes.fromhex('a20120e8b90a60')
    # Bind all retained paired-header first4 identities, including this new
    # shared version. A full cold pair remains tail-first/magic-last in the
    # unchanged resident code; no other owner identity aliases the new prefix.
    def read(pc,n):
        bank=126 if 0x8000<=pc<0xa000 else 65
        off=16+bank*8192+(pc&8191);return image[off:off+n]
    prefixes=[]
    for index in range(8):
        ptr=read(0xabaf+index,1)[0]|read(0xabb7+index,1)[0]<<8
        prefixes.append(read(ptr,4))
    prefixes.append(read(0xa728,4));assert len(set(prefixes))==9 and prefixes[-1]==bytes.fromhex('aa10200f')
    # Hardware saved P is restored by RTI. Incoming N/Z are dead before the
    # first branch: TXA/TYA/LDA overwrite them at this exact resident ingress.
    # V is unchanged by either reader; C/AX dependence is executed at each cut.
    nmi_at=16+127*8192+0x33c
    assert raw[nmi_at:nmi_at+12]==bytes.fromhex('488a489848ada17d48ad3901')
    binding=dict(source_qualified=True,parent_SHA256=Change.H(raw),candidate_SHA256=Change.H(image),
        source_SHA256=Change.H(Path(__file__).read_bytes()),sources={p:Change.H((ROOT/'tools/audit'/p).read_bytes())for p in SOURCES},
        actual_changes=77,decoder_init_call_actual_changes=38,cookie_actual_changes=39,
        decoder_envelope=dict(physical_CHR=371,offset=0x1e8,bytes=36,init_operand=0xf5,flag_call_operands=[0x133,0x138]),
        three_cookie_views=list(Change.COOKIE_SITES),old_cookie=old['cookie'].hex(),new_cookie=new['cookie'].hex(),all9paired_prefixes_unique=True,
        packet=dict(pages=list(Change.PAGES),wave_tail_page=739,wave_tail_offset=192,capacity=Change.CAPACITY,used=new['used'],
            scatter_blocks=22,decoded_bytes=len(new['decoded']),packed_SHA256=Change.H(new['packed']),decoded_SHA256=Change.H(new['decoded']),
            ReadByte_MapInput_wrap_directcopy_scattertable_bothpasses_literal=True),
        source_cycles_saved_per_owner=1752454,initialized_owners=['JAY MCCRAY','STEVE HERMANN'],
        private_residue='Only the retired RAM1 cold-code bytes and BitsLeft/Flags differ after return; Value and public AXYP/SP are identical. No bit-cell read/write follows cold return through genuine settle+four warm Main calls. Code and cells remain inside the same owned cold kernel, initialized on every cold mount; runtime helper ends before the ring/cold regions.',
        finite_primitive_cases=12288,fail_closed_readback_source_cases=7,clean_full_retries=7,actual_foreign_owner_reload_alternates=[32,64],
        protected_memory_case='Write protection retains the exact prior foreign-owner headers because invalidation is blocked; actual Jay common cold rejectsC0 and no Jay paired prefix is published.',
        actual_busy_NMI_executions=4392,reached_cuts=2196,masked_hardware_IRQ_checks=4392,minimum_SP=164,
        NMI_incoming_NZ='Exact E127E33C ingress overwrites N/Z with TXA/TYA/LDA before its first branch. Reader leaves V unchanged. All saved P bits are restored by actual RTI; transient AX/C independence is executed at every reached cut.',
        interrupt_scope='Both genuine current initialized owner cold contexts, both decode passes and15 actual source-row IDs (0..12,14,15), including all10 compressed stream rows. Actual I=1, no unmasked IRQ execution claim.',
        source_only=True,Mesen=False,ROM_files=0,
        scope='Current initialized typed A696/A6AA shared cold transaction. No arbitrary malformed-ROM/savestate guarantee; no new storage lease; strict local preimages accept disjoint UI/Prince descendants.')
    outer['Jay_Steve_cold_reader_final_1215']=binding;full['source_qualified']=True;full['qualification_binding']='Jay_Steve_cold_reader_final_1215'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('JAY_STEVE_COLD_SOURCE_QUALIFIED '+json.dumps(dict(candidate_SHA256=binding['candidate_SHA256'],changes=77,cycles_saved=1752454,actual_NMIs=4392,minimum_SP=164)),flush=True)


if __name__=='__main__':main()
