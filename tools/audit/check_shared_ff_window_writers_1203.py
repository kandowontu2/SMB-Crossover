"""Independent reached-writer supplement for FF's temporary window byte.

No CPU replay, receipt writer, ROM output or malformed-pointer admission.
The frozen reader proof owns the initialized music/VRAM pointer contract.
"""
from hashlib import sha256
from pathlib import Path

import compose_shared_ff_window_once_1203 as C
import check_shared_ff_body_readers_1203 as R

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
WRITES={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}


def rows(heads,video):
    for key,value in heads.items():
        if video:
            bank,pc=key;mn,mode,encoded=value;code=bytes.fromhex(encoded)
            at=int.from_bytes(code[1:],'little')if len(code)>1 else None
        else:
            pc=key;op,mn,mode,at=value
            bank=126 if pc<0xa000 else 29 if pc<0xc000 else 127
        yield bank,pc,mn,mode,at


def domain(mode,at):
    return range(256)if mode in('zpx','zpy')else tuple(v&65535 for v in
        range(at,at+(256 if mode in('abx','aby')else 1)))


def census(items):
    count=0;hits=[];indirect=[];pointer=[]
    for bank,pc,mn,mode,at in items:
        if mn not in WRITES or mode=='acc':continue
        count+=1;row=(bank,pc,mn,mode,at)
        if mode in('iny','inx','ind'):indirect.append(row);continue
        dom=domain(mode,at)
        if any(v==0x5c0d or 0x5c40<=v<0x5c7d for v in dom):hits.append(row)
        if any(v<0x2000 and(v&0x7ff)in(0xe3,0xe4)for v in dom):pointer.append(row)
    return dict(writer_heads=count,direct_affected_hits=hits,indirect_stores=indirect,
        possible_LZ_position_register_writers=pointer)


def qualify(raw,candidate=None):
    assert H(raw)==C.PARENT
    image=C.compose(raw)
    if candidate is not None:assert bytes(candidate)==image
    audio,ap=R.graph(R.Audio,raw,'heads',22);ah=audio.pop('_heads')
    video,vp=R.graph(R.Video,raw,'seen');vh=video.pop('_heads')
    auxiliary,xh=R.auxiliary_graph(raw)
    aa=list(rows(ah,False));vv=list(rows(vh,True));xx=list(rows(xh,True))
    a,v,x=census(aa),census(vv),census(xx)
    assert [a['writer_heads'],v['writer_heads'],x['writer_heads']]==[331,192,140]
    assert all(not q['direct_affected_hits']for q in(a,v,x))
    assert not a['indirect_stores']and not v['indirect_stores']
    assert x['indirect_stores']==[(38,0xcb90,'STA','iny',0xe3)]
    assert not a['possible_LZ_position_register_writers']
    assert v['possible_LZ_position_register_writers']==[(127,0xe01d,'ROL','zpx',0xdd)]
    assert sorted(x['possible_LZ_position_register_writers'])==[
        (38,0xcb28,'STX','zpg',0xe4),(38,0xcb30,'STA','zpg',0xe3),
        (38,0xcb92,'INC','zpg',0xe3),(38,0xcb96,'INC','zpg',0xe4),
        (38,0xcba0,'STA','zpg',0xe4)]
    def get(bank,pc,n):
        at=16+bank*8192+(pc&8191);return raw[at:at+n]
    controller=bytes.fromhex('a9028d1440ad7a078d0120a20186dc8e1640ca8e1640ad17402903c90136ddad16402903c90126dc90ec60')
    assert get(127,0xe000,len(controller))==controller
    entry=[]
    for bank,pc,mn,mode,at in vv:
        if mn in('JSR','JMP')and mode=='abs':target=at
        elif mode=='rel':target=(pc+2+(at if at<128 else at-256))&65535
        else:continue
        if 0xe000<=target<0xe02a and not 0xe000<=pc<0xe02a:
            assert mn=='JSR'and target==0xe000
            entry.append((bank,pc,target))
    assert entry
    # This is the only conservative indexed alias into E3/E4: real X=0.
    # The unchanged controller entry establishes X1 then DEX before its loop;
    # loop instructions contain no X writer or call. Effective address is DD.
    assert get(38,0xcb26,13)==bytes.fromhex('a27486e4a90085e185e285e360')
    wrap=bytes.fromhex('91e3e6e3d00ce6e4a5e4c97cd004a97485e48a60')
    assert get(38,0xcb90,len(wrap))==wrap
    # Source's initialized LZ position starts7400 and advances modulo0800.
    # Even allowing arbitrary byteY, STA(E3),Y can touch only7400..<7CFF.
    assert all(not(0x5c0d==at or 0x5c40<=at<0x5c7d)
               for at in range(0x7400,0x7cff))
    irq=get(126,0x8000,68)
    assert H(irq)=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    # These graphs and their pointer-producer code are byte-identical in the
    # trial. The expected FF cookie is data, outside every reached head.
    for bank,pc,mn,mode,at in(*aa,*vv,*xx):
        size=R.Video.SIZES[mode];offset=16+bank*8192+(pc&8191)
        assert raw[offset:offset+size]==image[offset:offset+size]
    files=(__file__,C.__file__,R.__file__,R.Audio.__file__,R.Video.__file__,
        ROOT/'tools/audit/check_shared_wwf_proxy_interrupt_domains_1203.py',
        ROOT/'src/reset.s',ROOT/'src/expanded_audio.s',
        ROOT/'tools/reference/native_audio_frame_token_1110_v1.s',R.WWF)
    return dict(passed=True,source_CPU_only=True,parent_SHA256=H(raw),candidate_SHA256=H(image),
        affected=['5C0D','5C40..<5C7D'],native_guest=a,normal_video=v,native22_auxiliary=x,
        derived_graph_AST_SHA256=dict(native_guest22=ap,normal_video=vp),
        controller_alias=dict(PC=0xe01d,X=0,effective_address=0xdd,sole_entries=entry),
        sole_indirect_writer=dict(bank=38,PC=0xcb90,op='STA(E3),Y',
            initialized_base_half_open=[0x7400,0x7c00],conservative_anybyteY_half_open=[0x7400,0x7cff],
            position_constructors_and_wrap_exact=True,other_reached_position_writers_excluded=True),
        IRQ=dict(bytes=68,SHA256=H(irq),affected_fields_accessed=False),
        scope='Genuine initialized selected22 audio/video/auxiliary graphs and original non-nested AudioUpdate. Reuses the frozen reader proof valid music/VRAM pointer contract; not arbitrary corrupt pointer, partial reset or nested-NMI admission.',
        conclusion='No reached interrupt writer changes FfTemp or descriptor. Only indirect write has a source-bound disjoint LZ history address domain.',
        reader_and_changed_cut_execution_proofs_separate=True,Mesen=False,ROM_files=0,output_files=0,
        source_SHA256={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in files})


if __name__=='__main__':
    import json
    print('FF_WINDOW_WRITERS '+json.dumps(qualify(R.C.Study.T.ROM.read_bytes()),separators=(',',':')),flush=True)
