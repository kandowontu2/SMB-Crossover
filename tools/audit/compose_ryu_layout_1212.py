"""Conditional original NG data/core layout on the delivered TMNT image.

This component changes no host admission/lifecycle code. The four pure-Ryu
streams become writable only when root installs the matching raw10 host.
Preimages come from retained source records and an unchanged E127 peer;
inverse never requires a saved ROM or the obsolete Ryu allocator.
"""
from functools import lru_cache
from pathlib import Path
from unittest.mock import patch
import json

import compose_tmnt_joint_1212 as Parent
import compose_ryu_music_cycles_1212 as Native
import optimize_ryu_readers_1212 as Readers
import compose_ff_transport_1212 as Transport

ROOT,H,off=Parent.ROOT,Parent.H,Parent.off
Joint=Parent.Host.Joint
PARENT='0ccae9e2db61ea462ff40cb7136fb21a31d7d830ce50cf797d3374e3b6f9b144'
OUT=ROOT/'build/ryu-layout-1212/receipt.json'
PROOF=ROOT/'docs/qa/tmnt-joint-1212.json'
PROOF_SHA='e7b92e3d3af7bdb39bde941b3654e78b15c10e809cff2cafaad2ef0be016a2f9'
READERS=ROOT/'docs/qa/ryu-cpu-readers-1211.json'
READERS_SHA='b61a67779df17621c6d8759ca77611337ceb2238186d3950c9d45fb62a22338a'
DMC=ROOT/'docs/qa/ryu-dmc-closure-v2-1211.json'
DMC_SHA='680b8f84a17de1d4c02f5a2607da583d28b996524077d0944fdf50edda076293'
DESTRUCTIVE=(16,17,18,19)
OLD_FAMILY10=(16,17,18,19,20,21,46,54,55,56,57)
MOVE13,SOURCE_SAMPLE=335068,340283
LOW,HIGH,CORE,E=53,54,55,110
DISPLACED=(0x8044,0x8153,0xc9d9)
ROOT_RESERVED=((38,0xc01c,0xc023),(55,0xcf14,0xd000),(110,0xfd52,0xfd66))
SLOTS={'RY_CORE':0xc000,'RY_DISPLACED_SOURCE':0xc9d9,'RY_DISPLACED_HIGH':0xcae8,'RY_LOAN':0xcc13,'RY_DISPATCH':0xcee2}


def ranges(values):
    result=[]
    for at in sorted(values):
        if result and result[-1][1]==at:result[-1][1]+=1
        else:result.append([at,at+1])
    return result


@lru_cache(None)
def authority():
    assert H(PROOF.read_bytes())==PROOF_SHA
    t=json.loads(PROOF.read_bytes())
    assert t['passed'] and t['candidate_SHA256']==PARENT
    for name,digest in t['bindings'].items():
        assert H((ROOT/'tools/audit'/name).read_bytes())==digest, name
    for path,digest in ((READERS,READERS_SHA),(DMC,DMC_SHA)):
        assert H(path.read_bytes())==digest
    readers,closure=(json.loads(p.read_bytes())for p in(READERS,DMC))
    assert readers['passed'] and readers['all65_original_songs'] and closure['passed']
    assert min(a for a,z in readers['conservative_ROM_CPU_half_open'])==0x81e0
    assert readers['source_sample1024B_cpu_unread'] and readers['sample_padding255B_DMC_unread']
    q=Joint.authority()
    assert len(q['packing']['placements'])==54
    records={r['id']:r for r in q['records']}
    for identity in DESTRUCTIVE:
        assert records[identity]['owners']==[10]
        assert all(r['family']==10 for r in records[identity]['uses'])
    return q,readers,closure


@lru_cache(None)
def record_bytes(identity):
    q=authority()[0]
    row=next(r for r in q['records']if r['id']==identity)
    a,z=row['span']
    data=Joint.source_music(a,z-a)
    assert len(data)==row['bytes'] and H(data)==row['SHA256'], identity
    return bytes(data)


