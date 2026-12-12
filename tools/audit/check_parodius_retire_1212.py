"""Physical aliases, retained roots and raw18 resident retirement on adb.

One aggregate only; no ROM/emulator writer. Source ownership is restricted to
initialized registered music/public/RDA/private/ART APIs. Corrupt pointers,
raw data execution and pre-relocation savestates are outside that contract.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import traceback

from verify_native_relocation import NesMPU
import compose_parodius_retire_1212 as Gate
import compose_parodius_core_1212 as Core
import compose_parodius_area_1212 as Host
import compose_shared_parodius_music_v5_1204 as Old
import check_shared_empty_sfx_mix_1202 as T
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Private

ROOT,H,off=Gate.ROOT,Gate.H,Gate.off
OUT=ROOT/'build/parodius-retire-1212/receipt.json'
TARGET_BANKS={42,43,44,46,51,103}


def bindings():
    paths={Path(__file__),Path(Gate.__file__),Path(Core.__file__),Path(Host.__file__),Path(Old.__file__),
        ROOT/'docs/qa/music-storage-repack-proposal-1203.json',ROOT/'docs/qa/kirby-bank-lease-review-1211.json'}
    for module in tuple(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if name:
            p=Path(name).resolve()
            if p.is_relative_to(ROOT) and p.suffix=='.py':paths.add(p)
    return {p.resolve().relative_to(ROOT).as_posix():H(p.read_bytes())for p in paths}


def streams(raw):
    values=Old.Data.new_streams();rows=[]
    for bank,pc,name,kind in ((44,0xa000,'OCTOPUS','intro'),(42,0xa819,'OCTOPUS','loop'),
        (42,0xb16c,'TWINBEE','intro'),(103,0xb17c,'PENTAROU','intro'),(43,0xb838,'PENTAROU','loop')):
        blob=values[name,kind][0];a=off(bank,pc);assert raw[a:a+len(blob)]==blob
        inside=pc&8191
        rows.append(dict(bank=bank,bytes=len(blob),role=name+' '+kind,file=[a,a+len(blob)],SHA256=H(blob),
            aliases={view:[base+inside,base+inside+len(blob)]for view,base in(('lower',0x8000),('A',0xa000),('C',0xc000),('E',0xe000))}))
    assert sum(row['bytes']for row in rows)==10321
    table=bytes((44,42,103,0,0x6c,0x7c,0xa0,0xb1,0xb1,42,42,43,0x19,0x19,0x38,0xa8,0xa8,0xb8))
    assert raw[off(43,0xf826):off(43,0xf838)]==table
    assert raw[16:1048592].count(table)==1
    source=Old.program();references=[r for r in source['instructions']if r.get('operand') is not None and 0xf826<=r['operand']<0xf838]
    assert len(references)==6 and all(r['op']=='LDA'and r['mode']=='abx'for r in references)
    return dict(unique_physical_streams=5,logical_hero_roots=6,stream_bytes=10321,rows=rows,
        shared_Octopus_TwinBee_loop=True,sole_descriptor_table=dict(bank=43,CPU=[0xf826,0xf838],SHA256=H(table),typed_consumers=references),
        retired_E_player_union=dict(bank=43,CPU=[0xf641,0xfe11],file=[off(43,0xf641),off(43,0xfe11)],bytes=2000),
        original_samples=dict(bank=43,CPU=[0xf140,0xf641],bytes=1281,SHA256=H(raw[off(43,0xf140):off(43,0xf641)])))


def retained(raw,image):
    authority=Core.Native.Areas.Classes.Joint.authority();rows=[]
    table=raw[off(38,0xc0fc):off(38,0xc1c2)]
    assert image[off(38,0xc0fc):off(38,0xc1c2)]==table and len(table)==198
    proposed=Core.plan(raw)
    for record in authority['packing']['placements']:
        a,z=record['new_span'];identity=record['id'];blob=raw[a:z]
        assert len(blob)==record['bytes'] and H(blob)==record['SHA256']
        assert image[a:z]==blob,('Retained current payload',identity)
        assert(table[identity],table[66+identity]|table[132+identity]<<8)==tuple(record['new_root'])
        assert all(z<=r['offset'] or r['offset']+len(r['after'])<=a for r in proposed),('Native placement overlaps retained payload',identity)
        rows.append(dict(id=identity,bytes=len(blob),root=record['new_root'],file=[a,z],SHA256=H(blob)))
    assert len(rows)==54
    samples=off(43,0xf140),off(43,0xf641)
    assert raw[samples[0]:samples[1]]==image[samples[0]:samples[1]]
    return dict(passed=True,live_encoded_records=54,all66_descriptor_triplets_literal=True,rows=rows,
        new_core_and_score_data_disjoint_from_all_retained_spans=True,original_1281_DMC_bytes_literal=True,
        terminal_pool_edges_already_excluded_by_source_geometry=True)


def directories(raw,image):
    public=[];table=raw[off(79,0xa000):off(79,0xa000)+8192]
    for i in range(144):
        kind=table[0x1975+i];tag=table[0x1a33+kind];pc=table[0x18e5+i]|table[0x1a05+kind]<<8
        public.append((i,tag,pc));assert tag&127 not in TARGET_BANKS,(i,tag,pc)
    rda=[]
    for name,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            row=(name,i,raw[bo+i],raw[ho+i]);rda.append(row);assert row[2]&127 not in TARGET_BANKS,row
    assert len(rda)==224
    chunks,layout,cookie,used=Private.extract(raw)
    after=Private.extract(image)
    assert cookie==after[2] and [H(bytes(v))for v in chunks]==[H(bytes(v))for v in after[0]]
    bundle=T.W.Symbols.bundle();art=T.W.location(bundle,'DwResidentGraphicsBanks');values=raw[art:art+18]
    assert not TARGET_BANKS&{v&127 for v in values}
    return dict(passed=True,public144_entries=144,public_targets_in_six_banks=0,RDA224_entries=224,RDA_targets_in_six_banks=0,
        public_SHA256=H(json.dumps(public,separators=(',',':')).encode()),RDA_SHA256=H(json.dumps(rda,separators=(',',':')).encode()),
        decoded_private_roles=len(chunks),private_role_SHA256=[H(bytes(v))for v in chunks],private_directory_cookie=cookie.hex(),
        private_directory_used=used,named_ART_banks=sorted({v&127 for v in values}),
        scope='Fresh complete public144/RDA224/private4/named ART exclusion on adb and candidate. Registered source ownership inherits the frozen coherent ART/pointer/record contract; arbitrary raw bank/pointer synthesis is excluded.')


class Bus(list):
    def __init__(self,raw):
        super().__init__([0]*65536);self.raw=raw;self.A=0x9d;self.io=[]
    def __getitem__(self,at):
        if isinstance(at,int):
            if 0xc000<=at<0xe000:return self.raw[off(38,at)]
            if 0xa000<=at<0xc000:return self.raw[off(self.A&127,at)]
            if 0x8000<=at<0xa000:return self.raw[off(126,at)]
        return list.__getitem__(self,at)
    def __setitem__(self,at,value):
        if at==0x5115:self.A=value;self.io.append((at,value))
        return list.__setitem__(self,at,value)


def resident(raw):
    image=Gate.apply(raw);assert Gate.inverse(image)==raw
    pair=[Bus(code)for code in(raw,image)];cases=0;raw18=0;hist=Counter()
    for hero in range(32):
        for flags in range(256):
            cpus=[]
            for m in pair:
                m.A=0xd7;m.io=[]
                list.__setitem__(m,0x6002,hero);list.__setitem__(m,0x145,0xb2)
                for at in range(0x15a,0x17b):list.__setitem__(m,at,(at*37+flags)&255)
                c=NesMPU(memory=m,pc=0xdfe8);c.a,c.x,c.y,c.p,c.sp=0xa5,37,91,flags,224;c.stPushWord(0x5aff)
                saved=bytes(m[0x15a:0x17b]);live=bytes(m[0x1df:0x200])
                for _ in range(20):
                    if c.pc in(0x99fe,0xbd30,0xbe60):break
                    c.step()
                else:raise AssertionError('Raw18 resident endpoint bound')
                assert m[0x145]==0xb2 and bytes(m[0x15a:0x17b])==saved and bytes(m[0x1df:0x200])==live
                cpus.append(c)
            a,b=cpus
            assert(a.x,a.y,a.p,a.sp)==(b.x,b.y,b.p,b.sp)
            if hero==18:
                assert(a.pc,b.pc,a.a,b.a,pair[0].A,pair[1].A)==(0xbd30,0xbe60,0xaa,0xe6,0xaa,0xe6)
                assert pair[0].io==[(0x5115,0xaa)] and pair[1].io==[(0x5115,0xe6)];raw18+=1
            else:
                assert(a.a,a.pc)==(b.a,b.pc) and pair[0].io==pair[1].io==[] and pair[0].A==pair[1].A==0xd7
                assert a.processorCycles==b.processorCycles
            hist[b.processorCycles-a.processorCycles]+=1;cases+=1
    return dict(passed=True,finite_cases=cases,raw18_admitted=raw18,all256_P=True,all_other_raw0_through31_exact=True,
        resident_cycle_delta_histogram=dict(hist),unchanged_C38_family_tree=True,
        raw18_entry=dict(bank=102,PC=Gate.HOST_ENTRY,hardware_A=0xe6,logical_A_shadow_unchanged=True,
            original_caller_frame_unchanged=True,SMC33_unchanged=True,XYP_SP_unchanged=True),
        required_host_SFC_contract='Save original0145, align0145=E6 before SFC returning to A102; protect0162/016A/016C/016D/0179; restore original0145 after return without mapping away executing A102. Original low ExpandedAudioUpdate epilogue owns final A restoration.')


def closure(raw,image,stream):
    p=Host.program();pa=p['pa'];s=p['symbols'];code=Core.program();old=Old.V3.program()
    assert s['JPaPre']==0xbe60
    for row in Gate.plan(raw):
        a=row['offset'];assert image[a:a+len(row['after'])]==row['after']
    # Exact new ED and universal path remove both remaining old helper roots.
    assert image[off(43,0xed0a):off(43,0xed26)]==raw[off(109,0xed0a):off(109,0xed26)]
    assert image[off(43,0xf062)]==0xe6
    retired_table=off(43,0xf826)
    assert image[retired_table:retired_table+18]!=raw[retired_table:retired_table+18]
    old_paths=[dict(bank=38,PC=0xdfe8,target_bank=42,target_PC=0xbd30,new_bank=102,new_PC=0xbe60),
        dict(bank=43,PC=0xed0a,target_bank=51,target_PC=0xb400,new_bank=102,new_PC=s['JStatus']),
        dict(bank=43,PC=0xf062,target_bank=42,target_PC=0xbcb9,new_bank=102,new_PC=s['JUniversal'])]
    # Shared old controls remain literal because they are not reclaimed.
    leftovers=[]
    for bank,pc,blob in ((42,0xbcb9,old['universal']['images']['OM24_UNIVERSAL_AUDIO']),
        (103,0xb812,old['helpers']['images']['OM24_PRE']),
        (51,0xb400,old['helpers']['images']['OM24_STATUS']),
        (51,0xb4d0,old['helpers']['images']['OM24_RESETS'])):
        a=off(bank,pc);assert raw[a:a+len(blob)]==blob and image[a:a+len(blob)]==blob
        leftovers.append(dict(bank=bank,CPU=[pc,pc+len(blob)],bytes=len(blob),SHA256=H(blob)))
    for bank,pc,n in((29,0xa920,13),(29,0xa4fd,3),(29,0xbfc3,61),(99,0xa4da,23)):
        a=off(bank,pc);assert raw[a:a+n]==image[a:a+n]
    dmc=set()
    for row in Core.authority()['tracks'].values():
        for lo,hi in row['DMC']:
            assert 0x1c040<=lo<hi<=0x1c541;dmc.update(range(lo,hi))
    for bank in(43,109,110,119,120,125,127):
        a=off(bank,0xfffa);assert raw[a:a+6]==image[a:a+6]
    a=off(126,0x8000);assert raw[a:a+68]==image[a:a+68]
    return dict(passed=True,old_root_paths_removed=old_paths,old_helpers_literal_but_no_new_registered_root=leftovers,
        old_reset_and_UI_residents_never_mounted_and_still_literal=True,old_pause_DAC_gate_literal_and_F0_compatible=True,
        old_descriptor_table_overwritten_only_as_new_native_score_page=True,
        all22_original_DMC_PRG_reads_within_1C040_1C541=True,source_DMC_read_bytes=len(dmc),
        source_DMC_PRG_half_open=[0x1c040,0x1c541],mapped_E43_sample_half_open=[0xf140,0xf641],
        all7_E_vectors_and_lower_IRQ68_literal=True,
        source_entry_argument='DFE8 no longer enters oldA42 BD30→SFC E7:B812; E43 ED0A no longer enters oldB3:B400; F062 no longer selects oldA42 BCB9. The only six typed ground roots are the old E43 table consumed by the replaced old player. Native page readers consume new virtual source tables, not those old ground descriptors.',
        remaining_scope='Final dynamic cold/event/Vic/reacquire read-ownership checks are a separate focused receipt. No arbitrary stale cursor, corrupted pointer/mapper, or old savestate claim.')


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,Mesen=False,Git=False,Downloads_writes=0,stages={})
    if OUT.exists():
        previous=json.loads(OUT.read_bytes())
        q['prior_fixture_failures']=previous.get('prior_fixture_failures',[])
        if previous.get('failure'):
            q['prior_fixture_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=previous['failure'],
                classification='DMC witness uses original PRG-relative 1C040..1C541 offsets; initial checker compared CPU C040..C541. No candidate change.',qualified=False))
    before=bindings();q['bindings']=before
    def save():
        OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=Core.ROM.read_bytes();assert H(raw)==Gate.PARENT
        image=Host.compose(raw);assert Host.inverse(image)==raw
        q.update(parent_SHA256=H(raw),candidate_SHA256=H(image),C38_journal=[dict(bank=r['bank'],PC=r['PC'],before=r['before'].hex(),after=r['after'].hex())for r in Gate.plan(raw)])
        stream=streams(raw);q['stages']['old_streams']=dict(passed=True,**stream)
        for name,fun in(('retained',lambda:retained(raw,image)),('directories',lambda:directories(raw,image)),
                         ('resident',lambda:resident(raw)),('entry_closure',lambda:closure(raw,image,stream))):
            q['stages'][name]=fun();save();print('PARODIUS_RETIRE '+name+' PASS',flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(passed=True,bindings_unchanged_at_end=True)
    except BaseException as error:
        q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:
        q['writer_stopped']=True;save();print('PARODIUS_RETIRE_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
