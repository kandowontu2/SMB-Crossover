"""Bind the installed Gimmick score cache and stage-entry NMI producer.

Read-only size/address/contract study, not a codec optimization or frame
cadence test. Append one namespace to the existing audio aggregate.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_zelda2_loader_workspace_1214 as Workspace
import compose_gimmick_audio_lag_1214 as G

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
ROM=Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes'
PIN='9e7b32ae8ad8594a15bb86fd3f0ee286144f39e84356c56bb2c9b4a4871cb068'


def current_banks(raw):
    obj=Workspace.program(raw,True)['new']
    directories=Workspace.directories(raw,True)
    count,roots=directories['MR GIMMICK'];assert count==2 and len(roots)==1
    # Reuse the exact fragment reader, rebinding its directory to the current
    # relocated EXT/AUX rather than the obsolete DCC6/DCDE source layout.
    source=object.__new__(G.Source)
    source.raw=raw;source.page,source.start=roots[0]
    source.remaining=0;source.parts=[];source.index=0;source.consumed=0
    result=[]
    for _ in range(2):
        bank=bytearray()
        while len(bank)<8192:
            token=source.fetch()
            if token<128:bank.extend(source.fetch()for _ in range(token+1))
            else:
                delta=((token&15)<<8)+source.fetch()-4096
                size=3+((token>>4)&7)
                if size==10:size=source.fetch()
                assert size and -len(bank)<=delta<0
                for _ in range(size):bank.append(bank[delta])
        assert len(bank)==8192;result.append(bytes(bank))
    assert source.remaining==0 and tuple(map(H,result))==G.OLD_BANKS
    return tuple(result),dict(root=list(roots[0]),fragment_headers=len(source.parts),encoded_bytes=source.consumed,
        fragment_descriptor_SHA256=H(json.dumps(source.parts).encode()),
        relocated_generic_hook_SHA256=H(obj['images']['HOOK']),
        relocated_generic_EXT_SHA256=H(obj['images']['EXT']),relocated_generic_AUX_SHA256=H(obj['images']['AUX']))


def review(raw):
    assert H(raw)==PIN
    banks,directory=current_banks(raw);data=banks[1]
    def find(pattern):
        blob=bytes.fromhex(pattern);assert data.count(blob)==1,(pattern,data.count(blob))
        return 0xc000+data.index(blob)
    heads=dict(SourceRead=0xd600,CacheHit=find('a9019d48dead21de'),
        CacheMiss=find('ae50debd48de'),DecodePage=find('ae51de'),
        Fetch=find('adffff48ee'),Writer=0xd730,Frame=0xd804,ConvertPitch=0xd872,HOST=0xdf00)
    assert data[0x1600:0x1606]==bytes.fromhex('8e53de8c54de')
    assert data[0x1730:0x1737]==bytes.fromhex('9960dec010b0')[:6]+data[0x1736:0x1737]
    assert data[0x1804:0x1807]==bytes.fromhex('ad31de')
    host=data[0x1f00:0x1ff0]
    assert host.startswith(bytes.fromhex('0878ad7907297f8d0020a9058d1551a9068d1651'))
    restore=bytes.fromhex('2c0220ad79078d002068a9a64c0c9a')
    assert host.count(restore)==1
    heads['HostReturn']=0xdf00+host.index(restore)
    heads['NMI_disable_store']=0xdf07
    heads['NMI_restore_store']=heads['HostReturn']+6
    assert data[heads['NMI_disable_store']-0xc000:heads['NMI_disable_store']-0xc000+3]==bytes.fromhex('8d0020')
    assert data[heads['NMI_restore_store']-0xc000:heads['NMI_restore_store']-0xc000+3]==bytes.fromhex('8d0020')
    source=(ROOT/'tools/audit/music_four_1214.py').read_text()
    assert "return s.replace('.segment \"HOST\"','.segment \"HOST\"\\n php\\n sei\\n lda $0779\\n and #$7f\\n sta $2000')"in source
    assert "HostReturn:\\n bit $2002\\n lda $0779\\n sta $2000\\n pla"in source
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,current_SHA256=H(raw),
        source_SHA256=H(Path(__file__).read_bytes()),directory=directory,decoded_bank_SHA256=list(map(H,banks)),
        physical_WRAM=6,C_view_entry_heads=heads,
        score_cache=dict(slots=8,decoded_page_bytes=256,cache_A=[0xa000,0xa800],physical_WRAM=5,
            miss='SourceRead selects a clock victim, decodes one complete256B page from the already resident compressed score archive, then resumes the pending single-byte reader.',
            archive='Compressed page streams are already in WRAM5/6. This path does not fetch PPUDATA or run the actor cold loader.',
            fields=dict(Tags=0xde40,Touch=0xde48,Next=0xde50,Page=0xde51,CacheSlot=0xde52,PageSlots=0xdeb0)),
        NMI_contract=dict(disable_CPU=heads['NMI_disable_store'],restore_CPU=heads['NMI_restore_store'],
            serialized_prefix=host[:19].hex(),return_tail=restore.hex(),
            reason='The source builder deliberately disables NMI around the Gimmick host because a page miss can span vblanks; reentry would restorePRG38 while the decoder is executing in WRAM6.',
            consequence='Input-free physical frames can occur inside this AudioUpdate even with nearby Main calls below one frame. This is source attribution; no new native count is inferred.'),
        next_observer='Actual native function spans at HOST/HostReturn, SourceRead and DecodePage; count cache misses versus hits and attribute each to Task3 versus late lives. Existing NMI/main inclusive times must not be added twice.',
        pending='No code change, no new allocation, no source cycle-win or native cadence qualification. Native profiler remains root-owned.',
        bindings={str((ROOT/p).relative_to(ROOT)).replace('\\','/'):H((ROOT/p).read_bytes())for p in(
            'tools/audit/compose_zelda2_loader_workspace_1214.py','tools/audit/compose_gimmick_audio_lag_1214.py',
            'tools/audit/gimmick_host_1214.py','tools/audit/music_four_1214.py','tools/audit/gimmick_music_component_1214.py')})


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    q=review(ROM.read_bytes());p=a.output/'receipt.json';outer=json.loads(p.read_bytes())
    outer['Lives_entry_Gimmick_music_source_1215']=q
    p.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('LIVES_ENTRY_GIMMICK_MUSIC',q['current_SHA256'],json.dumps(q['C_view_entry_heads']),flush=True)


if __name__=='__main__':main()