def packed_before(at,size):
    """Source-reconstruct a currently packed range, requiring full ownership."""
    q=authority()[0]
    out=bytearray(size)
    covered=bytearray(size)
    for r in q['packing']['placements']:
        a,z=r['new_span']
        lo,hi=max(a,at),min(z,at+size)
        if lo<hi:
            out[lo-at:hi-at]=record_bytes(r['id'])[lo-a:hi-a]
            covered[lo-at:hi-at]=bytes([1])*(hi-lo)
    assert all(covered), ('Not wholly source-owned packed data',at,size)
    return bytes(out)


@lru_cache(None)
def baseline():
    p=Native.component()
    receipt=ROOT/'build/ryu-music-cycles-1212/receipt.json'
    proof=json.loads(receipt.read_bytes())
    assert proof['passed'] and proof['complete']
    for name,data in p['images'].items():
        r=proof['stages']['initial']['assembled'][name]
        assert len(data)==r['bytes'] and H(data)==r['SHA256'],name
    assert len(p['images']['RY_CORE'])==2521
    assert p['APIs']['Init']==0xc86d and p['APIs']['Play']==0xc8e1
    return p


def program(component=None):
    """Return source component, physical views and fixed placement metadata.

    A separately qualified reader component may replace the baseline while
    retaining2521 core bytes, the same two raw windows and fixed CC13/CEE2.
    Its Init/Play PCs are taken from the supplied component's APIs.
    """
    q,reader,closure=authority()
    old=baseline()
    p=Readers.component(displaced=True,swapped=True)if component is None else component
    assert p.get('reader_optimization',{}).get('swapped_windows'), 'Qualified swapped-window component required'
    assert len(p['images']['RY_CORE'])==2521
    assert p['data_images']==old['data_images'] and p['sample_image']==old['sample_image']
    assert p['source_head']==old['source_head'] and p['source_tail']==old['source_tail']
    assert p['APIs']['LoanBridge']==0xcc13 and p['APIs']['Dispatch']==0xcee2
    assert len(p['images']['RY_LOAN'])<=0xcee2-0xcc13 and len(p['images']['RY_DISPATCH'])==50
    original_low,original_high=map(bytes,p['data_images'])
    assert len(original_low)==len(original_high)==8192
    prefix=packed_before(off(LOW,0xa000),0x153)
    # A live compressed suffix is not an IRQ clone. A mounting core must
    # therefore keep physical126 fixed and read this window through A.
    irq_matches=prefix[:68]==p['fixed_irq']
    low=prefix+original_low[0x153:]
    high=bytes(p['fixed_irq'])+original_high[68:]
    displaced=original_low[68:0x153]
    assert len(displaced)==271 and DISPLACED==(0x8044,0x8153,0xc9d9)
    images={k:bytes(v)for k,v in p['images'].items()}
    images['RY_DISPLACED_SOURCE']=displaced
    images['RY_DISPLACED_HIGH']=original_high[:68]
    view=bytearray(packed_before(off(CORE,0xc000),8192))
    for name,data in images.items():
        pc=SLOTS[name]
        assert pc+len(data)<=0xd222
        view[pc-0xc000:pc-0xc000+len(data)]=data
        assert all(max(off(CORE,pc),off(b,a))>=min(off(CORE,pc)+len(data),off(b,z))for b,a,z in ROOT_RESERVED if b==CORE)
    # Complete17472B source survives despite the live15 overlay.
    rebuilt=bytes(p['sample_image'])+bytes(p['source_head'])+displaced+low[0x153:]+original_high[:68]+high[68:]+bytes(p['source_tail'])
    _,nsf,_=Native.Ry.Base.B.source()
    assert rebuilt==nsf[128:] and len(rebuilt)==17472
    return dict(ry=p,images=images,view=bytes(view),raw_images=(bytes(low),high),data_images=(bytes(low),high),
      source_data_images=(original_low,original_high),source_displaced=displaced,sample_image=bytes(p['sample_image']),
      APIs=dict(p['APIs']),symbols=dict(p['symbols'],RyLayoutDisplaced=0xc9d9),
      source=p['source'],assembly=p['source'],instructions=[dict(r,bank=CORE)for r in p['instructions']],
      native_source_SHA256=H(nsf),source_complete_reconstruction_SHA256=H(rebuilt),
      source_reader_domains=reader['conservative_ROM_CPU_half_open'],root_reserved=ROOT_RESERVED,
      live15_prefix_matches_IRQ68=irq_matches,physical54_IRQ68_exact=high[:68]==p['fixed_irq'],native_mountable=False,
      swapped_component_selected=True,
      swapped_mapping=dict(lower8_bank=54,A_bank=53,virtual_pointer_xor=0x20,high_prefix_CPU=[0xcae8,0xcb2c]),
      generic_boundary_limit='Swapped B6lower/B5A component implements both displaced-prefix aliases. Current layout contains no host admission; root must qualify the combined host/IRQ/native image.')


