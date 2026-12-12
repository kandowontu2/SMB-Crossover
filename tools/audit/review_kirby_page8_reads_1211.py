"""Read-only capacity review of delivered709e C108:D000..<E000.

Actual full raw page is loaded. No ROM, mapper, source cut, or lease is
produced. Registered ordinary initialized source APIs only.
"""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import traceback

import compose_kirby_smb3_host_1211 as C
import check_kirby_v4_complete_cycles_1211 as Complete
import check_shared_tail_residency_1130 as Residency
import prince_cold_header_compact_1130 as Private

ROOT=C.ROOT;H=C.H
OUT=ROOT/'build/kirby-page8-read-review-1211/receipt.json'
CURRENT='709e8aa39958852f7a8d52735baea0e33d2b43c77bb8a4e53ff056462774d0eb'
READS={'LDA','LDX','LDY','CMP','CPX','CPY','AND','ORA','EOR','ADC','SBC','BIT'}


def spans(values):
    out=[]
    for value in sorted(values):
        if out and out[-1][1]==value:out[-1][1]+=1
        else:out.append([value,value+1])
    return out


def golden():
    q=json.loads((ROOT/'docs/qa/kirby-smb3-music-components-1211.json').read_bytes());found={}
    def walk(v):
        if isinstance(v,dict):
            if 'recurrence_state_SHA256'in v:
                key=int(v['track']);value=v['recurrence_state_SHA256']
                assert key not in found or found[key]==value
                found[key]=value
            for z in v.values():walk(z)
        elif isinstance(v,list):
            for z in v:walk(z)
    walk(q);return found


