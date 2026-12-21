"""Read-only source/RAM lifetime evidence for a proposed music page waiter."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,struct
import check_zelda2_archive_1213 as Boot
import study_music_page_wait_layout_1215 as Layout
import audit_cf_current_music_readers_1214 as Readers
import qualify_zelda2_loader_workspace_1214 as L

H=lambda b:sha256(b).hexdigest()


def cold(raw,marker):
    class Bus(Boot.Bus):
        def __init__(self,*args,**kw):self.sync=0;super().__init__(*args,**kw)
        def __getitem__(self,at):
            if at==0x2002:self.ppu_latch=0;self.sync^=128;return self.sync
            return super().__getitem__(at)
    base=1048592+743*1024;m=Bus(raw,raw[base:base+13312]);m[0x7c4]=marker
    c=Boot.NesMPU(memory=m,pc=0xdb00);c.sp=0xd7;c.stPushWord(0x7aff)
    active=None;outputs=[]
    for _ in range(8000000):
        if active and(c.pc,c.sp)==active['stop']:
            b,at=active['physical'];active['SHA256']=H(m.ram[b][at:at+active['bytes']]);del active['stop'];outputs.append(active);active=None
        if(c.pc,c.sp)==(0x7b00,0xd7):break
        if c.pc==0xd800:
            assert active is None
            dest=m[0xd8cb]|m[0xd8cc]<<8;size=m[0xd8e7]|m[0xd8e8]<<8
            ret=(m[0x100+((c.sp+1)&255)]|m[0x100+((c.sp+2)&255)]<<8)+1
            active=dict(destination=dest,bytes=size,physical=m.physical(dest),stop=(ret,(c.sp+2)&255))
        m.cpu_pc=c.pc;assert m[c.pc]
        c.step()
    else:raise AssertionError('Actual current full bootstrap bound')
    assert len(outputs)==11 and active is None and bytes(m.ram[4][0x1ff0:0x1ff4])==bytes.fromhex('53590b03')
    q=dict(marker=marker,cycles=c.processorCycles,PPU_reads=m.ppu_reads,decoded_outputs=outputs,
        tail_physical_fetch_offsets=sorted(off for page,off in m.ppu_offsets if page==755 and off>=955),
        restored_reader=bytes(m.ram[4][0x19e1:0x19e4]).hex(),cookie=bytes(m.ram[4][0x1ff0:0x1ff4]).hex(),
        RAM4_7_SHA256=[H(v)for v in m.ram[4:8]])
    print('WAIT_RETIRE_BOOT',marker,c.processorCycles,len(q['tail_physical_fetch_offsets']),flush=True)
    return q


def run(raw):
    base=1048592+743*1024;cursor=613;rows=[]
    for i in range(8):
        dest,count,packed,tag=struct.unpack_from('<HHHB',raw,base+0x22d+i*7)
        rows.append(dict(index=i,destination=dest,raw_bytes=count,packed_bytes=packed,physical_bank=tag or 4,archive_source=[cursor,cursor+packed]))
        cursor+=packed
    assert cursor==13243
    boots=[cold(raw,marker)for marker in(0xa5,0)]
    assert boots[0]['decoded_outputs']==boots[1]['decoded_outputs']
    waiter=Layout.prototype(raw)['waiter']['images']['WAIT'];assert len(waiter)==67
    alternatives={'zeros':bytes(69),'FF':bytes([255])*69,
        'distinct':bytes((37*i+11)&255 for i in range(69)),
        'reversed_worker':bytes(reversed(waiter))+bytes.fromhex('5aa5')}
    independence=[]
    for name,tail in alternatives.items():
        variant=bytearray(raw);variant[base+13243:base+13312]=tail
        pair=[]
        for baseline in boots:
            tested=cold(bytes(variant),baseline['marker'])
            for field in('decoded_outputs','cookie','restored_reader','RAM4_7_SHA256'):
                assert tested[field]==baseline[field],('Tail affected current full bootstrap',name,baseline['marker'],field)
            pair.append(dict(marker=baseline['marker'],cycles=tested['cycles'],all11_outputs_exact=True,
                all4_full_RAM_banks_exact=True,full_cookie_exact=True,required_reader_restore_exact=True,
                tail_physical_fetch_offsets=tested['tail_physical_fetch_offsets']))
        independence.append(dict(name=name,tail_hex=tail.hex(),variant_SHA256=H(variant),entries=pair))
        print('WAIT_TAIL_INDEPENDENT',name,flush=True)
    normalized=Layout.F.restore(raw);program=Layout.W.program(normalized,True);view=bytearray(normalized)
    for at,before,after in program['records']:view[at:at+len(before)]=before
    with patch.object(Readers,'TARGET',set()):domains=Readers.generic(bytes(view))
    assert all(755 not in pages for pages in domains['chained_domains'].values())
    assert all(755 not in pages for pages in domains['fixed_suffix_domains'].values())
    sunny=L.SunnyPublic.component();lease=lambda at:0xd900<=at<0xd959;indexed=[];edges=[]
    for r in sunny['instructions']:
        op=r['op'];mode=r['mode'];v=r.get('operand')
        if isinstance(v,int)and mode in('abs','abx','aby')and op not in('JSR','JMP'):
            if any(lease(a)for a in range(v,v+(256 if mode in('abx','aby')else 1))):indexed.append(r)
        if op in('JSR','JMP')and mode=='abs'and isinstance(v,int)and lease(v):edges.append(r)
    assert not indexed and not edges
    source,closure,code,path,digest=L.SunnyNative.inputs()
    assert not closure['code_closure']['unresolved_edges']
    expanded=closure['complete_song_data']['expanded_data_ranges_by_physical_bank']
    assert all(0x8000<=int(r['start'],16)<=int(r['end'],16)<0xa000 for spans in expanded.values()for r in spans)
    nsf,original,payload=L.UI.Zelda.Common.sources();cfg=L.UI.Zelda.Common.cfg(payload);assert len(cfg)==1238
    z=L.UI.Zelda.split_component(dict(GuestFrameCounterSTA='Z2CallbackNoop1',GuestDmcInitSTA00X='Z2CallbackNoop2'))
    assert all(not lease(0xc000+(part['origin']&8191)+i)for part in z['chunks']if part['physical_bank']==4 for i in range(len(part['data'])))
    return dict(source_only=True,allocation_granted=False,Mesen=False,ROM_files=0,parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),
        original_eight_rows=rows,packed_payload_end=cursor,proposed_CHR_source=[755,955,1024],source_preimage=raw[base+cursor:base+13312].hex(),
        tail_not_compressed_payload=True,cold_entries=boots,all_eleven_outputs_identical_between_splash_and_plain=True,
        complete_tail_independence_variants=independence,
        current_chained_headers=domains['source_bound_chained_headers'],chained_domains=domains['chained_domains'],
        fixed_suffix_domains=domains['fixed_suffix_domains'],legacy_source_domains=domains['legacy_source_domains'],
        proposed_RAM=[0xd900,0xd959],Sunny_direct_or_256indexed_intersections=indexed,Sunny_direct_edges=edges,
        Sunny_complete_CFG=len(code),Sunny_closure_SHA256=digest,Zelda_complete_CFG=len(cfg),
        runtime_lifetime='Warm full-v11 only; remount before execution. Mandatory A62 copy and independent readback restores entire1024-byte prefix before DB00 Setup or D900. Preserve D9E1..<DA26 stream reader and DA26..<DA2C state. Tail physical fetches are PPU buffering/cache overread; eight declared compressed rows end before03BB. All11 current outputs agree across actual plain/splash readers.',
        limitations='In-memory tail-independence variants only; no source allocation/mount/ROM output. This binds the joint music owner, not arbitrary descriptor tuples. Proposed22B tail-table split also needs runtime/caller proof; a contiguous488B EXT is rejected.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=Boot.ROM.read_bytes();q=run(raw)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_wait_retirement_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Boot.ROOT/'docs/qa/music-wait-retirement-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
