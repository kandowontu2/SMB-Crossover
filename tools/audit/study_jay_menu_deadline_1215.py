"""Source-only within-owner copy/publisher compaction over marker4/V4.

No new RAM, ROM range, mapper state or header marker. One aggregate receipt.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
from verify_native_relocation import NesMPU as MPU
import study_jay_mount_marker4_1215 as Parent
import study_jay_typed_nmi_bridge_v4_1215 as Bridge
import compose_menu_nmi_header_1215 as Copy
import component_chr_compact_local_1212 as Pub

H=lambda b:sha256(b).hexdigest()
ROM=Parent.K.P.Inputs.S.T.ROM
off=lambda bank,pc:16+bank*8192+(pc&8191)
reference=Parent.reference


@lru_cache(None)
def program():
    old=Copy.program()
    declarations=Pub.Base.Prior.Compiler.Joint.declarations(Pub.Base.CONSTANTS)
    original=Copy.assembler().assemble(declarations+Pub.COMPACT,{'LOCAL':(0xa0d3,129)})
    assert len(original['images']['LOCAL'])==129
    source=Pub.COMPACT
    before='ldx #0\nCompactLoop:'
    assert source.count(before)==1
    source=source.replace(before,'ldx #0\nlda X5ChrMode\nbpl CompactLegacy\ncmp #$84\nbeq CompactSpecial0\ncmp #$85\nbeq CompactSpecial0\nbne CompactDirect\nCompactLoop:')
    before='cpx #0\nbne CompactDirect\ncmp #$84\nbeq CompactSpecial0\ncmp #$85\nbeq CompactSpecial0\n'
    assert source.count(before)==1;source=source.replace(before,'')
    source=source.replace('CompactSpecial4:\n','CompactSpecial0:\njsr $a9c0\nbcs CompactStore\nCompactSpecial4:\n')
    before='CompactSpecial0:\njsr $a9c0\njmp CompactStore\n'
    assert source.count(before)==1;source=source.replace(before,'')
    for before,after in(
        ('ldx #0\n','ldx #116\n'),
        ('cpx #4\n','cpx #120\n'),('cpx #8\n','cpx #124\n'),('cpx #0\n','cpx #116\n'),
        ('lda X5ChrMode,x','lda X5ChrMode-116,x'),
        # Force absolute,X: zero-page,X would wrap the source to $47..$52.
        ('lda CurrentCHRBank,x','.byte $bd,$d3,$00'),
        ('sta $5120,x','sta $50ac,x'),
        ('inx\ncpx #12\nbne CompactLoop','inx\nbpl CompactLoop')):
        if before=='cpx #0\n':continue
        assert source.count(before)>=1,before
        source=source.replace(before,after)
    publisher=Copy.assembler().assemble(declarations+source,{'LOCAL':(0xa0d3,129)})
    assert len(publisher['images']['LOCAL'])==129,len(publisher['images']['LOCAL'])
    return dict(copy_before=old['copy'],copy_after=old['copy'],
        publisher_source=source,publisher_before=original['images']['LOCAL'],
        publisher_after=publisher['images']['LOCAL'].ljust(129,b'\xea'),publisher_program=publisher,
        copy_used=99,publisher_used=129)


def parent_compose(raw):
    with patch.object(Parent.Parent.Parent,'bridge',Bridge):return Parent.compose(raw)


def local(raw,reverse=False):
    p=program();image=bytearray(raw)
    for bank,pc,key in((116,0xc999,'copy'),(62,0xa0d3,'publisher')):
        before,after=p[key+'_before'],p[key+'_after']
        if reverse:before,after=after,before
        at=off(bank,pc);assert image[at:at+len(before)]==before,(key,'Exact local preimage')
        image[at:at+len(after)]=after
    return bytes(image)


def compose(raw):return local(parent_compose(raw))


def inverse(image,raw):
    restored=local(image,True)
    with patch.object(Parent.Parent.Parent,'bridge',Bridge):return Parent.inverse(restored,raw)


class Bus(list):
    def __init__(self,raw):
        super().__init__([0]*65536)
        self[0x8000:0xa000]=raw[off(126,0x8000):off(126,0x8000)+8192]
        self[0xa000:0xc000]=raw[off(62,0xa000):off(62,0xa000)+8192]
        self[0xc000:0xe000]=raw[off(116,0xc000):off(116,0xc000)+8192]
        self[0xe000:]=raw[off(127,0xe000):off(127,0xe000)+8192]
        self.events=[]
    def __setitem__(self,at,v):
        if hasattr(self,'events')and isinstance(at,int):self.events.append((at,v))
        super().__setitem__(at,v)


def execute(m,start,regs):
    c=MPU(memory=m,pc=start);c.a,c.x,c.y,c.p,c.sp=regs;c.stPushWord(0x3fff);m.events=[]
    for _ in range(8000):
        if c.pc==0x4000:break
        assert m[c.pc]!=0,('BRK',hex(c.pc))
        c.step()
    else:raise AssertionError(('Timeout',hex(c.pc)))
    return (c.a,c.x,c.y,c.p,c.sp),[r for r in m.events if not 0x100<=r[0]<0x200],c.processorCycles


def copy_units(raw,new):
    memories=Bus(raw),Bus(new);groups={};cases=0;sample={}
    shapes=((0,0x0300),(1,0x0301),(127,0x03ff),(248,0x067f),(255,0x06ff),(255,0x7f00),(255,0xff00),(0,0x7eff))
    for count in range(256):
        for repeat in(0,1):
            for shape,(y,pointer)in enumerate(shapes):
                for flags in(0x30,0x34,0x70,0x7c):
                    values=[]
                    for m in memories:
                        for i in range(512):
                            at=(pointer+i)&65535
                            if at<0x8000:list.__setitem__(m,at,(i*73+19)&255)
                        length=count or 256;end_y=y if repeat else(y+length)&255
                        terminator=(pointer+end_y+1)&65535
                        list.__setitem__(m,terminator,0)
                        list.__setitem__(m,0,pointer&255);list.__setitem__(m,1,pointer>>8)
                        list.__setitem__(m,0x2002,128)
                        values.append(execute(m,0xc999,(0xa5,count,y,flags|repeat,0xe0)))
                    a,b=values
                    assert a[:2]==b[:2],('Full copy public/writes',count,repeat,shape,flags,a[:2],b[:2])
                    assert sum(at==0x2007 for at,_ in a[1])==length
                    delta=b[2]-a[2]
                    assert delta<=0,('Copy regression',count,repeat,shape,delta)
                    key='repeat'if repeat else'chunk_exact'if count and count%8==0 else'chunk_tail'if count>=8 else'short_or_256'
                    g=groups.setdefault(key,dict(cases=0,min_delta=delta,max_delta=delta));g['cases']+=1
                    g['min_delta']=min(g['min_delta'],delta);g['max_delta']=max(g['max_delta'],delta)
                    if shape==0 and flags==0x30:sample[str((count,repeat))]=delta
                    cases+=1
    return dict(passed=True,cases=cases,groups=groups,common_literal_cycle_deltas={str(n):sample[str((n,0))]for n in(4,8,16,19,20,24,32,64,0)},
        equality='Full actual SEC/TYA/ADC pointer continuation, next real UpdateScreen header/terminator and RTS: exact AXYP/SP and ordered nonstack writes, including every PPUDATA byte and both pointer stores.',
        count0_is_256=True,source_pointer_Y_and_16bit_wrap=True)


def publisher_units(raw,new):
    memories=Bus(raw),Bus(new);cases=0;groups={}
    def case(seed,flags,override,fixed_modes=None):
        nonlocal cases
        modes=fixed_modes if fixed_modes is not None else[(seed+i*37)&255 for i in range(12)]
        lows=[(seed//256+i*71)&255 for i in range(12)]
        # Each mode and low byte independently covers every byte across cases.
        values=[]
        for m in memories:
            list.__setitem__(m,slice(0x73e0,0x73ec),modes)
            list.__setitem__(m,slice(0x147,0x153),lows)
            for at,value in zip((0x7e05,0x7e06,0x73ec,0x7d9e,0x7d9f,0x73ed),override):list.__setitem__(m,at,value)
            m.events=[];values.append(execute(m,0xa0d3,(0xa5,(seed*13)&255,(seed*17)&255,flags,0xe0)))
        a,b=values;assert a[:2]==b[:2],('Publisher public/writes',seed,flags,override,a[:2],b[:2])
        delta=b[2]-a[2];assert delta<=0,('Publisher regression',seed,flags,override,delta)
        groups[delta]=groups.get(delta,0)+1;cases+=1
    for seed in range(65536):case(seed,0x35|(seed&0xc8),(0,0,0,0,0,0))
    for flags in range(256):
        for special in range(16):
            case(flags*257,flags,(special&1,flags,(special>>1)&3,(special>>3)&1,flags^91,flags^37))
    for mode in range(256):
        case(mode*257,0x75,(0,0,0,0,0,0),[mode]*12)
        for slot in range(12):
            modes=[0]*12;modes[slot]=mode
            case(mode*257,0x75,(0,0,0,0,0,0),modes)
    # A direct per-instruction address/index correspondence covers all12 slots.
    addresses=[]
    for slot in range(12):
        x=116+slot
        assert 0x736c+x==0x73e0+slot and 0xd3+x==0x147+slot and 0x50ac+x==0x5120+slot
        assert bool((x+1)&128)==(slot==11)
        assert(x==120)==(slot==4)and(x==124)==(slot==8)and(x==116)==(slot==0)
        addresses.append([slot,x,0x736c+x,0xd3+x,0x50ac+x])
    return dict(passed=True,cases=cases,cycle_deltas=groups,all256_incoming_statuses=True,
        original_slot0_shim_literal=True,ordered_25_mapper_writes_exact=True,all_mode_low_byte_pairs=True,
        effective_address_correspondence=addresses,
        equality='Exact AXYP/SP and every ordered nonstack write including all5130/5120..512B writes. Input X restored. Y retains the exact original legacy/special/direct lifetime.',
        hardware_read_scope='Rebased LDA absolute,X adds ordinary RAM dummy reads0047..0052; rebased STA absolute,X dummy reads5020..502B are unmapped MMC5 addresses. No PPU/APU/IRQ status read is introduced.')


def main(output,stage):
    raw=ROM.read_bytes();p=program();image=compose(raw)
    assert inverse(image,raw)==raw
    path=output/'receipt.json';q=json.loads(path.read_bytes())if path.exists()else{}
    if q.get('candidate_SHA256')and q['candidate_SHA256']!=H(image):
        old={k:q[k]for k in('candidate_SHA256','source_SHA256','publisher_units','actual_menu_NMI')if k in q}
        old['disposition']='Superseded: fullNMI gains4/9cycles did not meet20-cycle target; ordinary0 shim tax removed in current child.'
        q=dict(superseded_trial=old)
    q.update(source_only=True,Mesen=False,ROM_files=0,installable=False,source_SHA256=H(Path(__file__).read_bytes()),
        parent_SHA256=H(raw),marker4_V4_SHA256=H(parent_compose(raw)),candidate_SHA256=H(image),inverse_exact=True,
        copy_bytes=p['copy_used'],copy_owner_bytes=99,publisher_bytes=p['publisher_used'],publisher_owner_bytes=129,
        dependencies={Path(m.__file__).name:H(Path(m.__file__).read_bytes())for m in(Parent,Bridge,Copy,Pub)})
    output.mkdir(parents=True,exist_ok=True)
    q['rejected_copy_trial']=dict(shared_end_regresses_repeat_cycles=3,disposition='Rejected; installed99-byte copy is completely literal.')
    if stage=='copy':q['copy_units']=copy_units(raw,local(raw))
    elif stage=='publisher':q['publisher_units']=publisher_units(raw,local(raw))
    elif stage=='menus':
        import qualify_menu_nmi_header_transport_1215 as Transport
        q['actual_menu_NMI']=Transport.busy_and_imported(raw,local(raw))
    q['qualified_components']=bool(q.get('publisher_units'))and bool(q.get('actual_menu_NMI'))
    path.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MENU_DEADLINE',stage,H(image),q.get(stage+'_units',{}),flush=True)
    assert ROM.read_bytes()==raw


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',choices=('layout','copy','publisher','menus'),required=True)
    args=a.parse_args();main(args.output,args.stage)