def _rows(reference,component=None):
    reference=bytes(reference)
    assert len(reference)==2097168
    q=authority()[0]
    placements={r['id']:r for r in q['packing']['placements']}
    p=program(component)
    rows=[]
    def add_at(at,data,role,before=None):
        data=bytes(data)
        before=packed_before(at,len(data))if before is None else bytes(before)
        assert len(before)==len(data)
        cursor=0
        while cursor<len(data):
            pos=at+cursor
            count=min(len(data)-cursor,8192-((pos-16)&8191))
            b=(pos-16)//8192
            pc=(0xe000 if b==E else 0xc000 if b in(CORE,38)else 0xa000)+((pos-16)&8191)
            x,y=before[cursor:cursor+count],data[cursor:cursor+count]
            if x!=y:rows.append(dict(bank=b,PC=pc,offset=pos,before=x,after=y,role=role))
            cursor+=count
    # Source-backed retained-score copy; no new codec or old allocator.
    add_at(MOVE13,record_bytes(13),'literal retained record13 relocation')
    root=placements[13]['new_root']
    target=((MOVE13-16)//8192,0xa000+((MOVE13-16)&8191))
    for pc,x,y in ((0xc0fc+13,root[0],target[0]),
                   (0xc0fc+66+13,root[1]&255,target[1]&255),
                   (0xc0fc+132+13,root[1]>>8,target[1]>>8)):
        add_at(off(38,pc),bytes([y]),'retained record13 descriptor',bytes([x]))
    add_at(SOURCE_SAMPLE,p['sample_image'],'literal complete1024B NG sample source')
    # Preserve every byte of the live15 suffix, not only the firstIRQ68.
    add_at(off(LOW,0xa153),p['raw_images'][0][0x153:],'NG original raw low after live15 suffix')
    add_at(off(HIGH,0xa000),p['raw_images'][1],'NG original raw high')
    for name,data in p['images'].items():
        add_at(off(CORE,SLOTS[name]),data,'NG '+name)
    peer=reference[off(127,0xf980):off(127,0xf980)+769]
    add_at(off(E,0xf980),p['sample_image'][:769],'closed769B NG DMC E110 mirror',peer)
    rows.sort(key=lambda r:r['offset'])
    assert all(a['offset']+len(a['after'])<=b['offset']for a,b in zip(rows,rows[1:]))
    assert not any(r['bank']==102 for r in rows)
    for r in rows:
        assert all(max(r['offset'],off(b,a))>=min(r['offset']+len(r['after']),off(b,z))for b,a,z in ROOT_RESERVED)
    return tuple(rows)


def plan(raw,component=None):
    raw=bytes(raw)
    assert H(raw)==PARENT,('Exact TMNT parent required',H(raw))
    rows=_rows(raw,component)
    for r in rows:
        assert raw[r['offset']:r['offset']+len(r['before'])]==r['before'],('Source preimage mismatch',r['role'],r['offset'])
    return rows


def apply(raw,rows,reverse=False):
    raw=bytes(raw)
    out=bytearray(raw)
    for r in rows:
        x,y=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        at=r['offset']
        assert raw[at:at+len(x)]==x,(r['role'],at,reverse)
        out[at:at+len(y)]=y
    return bytes(out)


def compose(raw,component=None):
    return apply(raw,plan(raw,component))


def inverse(image,component=None):
    image=bytes(image)
    # E127 peer is retained outside every row. All remaining preimages are
    # original encoded source blobs or their authenticated descriptor roots.
    raw=apply(image,_rows(image,component),True)
    assert H(raw)==PARENT,('Inverse did not recover exact TMNT parent',H(raw))
    assert compose(raw,component)==image
    return raw


def parent():
    observed=Parent.ROM.read_bytes()
    if H(observed)not in(PARENT,Parent.PARENT):
        observed=Transport.inverse(observed)
        assert H(observed)==PARENT
    class MemoryROM:
        def read_bytes(self):return observed
    # Normalize only the authenticated three FF transport records. No old
    # allocator, backup or write to the installed nightly is involved.
    with patch.object(Parent,'ROM',MemoryROM()):
        image=Parent.compose(Parent.parent())
    assert H(image)==PARENT
    return image


def describe(raw,component=None):
    bindings={str(path.resolve().relative_to(ROOT)):H(path.read_bytes())for path in
      (Path(__file__),Path(Parent.__file__),Path(Native.__file__),Path(Readers.__file__),Path(Transport.__file__),Joint.REVIEW,PROOF,READERS,DMC,
       ROOT/'build/ryu-music-cycles-1212/receipt.json',Native.Ry.Base.B.source()[0])}
    q,reader,closure=authority()
    p=program(component)
    rows=plan(raw,component)
    image=apply(raw,rows)
    assert inverse(image,component)==raw
    selectors=Joint.selectors()
    gate_before=raw[off(38,0xc01c):off(38,0xc01c)+7]
    assert gate_before==selectors[28:35]
    gate_uses=[]
    for record in q['records']:
        for use in record['uses']:
            index=63*use['table']+(use['family']-6)*7+use['role']
            if 28<=index<35:
                assert use['family']==10 and use['table']==0
                gate_uses.append(dict(selector_index=index,record=record['id'],**use))
    assert len(gate_uses)==7
    placements={r['id']:r for r in q['packing']['placements']}
    variations=[]
    for r in placements.values():
        a,z=r['new_span']
        if raw[a:z]!=record_bytes(r['id']):
            assert r['id'] not in (*DESTRUCTIVE,13,15),('Participating source changed',r['id'])
            variations.append(dict(id=r['id'],current_SHA256=H(raw[a:z]),old_SHA256=r['SHA256']))
    # Only the four pure-Ryu bodies fund this layout; the relocated13 body
    # becomes free atomically after its literal copy and root update.
    pool=[placements[i]['new_span']for i in DESTRUCTIVE]+[placements[13]['new_span']]
    merged=[]
    for a,z in sorted(pool):
        if merged and a<=merged[-1][1]:merged[-1][1]=max(z,merged[-1][1])
        else:merged.append([a,z])
    pool=merged
    covered=[]
    for r in rows:
        if r['bank']in(38,E):continue
        a,z=r['offset'],r['offset']+len(r['after'])
        assert any(lo<=a<z<=hi for lo,hi in pool),('Allocation unfunded',r['role'],a,z)
        covered.append([a,z])
    retained=[]
    for identity,r in sorted(placements.items()):
        if identity in DESTRUCTIVE:continue
        a=MOVE13 if identity==13 else r['new_span'][0]
        original=record_bytes(identity)if identity==13 else raw[r['new_span'][0]:r['new_span'][1]]
        assert image[a:a+r['bytes']]==original,('Current protected packed span changed',identity)
        root=(image[off(38,0xc0fc+identity)],int.from_bytes(bytes((image[off(38,0xc0fc+66+identity)],image[off(38,0xc0fc+132+identity)])),'little'))
        expected=((a-16)//8192,0xa000+((a-16)&8191))if identity==13 else(
          raw[off(38,0xc0fc+identity)],int.from_bytes(bytes((raw[off(38,0xc0fc+66+identity)],raw[off(38,0xc0fc+132+identity)])),'little'))
        assert root==expected,('Live descriptor changed',identity,root,expected)
        retained.append(identity)
    assert len(retained)==50
    assert image[429071:434531]==raw[429071:434531]==record_bytes(15)
    _,nsf,_=Native.Ry.Base.B.source()
    for row in reader['conservative_ROM_CPU_half_open']:
        for at in range(*row):
            if at<0xc000:
                mapped=p['images']['RY_DISPLACED_HIGH'][at-0xa000]if 0xa000<=at<0xa044 else image[off(LOW if at<0xa000 else HIGH,at)]
                assert mapped==Native.Ry.Base.B.source_byte(nsf,at)
    # All named current native owners, hardware126 and A102 stay literal.
    for bank in(7,42,43,46,47,48,49,50,51,63,100,101,102,103,104,105,106,107,108,109,111,115,119,120,125,126,127):
        at=off(bank,0xa000)
        assert image[at:at+8192]==raw[at:at+8192],bank
    for bank,a,z in ROOT_RESERVED:
        assert image[off(bank,a):off(bank,a)+z-a]==raw[off(bank,a):off(bank,a)+z-a]
    assert image[:16]==raw[:16] and image[1048592:]==raw[1048592:]
    result=dict(passed=True,source_only=True,ROM_files=0,Mesen=False,host_mounted=False,physical_lease_granted=False,
      parent_SHA256=PARENT,candidate_SHA256=H(image),inverse_source_only=True,bindings=bindings,
      APIs=p['APIs'],core_bank=CORE,raw_banks=[LOW,HIGH],
      images={k:dict(PC=SLOTS[k],bytes=len(v),SHA256=H(v))for k,v in p['images'].items()},
      moved_only_retained_record=13,moved13_file=[MOVE13,MOVE13+5215],
      preserved_record15_file=[429071,434531],preserved_live15_low_prefix=[0xa000,0xa153],
      live15_prefix_matches_IRQ68=p['live15_prefix_matches_IRQ68'],native_mountable=False,
      physical54_IRQ68_exact=p['physical54_IRQ68_exact'],swapped_mapping=p['swapped_mapping'],baseline_B5_lower_mapping_rejected=True,
      displaced_source=[0x8044,0x8153],displaced_CPU=[0xc9d9,0xcae8],
      full_sample_source_file=[SOURCE_SAMPLE,SOURCE_SAMPLE+1024],DMC_E110=[0xf980,0xfc81],
      complete17472B_source_reconstructs=True,source_NSF_SHA256=p['native_source_SHA256'],
      declared_virtual_reader_data_preserved_with_aliases=True,swapped_component_selected=True,retained_records_exact=retained,
      prior_authority_nonparticipating_span_variations=variations,
      conditional_retired_record_ids=list(DESTRUCTIVE),conditional_source_pool=pool,
      source_pool_bytes=sum(z-a for a,z in pool),allocated_pool_bytes=sum(z-a for a,z in covered),
      root_reserved=[dict(bank=b,CPU=[a,z],bytes=z-a,conditional=True)for b,a,z in ROOT_RESERVED],
      conditional_C38_gate=dict(CPU=[0xc01c,0xc023],preimage_selector_IDs=list(gate_before),
        inbound_selector_uses=gate_uses,shared_record8_body_and_descriptor_preserved=True,
        requires_all_raw10_old_selector_reads_bypassed=True,no_gate_installed=True),
      rows=[{k:v for k,v in r.items()if k not in('before','after')}|dict(bytes=len(r['after']),before_SHA256=H(r['before']),after_SHA256=H(r['after']))for r in rows],
      generic_reader_scope=p['generic_boundary_limit'],
      prerequisites=['Install current raw10/Ryu/Thomas ingress and lifecycle atomically before retiring records16..19.',
        'Install qualified swapped B6lower/B5A readers; live15prefix is not IRQ68, both displaced prefixes must retain virtual reads.',
        'Root owns C55CF14..<D000 wrapper, E110FD52..<FD66 bridge and all A102/gate/status changes.',
        'Fresh live decoder/reader closure plus combined source/IRQ/NMI/native acceptance remain separate.'])
    for path,digest in bindings.items():assert H((ROOT/path).read_bytes())==digest,path
    return result


def main():
    raw=parent()
    q=describe(raw)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n',encoding='utf-8')
    print('RYU_LAYOUT '+json.dumps(dict(passed=q['passed'],candidate=q['candidate_SHA256'],rows=len(q['rows']),
      receipt_SHA256=H(OUT.read_bytes())),separators=(',',':')),flush=True)


if __name__=='__main__':main()
