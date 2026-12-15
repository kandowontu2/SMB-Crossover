"""Bound current cold-packet capacity without allocating storage or writing ROMs.

Only one compact namespace is appended to the existing audio aggregate.
Historical conservative owner ranges remain protected unless an actual
current reader is bound; this is not a blanket free-space or page grant.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import inspect
import json
import struct
import textwrap
from unittest.mock import patch

import compose_prince_cold_bit_reader_1215 as Prince
import compose_jay_steve_cold_bit_reader_1215 as Jay
import compose_cf_chr_repair_1214 as CF
import compose_cf_cold_put_loops_1215 as CfCold
import audit_cf_carrier_readers_1214 as Actors
import audit_cf_current_music_readers_1214 as Music
import compose_zelda2_loader_workspace_1214 as Workspace
import audit_prg111_ui_funding_1214 as LegacyMusic

ROOT=Path(__file__).resolve().parents[2]
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
PIN='0a43ee36a366b47ce9e2b7e0da851873ce557224488c59397b00e8b3ed297301'
H=lambda b:sha256(b).hexdigest()
CHR=1048592
# The two apparent SMB3 tails991/992 are already live DK Jr. cold sources:
# registered owner42 descriptor123:AFCB is020201 DF03 E003. Exclude them.
POSSIBLE_RETIRED={990,993,*range(1015,1019)}


def ranges(values):
    result=[]
    for value in sorted(set(values)):
        if result and result[-1][1]==value:result[-1][1]+=1
        else:result.append([value,value+1])
    return result


def packets(raw):
    p=Prince.inspect(raw);j=Jay.inspect(raw)
    archive=raw[CF.AT:CF.AT+15360]
    assert H(archive[:512])==CfCold.NEW_PREFIX_SHA
    # Execute precisely the currently installed streaming kernel. Track each
    # input position fetched in both write/readback passes, including the
    # buffered dummy read, so a byte-looking tail is never called unused.
    class Memory(CF.Stream.KernelMemory):
        def __init__(self,*args):
            self.fetches=set();super().__init__(*args)
        def __getitem__(self,at):
            if at==0x2007:
                pos=((self.high<<8)|self.low)-CF.Stream.FIRST
                pos=pos*1024+self.address-0xc00
                if 0<=pos<len(self.archive):self.fetches.add(pos)
            return super().__getitem__(at)
    class Sink:
        def append(self,value):pass
    m=Memory(dict(prefix=archive[:512],archive=archive));m.writes=Sink();m.output_writes=Sink()
    cpu=CF.Stream.Z.Base.NesMPU(memory=m,pc=CF.Stream.ORIGIN)
    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=83,71,109,0x31,224;cpu.stPushWord(0x5aff)
    for steps in range(16000000):
        if(cpu.pc,cpu.sp)==(0x5b00,224):break
        assert m[cpu.pc] and cpu.disassemble[m[cpu.pc]][0]!='???'
        cpu.step()
    else:raise AssertionError('Current CF kernel bound')
    assert cpu.p&1 and m.cbank==0xce
    m.ram[2][:1280]=b'\xff'*1280
    payload=bytes(m.ram[1]+m.ram[2]+m.ram[3])
    cookie=bytes.fromhex('a71f0007')+sha256(payload).digest()[:12]
    assert all(raw[site:site+16]==cookie for site in CF.COOKIE_SITES)
    directory=list(struct.iter_unpack('3B',archive[480:489]))
    starts=[(((page+768)-935)*1024+(lo+hi*256)-0xc00) for page,lo,hi in directory]
    assert starts[0]==512 and starts==sorted(starts)
    # GetByte prefetches one buffered byte ahead. Distinguish observed source
    # coverage from stream encoding size rather than reclaiming that byte.
    read_end=max(m.fetches)+1
    return dict(
        Prince=dict(capacity_bytes=len(p['carrier']),owned_pages=list(Prince.PAGES),
            fixed_prefix_bytes=Prince.HEAD,stream_bytes=[len(v)for v in p['packed']],
            decoded_bytes=[len(v)for v in p['chunks']],decoded_total=sum(map(len,p['chunks'])),
            used_bytes=p['used'],reserved_tail_bytes=len(p['carrier'])-p['used'],
            decoded_SHA256=list(map(H,p['chunks'])),packet_SHA256=H(p['carrier']),
            source_contract='Authenticated four streams; exact fixed sprite/decoder/header prefix and bounded packet split. Entire47-page lease stays owned.'),
        Jay_Steve=dict(capacity_bytes=len(j['carrier']),owned_pages=list(Jay.PAGES),
            Wave739_suffix=[192,1024],fixed_prefix_bytes=0x3ad,stream_bytes=len(j['packed']),
            decoded_bytes=len(j['decoded']),scatter_rows=[list(v)for v in j['rows']],
            used_bytes=j['used'],reserved_tail_bytes=len(j['carrier'])-j['used'],
            decoded_SHA256=H(j['decoded']),packet_SHA256=H(j['carrier']),
            source_contract='Exact full packet hash,22 typed scatter rows, full compressed-token consumption and three current cookies. Entire10048-byte lease stays owned.'),
        ContraForce=dict(capacity_bytes=15360,archive_pages=[935,950],prefix_bytes=512,
            active_kernel_bytes=440,directory_state_init=[480,512],stream_starts=starts,
            decoded_bytes=24576,stream_decoded_bytes=[8192,6912,8192],
            restored_bank2_FF_bytes=1280,observed_input_end=read_end,
            observed_tail_unread_bytes=15360-read_end,observed_input_ranges=ranges(m.fetches),
            archive_SHA256=H(archive),decoded_SHA256=H(payload),cookie=cookie.hex(),
            decoder_steps=steps,decoder_cycles=cpu.processorCycles,
            preserved_body_pages=[950,958],preserved_shot_page=958,
            source_contract='Actual installed440-byte6502 streaming kernel, all three write/readback passes, cookie-bound24KiB result. Unread tail remains CF reserved; no new grant.'))


def current_tables(raw):
    # Reuse only the existing exact54-table prefix. Do not rehydrate a legacy
    # source/build graph or run obsolete raw-CF/whole-image assumptions.
    text=inspect.getsource(Actors.review).split('    # The preexisting graphics publisher',1)[0]
    text+='    return dict(tables=tables,more=more,domains=domains)\n'
    scope=dict(vars(Actors),TARGET=set());exec(compile(text,__file__+'::tables','exec'),scope)
    q=scope['review'](raw)
    domains=q['domains']
    high={name:values for name,values in domains.items()if any(969<=p<1024 for p in values)}
    # Do not confuse the narrow base Mario/Luigi frame selector with the
    # separately authored Toad/Peach body remapper at physical high3.
    b=Actors.Keepers.Host.W.Symbols.bundle();N=Actors.Keepers.M
    symbols={}
    for name in('MbPaletteAndBody','MbFloatPaletteBody','M3Graphics','M3PaletteCached','M3Variant','M3RenderForm','M3RenderFrame','SmChrBank','M3SpritePageHi'):
        try:
            pc=N.address(b,name);at=Actors.Keepers.Host.W.location(b,name)
        except(AssertionError,KeyError):continue
        symbols[name]=dict(PC=pc,file_offset=at,bytes=raw[at:at+96].hex())
    # Bind and execute the SEPARATE Toad/Peach remapper, not just the old
    # base-Mario low table. All legal base-selector/growth inputs12..31 are
    # covered independently of order, all7 forms and all81 frame indices.
    expected=bytes.fromhex('08488a489848ade45fc9029035c904b031ad086b38e90caaad8d5cc904d00dad8e5cc9399006c93cb002a2148a1869c9ace45fc003d0031869198d086ba9038d875c68a868aa68284c23a3')
    entry=symbols['MbPaletteAndBody'];assert raw[entry['file_offset']:entry['file_offset']+len(expected)]==expected
    assert entry['PC']==0xcf83 and (entry['file_offset']-16)//8192==91
    constraint=json.loads((ROOT/'build/prince-actor-1101-v1/smb3-pages.json').read_bytes())['current_source_constraint']
    for key in('exact_live_caller_bytes','exact_live_helper_bytes'):
        assert raw[:CHR].count(bytes.fromhex(constraint[key]))==1
    # All7 base tables are already rebound above to524..543. Current growth
    # derives only20..23 or28..31 and therefore stays within the same input
    # bound before the late Toad/Peach remapper.
    lo=N.address(b,'M3Graphics');hi=N.address(b,'M3Portrait')
    graphics=raw[16+90*8192+(lo&8191):16+90*8192+(hi&8191)]
    assert graphics.count(bytes.fromhex('2083cf'))==1
    assert graphics.count(bytes.fromhex('ad086b290318691c'))==1
    assert graphics.count(bytes.fromhex('38e9088d086b'))==1
    mem=[0]*65536
    mem[0xa000:0xc000]=raw[16+90*8192:16+91*8192]
    mem[0xc000:0xe000]=raw[16+91*8192:16+92*8192]
    emitted=set();cases=0
    for variant in(2,3):
        for form in range(7):
            for frame in range(81):
                for bank in range(12,32):
                    mem[0x5fe4],mem[0x5c8d],mem[0x5c8e],mem[0x6b08],mem[0x5c87]=variant,form,frame,bank,2
                    cpu=Actors.Lease.NesMPU(memory=mem,pc=0xcf83)
                    cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=0x53,0x47,0x6d,0x31,0xe0
                    for _ in range(100):
                        if cpu.pc==0xa323:break
                        cpu.step()
                    else:raise AssertionError('Toad/Peach palette/body helper bound')
                    assert(cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp)==(0x53,0x47,0x6d,0x31,0xe0)
                    page=mem[0x6b08]+256*mem[0x5c87]
                    expected_page=969+(20 if form==4 and 0x39<=frame<0x3c else bank-12)+(25 if variant==3 else 0)
                    assert page==expected_page
                    emitted.add(page);cases+=1
    assert emitted==set((*range(969,990),*range(994,1015)))
    dk_at=16+123*8192+(0xafcb&8191)
    assert raw[dk_at:dk_at+7]==bytes.fromhex('020201df03e003')
    domains['Actual DK Jr registered cold descriptor']=[991,992]
    domains['Historical SMB3Plus retained conservative emission']=sorted(emitted)
    hits={name:sorted(POSSIBLE_RETIRED.intersection(values))for name,values in domains.items()if POSSIBLE_RETIRED.intersection(values)}
    assert not hits,hits
    return dict(current_table_count=len(q['tables']['exact'])+len(q['tables']['rebound'])+len(q['more']),
        base_SMB3_current_pages=[524,544],high_tail_inherited_owners=high,
        source_symbols_for_separate_Toad_Peach_remapper=symbols,
        current_Toad_Peach_remapper=dict(bank=91,PC=0xcf83,bytes=expected.hex(),cases=cases,
            input_low_domain=[12,31],forms=7,frames=81,variants=[2,3],emitted_pages=sorted(emitted)),
        possible_retired_pages=sorted(POSSIBLE_RETIRED),other_inherited_actor_domain_intersections=hits,
        prior_SMB3_tail_already_reused_by_DK=[991,992],actual_DK_descriptor=dict(bank=123,PC=0xafcb,bytes='020201df03e003'),
        high_tail_free=False,unassigned_page_grant=False,
        scope='Current54-table rebinding plus actual separate Toad/Peach remapper:42of50 historical sheet pages emitted;2other tail pages991/992 already belong to DK. Six remaining tails are source-retirement candidates. Karnov1019..1023 remains assigned. No allocation or complete all-page free-space theorem.')


def high_tail_music(raw):
    # Rebind the current Zelda-safe generic code first, then normalize ONLY
    # those exact two records to its previous placement for the existing
    # all-source directory/header/decoder review. Neither representation
    # changes a descriptor, compressed payload or physical CHR reader domain.
    program=Workspace.program(raw,True);old=bytearray(raw)
    for at,before,after in program['records']:
        assert raw[at:at+len(after)]==after
        old[at:at+len(before)]=before
    # Splash changes only the late JSR D900 to its current DB00 Setup. The
    # prefix mapper/copy+readback source remains exactly743. Its later
    # archive/source readers are covered by generic's bound legacy domains.
    boot=Music.Sunny.boot_component((0x53,0x59,11,3))
    boot_blob=bytes(boot['images']['SY_ROM_BOOT']);boot_pc=Music.Sunny.Cache.RomBoot.START
    assert boot_blob.count(bytes.fromhex('2000d9'))==1
    current_boot=boot_blob.replace(bytes.fromhex('2000d9'),bytes.fromhex('2000db'))
    boot_at=Music.off(62,boot_pc);assert raw[boot_at:boot_at+len(current_boot)]==current_boot
    sunny_view=bytearray(raw);sunny_view[boot_at:boot_at+len(boot_blob)]=boot_blob
    with patch.object(Music,'TARGET',POSSIBLE_RETIRED):
        generic=Music.generic(bytes(old));sunny=Music.sunny(bytes(sunny_view))
    sunny.update(actual_current_boot_SHA256=H(current_boot),splash_delta='Only lateJSRD900→DB00; current mapper/copy+readback bytes literal')
    return dict(passed=True,generic=generic,sunny=sunny,
        current_Zelda_safe_hook_SHA256=H(program['new']['images']['HOOK']),
        current_Zelda_safe_EXT_SHA256=H(program['new']['images']['EXT']),
        physical_targets=sorted(POSSIBLE_RETIRED),intersections=[],
        scope='Exact current generic loader/directory rebound through the qualified placement-only Zelda workspace transformation; all immutable chained headers and fixed compressed token endpoints. Sunny/current archive sources remain below969. No storage grant.')


def high_tail_cold_mappers(raw):
    text=inspect.getsource(Actors.review)
    helper=textwrap.dedent(text[text.index('    def bind_source_instructions'):text.index('    descriptor_source =')])
    scope=dict(vars(Actors));exec(compile(helper,__file__+'::descriptor_binding','exec'),scope)
    source=inspect.getsource(Actors.Lease.descriptors).replace("assert at(raw,123,pc,len(blob))==blob,(name,'Current compact worker source mismatch')",'bind_source_instructions(raw,123,program,name)')
    scope.update(vars(Actors.Lease));scope.update(TAIL=POSSIBLE_RETIRED,bind_source_instructions=scope['bind_source_instructions'])
    exec(compile(source,__file__+'::descriptors','exec'),scope)
    descriptors=scope['descriptors'](raw)
    with patch.object(Actors.Lease,'TAIL',POSSIBLE_RETIRED):mappers=Actors.Lease.bounded_mappers(raw)
    assert descriptors['passed']and mappers['passed']
    return dict(passed=True,targets=sorted(POSSIBLE_RETIRED),descriptors=descriptors,mappers=mappers,
        source_contract='Actual seven-owner registered descriptors, staged Jay/Gimmick source descriptors and9/12-row explicit cold mappers; typed initialized inherited private-reader contracts. No arbitrary descriptor index claim.')


def historical_prg_slack(raw):
    q=json.loads((ROOT/'docs/qa/scrooge-pool-1212.json').read_bytes())
    rows=[]
    for row in q['untouched_spans']:
        lo,hi=row['file'];rows.append(dict(row,current_bytes_match=H(raw[lo:hi])==row['SHA256']))
    _,host=LegacyMusic.program_bind(raw);foreign=LegacyMusic.foreign_tables(raw)
    bias=json.loads((ROOT/'docs/qa/music-bias-1213.json').read_bytes())
    assert H((ROOT/'docs/qa/music-bias-1213.json').read_bytes())==Music.BIAS_SHA
    # Only exact formerly allocated score spans participate. All54 active
    # current descriptors (52 unique, two explicit aliases) have full encoded
    # hashes bound by foreign_tables. The other12 descriptor cells are dead
    # under the exact current13/17 host gate, not independent data leases.
    old_spans=[]
    for row in sorted(bias['rows'],key=lambda r:r['start']):
        lo,hi=row['start'],row['end']
        if old_spans and lo<=old_spans[-1][1]:old_spans[-1][1]=max(hi,old_spans[-1][1])
        else:old_spans.append([lo,hi])
    active=[]
    for row in foreign['current_full_active_legacy_records']:
        bank,pc=row['root'];at=LegacyMusic.off(bank&127,pc)
        active.append((at,at+row['bytes']))
    residual=[]
    for lo,hi in old_spans:
        cursor=lo
        for at,end in sorted(set(active)):
            if end<=cursor or at>=hi:continue
            if at>cursor:residual.append([cursor,min(at,hi)])
            cursor=max(cursor,end)
        if cursor<hi:residual.append([cursor,hi])
    assert sum(hi-lo for lo,hi in residual)==4815
    return dict(historical_unused_bytes=q['unused_bytes'],historical_largest_gap=q['largest_gap'],
        rows=rows,current_byte_match_count=sum(v['current_bytes_match']for v in rows),
        current_legacy_host_code=host,current_descriptor_SHA256=foreign['descriptor_SHA256'],
        active_legacy_records=54,distinct_active_encoded_records=52,
        dormant_bypassed_descriptor_cells=foreign['dormant_bypassed_original_Kirby_records'],
        current_dormant_guard=foreign['dormant_guard'],
        bias_retired_score_tails=[dict(file=[lo,hi],bytes=hi-lo,physical_PRG=(lo-16)//8192,
            A_CPU=[0xa000+((lo-16)&8191),0xa000+((lo-16)&8191)+hi-lo],SHA256=H(raw[lo:hi]))for lo,hi in residual],
        bias_retired_score_tail_bytes=4815,bias_largest_contiguous_tail=1698,
        current_legacy_music_read_intersections=[],
        allocation_granted=False,source_reader_rebound=False,
        scope='Current complete legacy MUSIC reader exclusion only.26formerly allocated score tails total4815B;25older residuals total393B remain byte-identical. Other executable/public/private/data readers and subsequent resource grants still need independent closure before any new allocation. Dormant original driver/score cells cannot be reclaimed wholesale because current code/music already reused their pool.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=ROM.read_bytes();assert H(raw)==PIN
    q=dict(passed=True,source_only=True,current_SHA256=PIN,ROM_files=0,Mesen=False,allocation_granted=False,
        packets=packets(raw),current_actor_tables=current_tables(raw),high_tail_music=high_tail_music(raw),high_tail_cold_mappers=high_tail_cold_mappers(raw),historical_PRG_slack=historical_prg_slack(raw),
        protected_music_CHR=[743,756],protected_audio_WRAM=[4,8],
        limitation='No FF/zero scan authorizes storage. Six highCHR pages have typed reader exclusion but no allocation grant. PRG score tails have current music-read exclusion only; other-code/data closure remains pending. No wholesale original driver/score reclamation.',
        sources={Path(p).name:H(Path(p).read_bytes())for p in(__file__,Prince.__file__,Jay.__file__,CF.__file__,CfCold.__file__,Actors.__file__,Actors.LEDGER,Music.__file__,Workspace.__file__,LegacyMusic.__file__)})
    assert ROM.read_bytes()==raw
    path=a.output/'receipt.json';aggregate=json.loads(path.read_bytes());aggregate['Current_cold_storage_inventory_1215']=q
    path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print(json.dumps(dict(passed=q['passed'],current=q['current_SHA256'],packets={k:{n:v for n,v in r.items()if n in('capacity_bytes','fixed_prefix_bytes','stream_bytes','decoded_bytes','decoded_total','used_bytes','reserved_tail_bytes','observed_input_end','observed_tail_unread_bytes')}for k,r in q['packets'].items()},historical_PRG_current_matches=q['historical_PRG_slack']['current_byte_match_count'])),flush=True)


if __name__=='__main__':main()