class Bus(list):
    def __init__(self,image):
        super().__init__([0]*65536);self.image=image;self.tags=[126,104,108,109]
        self.pc=0;self.fetch=(0,0);self.page8=Counter();self.page8_sites=set()
        self.rom_data=defaultdict(set);self.mapper=defaultdict(set);self.pointers=defaultdict(set)
        self.logical_apu=bytearray(24);self.logical_stores=0;self.minimum=255
    def peek(self,key):
        if key>=0x8000:
            bank=self.tags[(key-0x8000)//8192];return self.image[C.off(bank,key)]
        return list.__getitem__(self,key)
    def __getitem__(self,key):
        if not isinstance(key,int):return list.__getitem__(self,key)
        if key==0x4015:return 0
        if key>=0x8000:
            bank=self.tags[(key-0x8000)//8192];kind='fetch'if self.fetch[0]<=key<self.fetch[1]else'data'
            if kind=='data':self.rom_data[bank].add(key)
            if bank==108 and key&8191>=0x1000:
                self.page8[kind]+=1;self.page8_sites.add((self.pc,key,kind))
            return self.peek(key)
        return list.__getitem__(self,key)
    def __setitem__(self,key,value):
        assert isinstance(key,int)and key<0x8000,('Core wrote ROM',hex(key))
        if 0x5114<=key<=0x5117:
            self.tags[key-0x5114]=value&127;self.mapper[key].add(value&255)
        return list.__setitem__(self,key,value&255)


def projected(m):
    zp=bytearray(256)
    for original,alias in C.Kirby.V1.ZP.items():
        value=m.peek(alias)
        if original==0x25:
            assert value in(0,0x76);value=6 if value else 0
        zp[original]=value
    return bytes(zp)+bytes(0x400)+bytes(list.__getitem__(m,slice(0x7600,0x7800)))+bytes(list.__getitem__(m,slice(0x7400,0x7408)))+bytes(m.logical_apu)


def replay(image,track):
    p=C.program();s=p['symbols'];m=Bus(image);c=C.Kirby.NesMPU(memory=m)
    list.__setitem__(m,s['SelectedCharacter'],13)
    list.__setitem__(m,slice(0x7400,0x7408),[0,1,2,3,8,8,8,8])
    heads={r['pc']for r in p['c']['instructions']};first,period=Complete.WITNESSES[track];boundary=None
    writers={s[label]:(at,indexed)for label,at,indexed in(
        ('JWrite0X',0x4000,True),('JWrite4X',0x4004,True),('JWrite8X',0x4008,True),('JWriteCX',0x400c,True),
        ('JWrite10',0x4010,False),('JWrite12',0x4012,False),('JWrite13',0x4013,False),
        ('JWrite15',0x4015,False),('JWrite17',0x4017,False))}
    instructions=0;maps=set()
    for tick in range(first+period+1):
        c.pc=s['KCallInit'if not tick else'KCallPlay'];c.a=track-1 if not tick else 0;c.x=c.y=0;c.p=0x20;c.sp=255;c.stPushWord(0x7eff)
        for _ in range(100000):
            if(c.pc,c.sp)==(0x7f00,255):break
            assert c.pc in heads and 0xc000<=c.pc<0xd000,('Compiled source CFG left funded executable',track,tick,hex(c.pc))
            m.pc=c.pc;op,mode=c.disassemble[m.peek(c.pc)];n=C.Kirby.V1.Study.SIZES[mode]
            assert op not in('BRK','???');m.fetch=(c.pc,c.pc+n)
            if c.pc in writers:
                at,indexed=writers[c.pc];at+=c.x if indexed else 0
                assert 0x4000<=at<=0x4017;m.logical_apu[at-0x4000]=c.a;m.logical_stores+=1
            if mode in('iny','inx'):
                ptr=m.peek(c.pc+1)
                if mode=='inx':ptr=(ptr+c.x)&255
                base=m.peek(ptr)|(m.peek((ptr+1)&255)<<8);effective=(base+(c.y if mode=='iny'else 0))&65535
                m.pointers[(c.pc,op,ptr)].add(effective)
            c.step();m.minimum=min(m.minimum,c.sp);instructions+=1
        else:raise AssertionError(('Full page8 source call bound',track,tick))
        maps.add(tuple(m.peek(0x7400+i)for i in range(8)))
        if tick==first:boundary=projected(m)
        if tick==first+period:assert projected(m)==boundary,('Complete deterministic source recurrence',track)
    expected=golden()
    if track in expected:assert H(boundary)==expected[track],('Independent original boundary bytes',track,H(boundary),expected[track])
    return dict(passed=True,track=track,play_calls=first+period,first=first,period=period,instructions=instructions,
        exact_recurrence=True,canonical_boundary_SHA256=H(boundary),independent_V4_boundary_matched=track in expected,
        real_raw_page_loaded=True,page8_reads=dict(m.page8),page8_read_sites=sorted(m.page8_sites),
        ROM_data_domains=[dict(bank=bank,CPU_half_open=spans(values),bytes=len(values))for bank,values in sorted(m.rom_data.items())],
        pointer_domains=[dict(PC=pc,op=op,ZP=ptr,effective_half_open=spans(values),bytes=len(values))for(pc,op,ptr),values in sorted(m.pointers.items())],
        mapper_values={str(at):sorted(values)for at,values in m.mapper.items()},logical_source_maps=[list(v)for v in sorted(maps)],
        ordered_logical_APU_stores=m.logical_stores,minimum_SP=m.minimum,source_status=0,
        physical_status_scope='Only terminal bit4 branch; sealed original tail proof establishes no future music-state/data-reader dependency.')


def static(image):
    p=C.program();s=p['symbols'];source,_=C.Kirby.V1.source();page=source[128+0x8000:128+0x9000]
    actual=image[C.off(108,0xd000):C.off(108,0xd000)+4096];assert actual==page and len(actual)==4096
    bounds=[]
    for name,blob in p['c']['images'].items():
        start=next(r['pc']for r in p['c']['instructions']if r['segment']==name)
        assert start+len(blob)<=0xd000
        assert image[C.off(108,start):C.off(108,start)+len(blob)]==blob
        bounds.append(dict(segment=name,CPU=[start,start+len(blob)],bytes=len(blob),SHA256=H(blob)))
    source_heads=C.Kirby.V1.closure(source)
    original_FF=[pc for pc in source_heads if pc>=0xff00]
    assert all(s[f'K{pc:04X}']<0xd000 for pc in original_FF)
    direct=[];indexed=[];tablelimits={s[name]:length for name,length in(
        ('JOldAddress',7),('JNewAddress',7),('JTokenBanks',10),('JCallLo',4),('JCallHi',4),
        ('B3PairTags',240),('B3PairValues',240),('B323IntroBanks',12),('B323IntroLo',12),('B323IntroHi',12),
        ('B323LoopBanks',12),('B323LoopLo',12),('B323LoopHi',12))}
    for row in p['c']['instructions']:
        pc=row['pc'];op,mode=C.Kirby.NesMPU.disassemble[image[C.off(108,pc)]]
        if op not in READS or mode not in('abs','abx','aby'):continue
        at=C.off(108,pc);target=int.from_bytes(image[at+1:at+3],'little')
        if target<0xc000:continue
        if mode=='abs':assert target<0xd000 or target>=0xe000;direct.append([pc,op,target])
        else:
            assert target in tablelimits,('Unclassified C-ROM indexed reader',hex(pc),op,mode,hex(target))
            end=target+tablelimits[target];assert end<=0xd000
            indexed.append(dict(PC=pc,op=op,mode=mode,table=target,length=tablelimits[target],CPU=[target,end]))
    sample=image[C.off(109,0xf980):C.off(109,0xf980)+993];assert sample==source[128+0x8c00:128+0x8fe1]
    trampoline=source[128+0x8f28:128+0x8f31]
    assert image[C.off(109,0xfca8):C.off(109,0xfca8)+9]==trampoline
    return dict(passed=True,page=dict(bank=108,CPU=[0xd000,0xe000],file=[C.off(108,0xd000),C.off(108,0xd000)+4096],
        bytes=4096,SHA256=H(actual),original_payload=[0x8000,0x9000],aliases=dict(fixed8=[0x9000,0xa000],A=[0xb000,0xc000],C=[0xd000,0xe000],E=[0xf000,0x10000])),
        executable_and_literal_tables=bounds,all_source_FF_code_redirected_below_D000=original_FF,
        direct_C_ROM_reads=direct,indexed_C_ROM_reads=indexed,
        indexed_domains='JMode0..3; sampletoken0..9; addresssearchY6..0; registeredrole0..11; dictionary tag0..239.',
        protected_DMC=dict(bank=109,CPU=[0xf980,0xfd61],bytes=993,SHA256=H(sample),
            original_source=[0x8c00,0x8fe1],source_trampoline=[0x8f28,0x8f31],retained_trampoline=[0xfca8,0xfcb1],trampoline_SHA256=H(trampoline)))


def consumers(image):
    authority=C.authority();placements=authority['packing']['placements']
    assert not any((a-16)//8192<=108<=(z-17)//8192 for a,z in(r['new_span']for r in placements))
    pub=image[C.off(79,0xa000):C.off(79,0xa000)+8192];public=[]
    for i in range(144):
        ix=pub[0x1975+i];tag=pub[0x1a33+ix];target=pub[0x18e5+i]|pub[0x1a05+ix]<<8
        if tag&127==108:public.append([i,tag,target])
    rda=[]
    for kind,count,bo,ho in Residency.RDA_TABLES:
        for i in range(count):
            if image[bo+i]&127==108:rda.append([kind,i,image[bo+i],image[ho+i]])
    assert not public and not rda
    chunks,layout,cookie,used=Private.extract(image)
    domains=[('PRG',image[16:1048592],16),('CHR',image[1048592:],1048592)]+[(f'private{i}',bytes(b),None)for i,b in enumerate(chunks)]
    patterns=[bytes.fromhex(v)for v in('a9ec8d1651','a9ec8da17d8d1651','a9ec8da17da9ec8d1651',
        'a9ec8d1551','a9ec205a01','a9ec4c5a01','a9ec205d01','a9ec4c5d01','a9ec20c280','a9ec4cc280','a9ec20c580','a9ec4cc580')]
    leads=[]
    rawsourcebanks={104,105,106,107}
    for name,data,base in domains:
        for pattern in patterns:
            pos=0
            while(pos:=data.find(pattern,pos))>=0:
                at=None if base is None else base+pos;bank=(at-16)//8192 if at is not None and at<1048592 else None
                pc=(0xe000 if bank in(109,110)else 0xc000 if bank==108 else 0xa000)+(pos&8191)
                role='unclassified'
                if bank in rawsourcebanks or(bank==108 and (at-16)&8191>=0x1000):role='literal original source data, not executable'
                elif at is not None and any(a<=at<z for a,z in(r['new_span']for r in placements)):role='retained encoded music data'
                elif bank in(109,110)and image[C.off(bank,0xfd84):C.off(bank,0xfd84)+8]==bytes.fromhex('a9ec8da17d8d1651')and at==C.off(bank,0xfd84):role='typed JCallBridge C108 publication'
                leads.append(dict(domain=name,file=at,bank=bank,CPU=pc,pattern=pattern.hex(),role=role));pos+=1
    assert not any(r['role']=='unclassified'for r in leads),('Unclassified108 publisher candidate',[r for r in leads if r['role']=='unclassified'])
    dmc=json.loads((ROOT/'docs/qa/kirby-dmc-review-1211.json').read_bytes())['stages']['descriptor_closure']
    assert dmc['passed']and dmc['full_future_source_descriptor_domain_closed']
    for rate,address,length,*_ in dmc['configurations']:
        first=0xc000+64*((address+0xf6)&255);end=first+16*length+1
        assert 0xf980<=first<end<=0xfd61
    return dict(passed=True,public144_bank108_targets=public,RDA224_bank108_targets=rda,
        no_retained_54_music_record_intersects_bank108=True,canonical_publisher_leads=leads,
        decoded_private_roles_SHA256=[H(bytes(b))for b in chunks],cookie=cookie.hex(),
        DMC_registered_Kirby_configs=8,DMC_Kirby_range=[0xf980,0xfd61],DMC_SMB3_ranges=[[109,0xf140,0xf941],[110,0xf140,0xf941]],
        admitted_PRG8_bank=126,admitted_E_banks=[43,109,110,119,120,125,127],
        owner_scope='C108 is a temporary NMI audio lease in typed JCallBridge; borrowed C restored before return. Existing literal-domain publication and nonnested AudioUpdate contracts retained. No old savestate/corrupt pointer/arbitrary bank synthesis claim.')


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--tracks',type=int,nargs='+',default=list(Complete.WITNESSES));ap.add_argument('--output',type=Path,default=OUT)
    args=ap.parse_args();assert set(args.tracks)<=set(Complete.WITNESSES)
    image=C.ROM.read_bytes();assert H(image)==CURRENT
    q=json.loads(args.output.read_bytes())if args.output.exists()else dict(tracks={})
    q.update(passed=False,current_SHA256=CURRENT,source_only=True,Mesen=False,ROM_files=0,lease_granted=False,retirement_granted=False)
    q.pop('failure',None);args.output.parent.mkdir(parents=True,exist_ok=True)
    paths=[__file__,C.__file__,C.Relax.__file__,C.Relax.V1.__file__,C.Voices.__file__,C.Kirby.__file__,C.Kirby.V3.__file__,
        C.Kirby.V2.__file__,C.Kirby.V1.__file__,Complete.__file__,Residency.__file__,Private.__file__,
        ROOT/'docs/qa/kirby-dmc-review-1211.json',ROOT/'docs/qa/kirby-smb3-music-components-1211.json',ROOT/'docs/qa/kirby-bank-lease-review-1211.json']
    q['bindings']={Path(p).resolve().relative_to(ROOT).as_posix():H(Path(p).read_bytes())for p in paths}
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        q['static']=static(image);q['consumers']=consumers(image);save();print('PAGE8_STATIC_PASS',flush=True)
        for track in args.tracks:
            q['tracks'][str(track)]=replay(image,track);save()
            print('PAGE8_TRACK '+json.dumps({k:q['tracks'][str(track)][k]for k in('track','play_calls','instructions','page8_reads','independent_V4_boundary_matched')}),flush=True)
        for name,digest in q['bindings'].items():assert H((ROOT/name).read_bytes())==digest,('Changed final source',name)
        q['complete']=set(map(int,q['tracks']))==set(Complete.WITNESSES)
        q['all_page8_CPU_reads']=sum(sum(r['page8_reads'].values())for r in q['tracks'].values())
        q['passed']=q['complete']and q['all_page8_CPU_reads']==0
        q['writer_stopped']=q['passed']
        q['result']='No retirement or new lease is issued. Complete registered-path zero-read evidence can support a separate future constructor only after its new readers/ownership/IRQ/native qualification.'
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
    save();print('PAGE8_REVIEW '+H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
