"""Independent static review of bounded Cold/OAM and Colors-only children.

No child assembly, CPU, Mesen, ROM output or allocation occurs. Current4D9
is inverted only by its recorded exact journal, then local proposals rebind.
"""
from pathlib import Path
from hashlib import sha256
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
KEY='BGM_restore_Colors_independent_static_1225'
CURRENT='4d9a296b983a9c87cd25ead15cad8a97029dd835c6139d1694c125423d4c7967'
PARENT='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
OAM='c88b8b7134740ae541a60f7b7d35dd18567e43bc12d775ee290703ed95594f02'
COLORS='94dc87dcc3df4203091266951534ad6161de2d4b894227723f95e6c9532ec470'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)


def get(raw,b,p,n):return raw[off(b,p):off(b,p)+n]


def bind(raw,b,p,hexbytes):
    expected=bytes.fromhex(hexbytes);assert get(raw,b,p,len(expected))==expected
    return dict(physical_PRG=b,PC=f'{p:04X}',bytes=len(expected),hex=hexbytes,SHA256=H(expected))


def apply(raw,records,reverse=False):
    out=bytearray(raw)
    for r in records:
        a,b=(r['after'],r['before'])if reverse else(r['before'],r['after']);at=r['offset']
        assert len(a)==len(b)and out[at:at+len(a)]==a;out[at:at+len(a)]=b
    return bytes(out)


def decode_records(q):
    return [dict(offset=r['offset'],before=bytes.fromhex(r['before_hex']),after=bytes.fromhex(r['after_hex']))for r in q['records']]


def source_child(table,candidate,module,expected_source,raw):
    matches=[(k,q)for k,q in table.items()if isinstance(q,dict)and q.get('candidate_SHA256')==candidate and q.get('layout_only')]
    assert len(matches)==1,(candidate,[k for k,q in matches]);key,q=matches[0]
    assert q['passed']and q['parent_SHA256']==PARENT and q['source_SHA256']==expected_source
    assert H((ROOT/module).read_bytes())==expected_source
    rows=decode_records(q);image=apply(raw,rows);assert H(image)==candidate and apply(image,rows,True)==raw
    return rows,dict(path='build/music-page-wait-1215/receipt.json',key=key,
        canonical_insertion_SHA256=H(json.dumps(q,separators=(',',':')).encode()),source=module,source_SHA256=expected_source,
        candidate_SHA256=candidate,exact_inverse=True)


def disassemble(raw,b,start,end):
    m=MPU();m.memory[0xa000:0xc000]=raw[16+b*8192:16+(b+1)*8192];d=Disassembler(m);rows=[];pc=start
    while pc<end:
        n,text=d.instruction_at(pc);op,mode=m.disassemble[m.memory[pc]];assert op not in('???','BRK')
        operand=m.memory[pc+1]|m.memory[pc+2]<<8 if n==3 else m.memory[pc+1]if n==2 else None
        rows.append(dict(PC=f'{pc:04X}',op=op,mode=mode,operand=operand,text=text,hex=bytes(m.memory[pc:pc+n]).hex()));pc+=n
    assert pc==end;return rows


