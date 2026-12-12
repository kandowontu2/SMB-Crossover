"""Finite NG ROM-reader envelope for valid initialized original music states."""
from pathlib import Path
import json

import close_ryu_dmc_descriptors_v2_1211 as V2

B,ROOT,H=V2.B,V2.ROOT,V2.H
OUT=ROOT/'build/ryu-cpu-readers-1211/receipt.json'
CLOSURE_SHA='680b8f84a17de1d4c02f5a2607da583d28b996524077d0944fdf50edda076293'


def main():
    receipt=ROOT/'build/ryu-dmc-closure-v2-1211/receipt.json';assert H(receipt.read_bytes())==CLOSURE_SHA
    closure=json.loads(receipt.read_bytes());assert closure['passed']
    path,raw,plan=B.source();code,tables=B.cfg(raw);graph=closure['all65_original_songs']
    byte=lambda at:B.source_byte(raw,at)
    roots=set()
    for row in graph['roots']:
        root=row['root'];roots.update(range(root,root+3*len(row['channels'])+1))
        assert all(byte(root+3*i)==channel and(byte(root+3*i+1)|byte(root+3*i+2)<<8)==pointer for i,(channel,pointer)in enumerate(row['channels']))
        assert byte(root+3*len(row['channels']))&128
    instruments={byte(at+1)for at in graph['command_sites']['0']};aux={}
    for index in sorted(instruments):
        target=byte(0x85b1+2*index)|byte(0x85b2+2*index)<<8
        assert 0x8044<=target and target+255<=0xc03f
        aux[index]=dict(pointer=target,all256Y_half_open=[target,target+256])
    # The original cursor is a byte and advances by two. This full256Y
    # envelope also covers every odd/carry boundary without timer replay.
    auxbytes={at for row in aux.values()for at in range(*row['all256Y_half_open'])}
    direct={};expected={0x81d3:range(0x81e0,0x81f0),0x81d8:range(0x81e0,0x81f0),
        0x82e5:range(0x8586,0x8586+48),0x832f:range(0x856e,0x856e+32),0x8334:range(0x856e,0x856e+32),
        0x837e:range(0x838b,0x83cb),0x8383:range(0x838b,0x83cb),
        0x83d2:range(0x85b1,0x85b1+2*(max(instruments)+1)),0x83d6:range(0x85b1,0x85b1+2*(max(instruments)+1)),
        0x824e:range(0x877d,0x877d+2*max(r['song_code']for r in graph['roots'])),
        0x8253:range(0x877d,0x877d+2*max(r['song_code']for r in graph['roots'])),
        0xbfe3:range(0xbff0,0xbff0+raw[6])}
    actual={pc for pc,r in code.items()if r['name']=='LDA'and r['mode']in('abs','abx','aby')and r['value']>=0x8000}
    assert actual==set(expected),('Complete direct ROM sites',actual^set(expected))
    for pc,domain in expected.items():
        r=code[pc];assert r['value']in domain
        direct[str(pc)]=dict(operand=r['value'],mode=r['mode'],source_CPU_half_open=[domain.start,domain.stop])
    indirect={pc:(r['name'],r['value'])for pc,r in code.items()if r['mode']=='iny'}
    assert {ptr for name,ptr in indirect.values()}=={0xf0,0xf4,0xf6}
    assert all(ptr==0xf0 or name=='LDA'for name,ptr in indirect.values())
    f0_rom_sites={0x825a,0x828a,0x8290}
    assert all(indirect[pc]==('LDA',0xf0)for pc in f0_rom_sites)
    envelope=set(roots)|auxbytes|{at for domain in expected.values()for at in domain}
    for lo,hi in graph['source_data_half_open']:envelope.update(range(lo,hi))
    assert min(envelope)>=0x8044 and max(envelope)<=0xc03f
    physical={raw[112+(at-0x8000)//4096]*4096+(at&4095)for at in envelope}
    assert not(physical&set(range(0xc00,0x1000)))
    bindings={path.relative_to(ROOT).as_posix():H(path.read_bytes())for path in(Path(__file__),Path(V2.__file__),Path(B.__file__),receipt,path)}
    q=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,writer_stopped=True,bindings=bindings,
        all65_original_songs=True,direct_ROM_reader_sites=direct,all_direct_sites_classified=True,
        F0_ROM_sites=sorted(f0_rom_sites),F0_root_list_half_open=B.D.ranges(roots),
        F0_other_sites='Typed native work-channel pointer, virtual0600..<0700, cached03/04; parser8243 root call returns before804A assignsworkF1=06.',
        F4_stream_domain='Corrected finite command graph including notes/durations/jump/call/return/repeat and all parameters; afterperiodarithmetic no F4 indirect read occurs until next stream reload.',
        F6_instrument_parameters=sorted(instruments),F6_auxiliary_pointers=aux,F6_all256Y_half_open=B.D.ranges(auxbytes),
        conservative_ROM_CPU_half_open=B.D.ranges(envelope),conservative_ROM_physical_half_open=B.D.ranges(physical),
        no_CPU_reads_source_physical0_C00_through1000=True,source_sample1024B_cpu_unread=True,
        sample_padding255B_DMC_unread=True,physical_padding_retirement_granted=False,
        scope='Conditional originalmusic-state reader envelope: all65 finite source stream roots, valid initializedworkchannel/dispatch ABI, no foreigninjectionintoprivate7600 state. Does not grant hostRAM, arbitrary malformedstates or samplepadding retirement.')
    for name,digest in bindings.items():assert H((ROOT/name).read_bytes())==digest
    OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('RYU_CPU_READERS_PASS '+H(OUT.read_bytes()))


if __name__=='__main__':main()