def review(current):
    assert H(current)==CURRENT
    layout_path=ROOT/'docs/qa/menu-audio-repairs-layout-1225.json';layout=json.loads(layout_path.read_bytes())
    assert layout['candidate_SHA256']==CURRENT and layout['parent_SHA256']==PARENT
    assert layout['source_SHA256']==H((ROOT/'tools/audit/compose_menu_audio_repairs_1225.py').read_bytes())
    raw=apply(current,decode_records(layout),True);assert H(raw)==PARENT
    proposals=json.loads((ROOT/'build/music-page-wait-1215/receipt.json').read_bytes())
    oam,ob=source_child(proposals,OAM,'tools/audit/study_bgm_cold_oam_mode0_1225.py',
        '72dcf52192dcfcdbae482762822d6d70909ae3f8f4bcf2797d1f60b5b8228ee2',raw)
    colors,cb=source_child(proposals,COLORS,'tools/audit/study_bgm_celeste_colors_scoped_1225.py',
        'a62d2e1c8c8368fc59464a3b117d0f9c4d941286e44ecf4cfcf1cc6ae49575c6',raw)
    assert len(oam)==1 and(oam[0]['offset'],len(oam[0]['before']))==(off(14,0xa3e5),250)
    assert[(r['offset'],len(r['before']))for r in colors]==[(off(81,0xbb9f),26),(off(81,0xbd10),6)]
    for r in oam+colors:assert current[r['offset']:r['offset']+len(r['before'])]==r['before']
    oam_code=oam[0]['after']
    assert bytes.fromhex('ad460148a9018d4601209280688d4601')in oam_code
    assert bytes.fromhex('ad7107d00aa9008d0320a9028d1440ad7a078d0120ad79078d0020')in oam_code
    assert get(raw,14,0xa473,11)==oam_code[0xa473-0xa3e5:0xa47e-0xa3e5]
    exact=[bind(raw,126,0x8092,'ad4601d0034c2781ad450148a9be8d1551203da0aa688d15518a4c2281'),
        bind(raw,126,0x8122,'a2008e460160'),bind(raw,14,0xa338,'688d6a01a93e8d6c01a9a18d6d01a9e34c5a01'),
        bind(raw,14,0xa3cf,'68aa688d6a01a9588d6c01a9be8d6d01a9944c5a01'),
        bind(raw,81,0xbb9a,'adfd5fd01a'),bind(raw,81,0xbb9f,'8d6a01a9a08d6c01a9b08d6d01a9e2205a01a9018dfd5f4ccbbb'),
        bind(raw,81,0xbbd7,'8d6a01a9a08d6c01a9b08d6d01a9e2205a01a9018dfd5f4ccbbb'),
        bind(raw,81,0xbd10,'209abb4c35bf'),bind(raw,81,0xbd16,'a5100511051205130514051560eaea'),
        bind(raw,81,0xb6ec,'c904f0082016bdf0064ce4bf4cf2bfa2ff1860')]
    # Actual compiled public wrapper, not a host-source padding assumption.
    smc=raw[8208:8241];assert smc==bytes.fromhex('8d6201ad450148a9428d45018d1551a94220defa8d7901688d45018d1551a94260')
    # Exact duplicate arm has no direct same-bank or generated native
    # FarCall descriptor interior entries in the admitted authored image.
    page=raw[16+81*8192:16+82*8192];prg=raw[16:1048592]
    interior=[];old_colors_cont=[];descriptors=[]
    for i in range(8190):
        if page[i]in(0x20,0x4c):
            target=page[i+1]|page[i+2]<<8
            if 0xbb9f<=target<0xbbb9:interior.append((0xa000+i,target))
            if target==0xbd13:old_colors_cont.append(0xa000+i)
    for target in range(0xbb9f,0xbbb9):
        pattern=bytes((0xa9,target&255,0x8d,0x6c,1,0xa9,target>>8,0x8d,0x6d,1,0xa9,0xd1))
        if pattern in prg:descriptors.append(target)
    assert interior==old_colors_cont==descriptors==[]
    assert colors[0]['after']==bytes.fromhex('4cd7bbad7107d005a9008dfd5f209abb4c35bf')+b'\xea'*7
    assert colors[1]['after']==bytes.fromhex('4ca2bbeaeaea')
    pub=disassemble(raw,62,0xa03d,0xa154);special=disassemble(raw,62,0xa9c0,0xa9f3)
    assert pub[0]['op']=='LDA'and pub[0]['operand']==0x73ee
    # All publisher data writes are current CHR I/O or real PHP/PHA stack.
    writes=[r for r in pub+special if r['op']in('STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR')and r['mode']not in('imp','acc')]
    assert all(r['operand']in(0x5130,0x50ac,0x5120,0x5121,0x5122,0x5123,0x5124,0x5125,0x5126,0x5127,0x5128,0x5129,0x512a,0x512b)for r in writes)
    move=bytes.fromhex('a0008cde06a9f8')+b''.join(bytes((0x8d,(0x200+4*i)&255,(0x200+4*i)>>8))for i in range(64))+b'\x60'
    assert get(raw,4,0xa325,len(move))==move
    # Disjoint proposals can rebase over actual4D9 without replaying a host.
    joined=apply(apply(current,oam),colors);assert joined==apply(apply(current,colors),oam)
    assert apply(apply(joined,colors,True),oam,True)==current
    return dict(passed=True,source_only=True,CPU=False,Mesen=False,ROM_files=0,new_allocation=False,
        source_SHA256=H(Path(__file__).read_bytes()),current_SHA256=CURRENT,normalized_parent_SHA256=PARENT,
        current_layout_manifest_SHA256=H(layout_path.read_bytes()),OAM_binding=ob,Colors_binding=cb,
        current_rebased_joined_SHA256=H(joined),exact_inverse_to_current=True,byte_disjoint_commutation=True,
        native_preimages=exact,public_FarCall33=dict(start='015A',SHA256=H(smc),hex=smc.hex()),
        publisher=dict(entry='62:A03D',instructions=pub,special_leaf=special,
            return_first_use='Entry LDA73EE kills A/NZ before any consumer. Both Cold routes enter after PopZ CPX8(C1); gateway leaves X/Y and C/V/I/D unchanged before publisher.',
            gateway='8092 saves0145 on stack, selectsphysicalBE, JSRsameA03D, restoresphysicalshadow0145, returns via8122 LDX0/STX0146. OuterCold restores savedReload and complete savedAXYP.',
            PPU='Publisher/gateway contain no2000..2007 reads/writes. New2003/4014 do not edit v/t/w; native fresh-vblank and scroll writes remain.',
            transport='Nativegateway leaves A-shadowunloaned while physicalA62 is mapped. ExactHWNMIoff/I1 plus pending-edge retirement needs source/native timing qualification.'),
        SMC_first_use=dict(defined_before_call=['016A','016C','016D','0162'],
            caller_heads=['14:A335→A338','14:A3CC→A3CF'],
            return_latch='016E STA0179 precedes0178 immediate-read inside wrapper. Next actualcallee and interveningNMI indirect/preservation reads remain a dynamic first-use gate; no globalSMC projection.'),
        Colors=dict(duplicate_bytes=26,tail_jump=3,thunk=16,reserved_EAs=7,original_entry=6,
            no_inbank_interior_direct_entries=True,no_generated_interior_FarCall_descriptors=True,BD13_external_direct_entries=[],
            live_BD16_helper_and_B6F0_reader_literal=True,
            flags='Mode!=0 unchangedcold/warm Ensure via originalpublicEnter. Mode0clear onlyColors path; guard X/Y/C/V/I/D preserved and Ensure firstLDA kills guardA/NZ.',
            stack='BD10 JMPthunk retainscallerframe; thunkJSREnsure changes one private returnPC but no frame depth. Exactfullcaller and frame-reader proof remains dynamic.'),
        hidden_OAM=dict(source_clear='4:A325 writesF8 to all64Y bytes andresets06DE; exact200B bound',source_SHA256=H(move),
            DMA='Mode0only: OAMADDR0 thenDMA2 copiesall256nativepage2bytes; 256transfer wrapsOAMADDR back0. No page2 memory writes orcontrollerpolls.',
            required_gate='Actualcompletepage2beforeDMA, including hiddenY and retainedtile/attr/X/02FB markers, mustmatchnativeproducer. Clearer source alone is not a completed-avatar proof.'),
        pending=['Mount fullcold/warm publiccalls and actualcaller0179 first-use','Colors finite ABI/entry stack and CF→Celeste actualproducer','Root nativeDMA/DMC/vblank/OAM/visibility and late-edge chronology'])


def save(path,q):
    old=path.read_bytes();text=old.decode();assert KEY not in json.loads(old);end=text.rfind('}')
    add=(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(q,separators=(',',':'))
    temp=path.with_name('receipt.restore-review.tmp');temp.write_bytes((text[:end]+add+text[end:]).encode());assert path.read_bytes()==old;temp.replace(path)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    q=review((Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes());save(a.output/'receipt.json',q)
    print('BGM_RESTORE_STATIC_REVIEW',q['passed'],q['current_rebased_joined_SHA256'],H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
