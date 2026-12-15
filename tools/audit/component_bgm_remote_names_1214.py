"""Reuse bound canonical16 menu strings through a saved C data-window loan.

Presentation pointers have13 offset bits and3 bank-tag bits. Tag0 is a local
Huffman exception; the seven remote tags identify actual authored menu data.
SFX profiles get a separate byte column. Playback IDs/cues/variants stay exact.
The standalone build retains its historical E-copy allocation journal; the
final component_bgm_pictures builder uses only the C reader and writes no copy.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch as mock_patch
import inspect,json
import component_bgm_navigation_1214 as Nav

Prior,Huff,Names=Nav.Prior,Nav.Huff,Nav.Names
H=lambda b:sha256(b).hexdigest()
off=Nav.off
COPY=0xe4e2
COPY_BYTES=bytes.fromhex('a000b1039db204e8c8c405d0f560')
assert len(COPY_BYTES)==14
SHARED={0:'MARIO AND LUIGI',27:'SMB3 MARIO LUIGI'}
PROFILE_COLUMN=Prior.START+75*4
_JOURNALS={}


def proof():
    for path in(Path('docs/qa/bgm-ui-source-1214.json'),Path('build/shared-attribute-render-1214/receipt.json')):
        if not path.exists():continue
        root=json.loads(path.read_bytes());q=root.get('BGM_canonical_remote_name_sources_1214')
        if q is not None and q.get('complete')and q.get('source_schema')==2:return q
    raise AssertionError('Completed actual canonical source-provenance receipt is required')


def source_rows(raw):
    q=proof();rows=q['rows'];assert len(rows)==75
    for row in rows.values():
        if not row['contiguous_authored_source']:continue
        at=16+row['physical_PRG']*8192+row['bank_offset'];data=bytes.fromhex(row['canonical16'])
        assert raw[at:at+16]==data and H(data)==row['canonical16_SHA256'],('Canonical source changed',row['name'])
    return rows


def is_remote(raw):return Prior.word(raw,0xa203)in(Prior.START+75*5,Prior.START+80*5,Prior.START+75*4+38)


def label(raw,pc,width):return Huff.label(raw,pc,width)


def _tables(raw):
    assert is_remote(raw)
    lo=Prior.word(raw,0xa203);packed_profiles=lo==Prior.START+75*4+38;count=75 if packed_profiles else(lo-Prior.START)//5;hi=Prior.word(raw,0xa401);values=Prior.word(raw,0xad7d);desc=values+16
    assert count in(75,80)and hi-lo in(21,32),(count,lo,hi,values,desc)
    columns=[Prior.Old.chunk(raw,Prior.START+count*i,count)for i in range(4)]
    if packed_profiles:
        data=Prior.Old.chunk(raw,Prior.START+4*count,38);columns.append(bytes((data[i//2]>>(4*(i&1)))&15 for i in range(count)))
    else:columns.append(Prior.Old.chunk(raw,Prior.START+4*count,count))
    groups=max(x&15 for x in columns[4])+1
    descriptors={n:Prior.Old.chunk(raw,desc+groups*i,groups)for i,n in enumerate(Prior.SFX_TABLES)}
    return columns,lo,hi,values,desc,groups,descriptors


def bank_tags(raw):
    # This table occupies source-owned unused glyph-decoder bytes, not any
    # adjacent ROM padding. The complete decoder51/64 footprint is bound.
    return Prior.Old.chunk(raw,0xa4cd,8)


def name16(raw,index):
    columns,*_= _tables(raw);low,encoded=columns[2][index],columns[3][index];tag=encoded>>5
    pointer=low|((encoded&31)<<8)
    if tag:
        bank=bank_tags(raw)[tag]&127;at=16+bank*8192+pointer
        return bytes(raw[at:at+16])
    return Huff.label(raw,0xa000|pointer,16)


def semantic(raw):
    columns,lo,hi,values,desc,groups,d=_tables(raw);out=[]
    for i in range(75):
        packed=columns[1][i];aid,vid=packed&31,packed>>4;profile=columns[4][i]&15
        total,common,cl,ch,sl,sh=(d[n][profile]for n in Prior.SFX_TABLES)
        def cues(pc,n):
            result=[]
            for j in range(n):
                kind,value,low=Prior.Old.chunk(raw,pc+3*j,3)
                result.append((kind&15,value,Huff.label(raw,low|((0xa0|(kind>>4))<<8),24)))
            return tuple(result)
        glyphs=name16(raw,i).strip(b'\x24').ljust(22,b'\x24')
        out.append(dict(name=glyphs,raw_id=columns[0][i]&63,
            variant_pointer=Prior.Old.chunk(raw,lo+aid,1)[0]|Prior.Old.chunk(raw,hi+aid,1)[0]<<8,
            variant_value=Prior.Old.chunk(raw,values+vid,1)[0],common=cues(cl|ch<<8,common),native=cues(sl|sh<<8,total-common)))
    base=desc+6*groups;lows,highs=Prior.Old.chunk(raw,base+14,14),Prior.Old.chunk(raw,base+28,14)
    music=(Prior.Old.chunk(raw,base,14),tuple(Huff.label(raw,a|b<<8,24)for a,b in zip(lows,highs)))
    return tuple(out),music


def read_rows(raw):return list(semantic(raw)[0])if is_remote(raw)else Nav.read_rows(raw)
def music(raw):return semantic(raw)[1]if is_remote(raw)else Nav.music(raw)


class Custom:
    SHARED=SHARED
    EXTRAS=()
    PROFILE_PACKED=False
    def source_index(self,i):return i
    def prepare(self,rows):return rows
    def __init__(self,raw):
        self.sources=source_rows(raw)
        # Row47 remains a distinct SFX profile. Its presentation alone gets
        # a short qualifier; the duplicate music identity remains hidden.
        self.remote={i:r for i,s in self.sources.items()for r in(s,)if r['contiguous_authored_source']and int(i)!=47}
        self.remote={int(i):r for i,r in self.remote.items()}
        banks=sorted({r['physical_PRG']for r in self.remote.values()});assert len(banks)==7
        self.tags=[99]+banks;self.bank_index={b:i for i,b in enumerate(self.tags)}
    def names(self,rows):
        rows=list(rows);rows[47]=dict(rows[47],name=Names.glyphs('ZELDA II COMMON').ljust(22,b'\x24'));return rows
    def make(self,raw,rows):
        rows=self.prepare(rows)
        words=[]
        for i,row in enumerate(rows):
            source_index=self.source_index(i)
            glyphs=bytes.fromhex(self.sources[str(source_index)]['canonical16'])if i!=47 else Names.glyphs('ZELDA II COMMON').ljust(16,b'\x24')
            words.append(dict(row,name=glyphs.ljust(22,b'\x24')))
        remote={i:(r['bank_offset']&255,(self.bank_index[r['physical_PRG']]<<5)|(r['bank_offset']>>8))for i,r in self.remote.items()}
        # Keep the current source-owned packer/relocation recipe. These four
        # checked edits add one column and replace only presentation fields;
        # all existing cue/variant dictionary emission remains literal.
        source=inspect.getsource(Prior.make)
        edits={
            'def make(raw,rows=None):':'def remote_packer(raw,rows=None):',
            "[r['name']for r in rows]+":"[r['name']for i,r in enumerate(rows)if i not in REMOTE]+",
            "bases['VariantLo']=START+4*n":"addresses.extend(EXTRAS)\n    bases['VariantLo']=START+5*n",
            "SoundTestNameLo=bytes(ptr(r['name'])&255 for r in rows),":"SoundTestNameLo=bytes(REMOTE[i][0]if i in REMOTE else ptr(r['name'])&255 for i,r in enumerate(rows)),",
            "NameProfile=bytes(ids[i]|((ptr(r['name'])>>8)&15)<<4 for i,r in enumerate(rows)))":"NameProfile=bytes(REMOTE[i][1]if i in REMOTE else(ptr(r['name'])>>8)&31 for i,r in enumerate(rows)),SfxProfile=bytes(ids))",
        }
        for before,after in edits.items():assert source.count(before)==1,before;source=source.replace(before,after)
        access=Prior.ACCESS
        before=' lda NameProfile,x\n lsr a\n lsr a\n lsr a\n lsr a\n ora #$a0\n rts'
        assert access.count(before)==1;access=access.replace(before,' lda NameProfile,x\n rts'+('''
RawId:
 lda SoundTestHeroIds,x
 and #63
 rts
'''if self.PROFILE_PACKED else''))
        reader=Prior.SOURCE;before='lda NameProfile,x\n and #15\n tax'
        assert reader.count(before)==2;reader=reader.replace(before,'lda SfxProfile,x'+('\n and #15'if self.EXTRAS else'')+'\n tax')
        before='return dict(records=tuple(records),rows=rows,';assert source.count(before)==1
        source=source.replace(before,'return dict(context_addresses=tuple(addresses),emitted_bases=bases,emitted_symbols=a["symbols"],records=tuple(records),rows=rows,')
        if self.PROFILE_PACKED:
            source=source.replace("bases['VariantLo']=START+5*n","bases['VariantLo']=START+4*n+(n+1)//2")
            source=source.replace('SfxProfile=bytes(ids))','SfxProfile=pack_profiles(ids))')
            source=source.replace("redirects={'SoundTestVariantHi':","redirects={'SoundTestHeroIds':('RawId',0x20),'SoundTestVariantHi':")
            source=source.replace('dict(R3=6,R4=7,R5=8,SoundTestCueKind=',f'dict(PackedProfile={Huff.FINISH-18},R3=6,R4=7,R5=8,SoundTestCueKind=')
            before='lda SfxProfile,x\n and #15\n tax';assert reader.count(before)==2;reader=reader.replace(before,'jsr PackedProfile')
            reader+='NormalPlayback:\n lda SoundTestKind\n jmp $a21e\n'
        def pack_profiles(ids):return bytes(ids[i]|((ids[i+1]if i+1<len(ids)else 0)<<4)for i in range(0,len(ids),2))
        env=dict(vars(Prior),REMOTE=remote,EXTRAS=self.EXTRAS,ACCESS=access,SOURCE=reader,ROWS=Prior.ROWS+('SfxProfile',),pack_profiles=pack_profiles)
        exec(compile(source,__file__+'::exact-current-packer','exec'),env)
        result=env['remote_packer'](raw,words)
        self.packer_source_SHA256=H(source.encode());self.packed=result;return result
    def data(self,put):put('RemoteBanks',bytes(b|128 for b in self.tags))
    def program(self,source,slots,start,end):
        before='PlainHero:\n jmp $b690';assert source.count(before)==1
        source=source.replace(before,'PlainHero:\n jmp RemoteHeroLine')
        # Group labels are local tag0 offsets, not CPU high bytes.
        import re
        source,n=re.subn(r'(SetGroup:\n sta R0\n lda #>)(\d+)',lambda m:'SetGroup:\n sta R0\n lda #'+str((int(m[2])>>8)&31),source)
        assert n==1
        source+='''
.segment "REMOTE"
RemoteHeroLine:
 lda R1
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 tay
 beq LocalHero
 lda $7da1
 pha
 lda RemoteBanks,y
 sta $7da1
RemoteDataMap:
 sta $5116
 lda R1
 and #31
 ora #$c0
 sta R1
 jsr $a444
 pla
 sta $7da1
RemoteDataRestore:
 sta $5116
 rts
LocalHero:
 lda R1
 ora #$a0
 sta R1
 jmp $b690
'''
        slots=dict(slots,REMOTE=(start,end-start));self.remote_origin=start
        return source,slots
    def patch(self,image):
        image[off(99,0xa3b5)]=16;image[off(99,0xa3bd)]=0xc8
        image[off(99,0xa4cd):off(99,0xa4cd)+8]=bytes(b|128 for b in self.tags)
    semantic=staticmethod(semantic)


def allocation(raw):
    q=json.loads(Path('docs/qa/bgm-ui-grants-1214.json').read_bytes())['fixed_names']
    assert any(r['start']==COPY and r['end_exclusive']==COPY+14 for r in q['assigned']),'Root exact14B E127 assignment required'
    at=off(127,COPY);old=bytes.fromhex(q['exact_preimage'])[COPY-q['start']:COPY-q['start']+14]
    assert raw[at:at+14]in(old,COPY_BYTES)
    return old


def build(raw):
    raw=bytes(raw);old=allocation(raw);custom=Custom(raw);built=Nav.build(raw,custom)
    image=bytearray(built['image']);image[off(127,COPY):off(127,COPY)+14]=COPY_BYTES;image=bytes(image)
    records=Nav.journal(raw,image);_JOURNALS[H(image)]=records
    built.update(image=image,journal=records)
    built['metadata'].update(kind='Private remote canonical-name navigation/layout; portraits pending',hero_glyphs=16,hero_PPU=0x20c8,
        remote_name_rows=len(custom.remote),local_constructed_names=sorted(set(range(75))-set(custom.remote)),remote_banks=custom.tags[1:],
        separate_SFX_profile_column=75,remote_copy_leaf=[127,COPY,COPY+14],remote_copy_leaf_bytes=COPY_BYTES.hex(),
        packer_source_SHA256=custom.packer_source_SHA256,dynamic_command_bytes=59,dynamic_with_maximum_known_palette17=76)
    built['metadata']['remote_code_bytes']=built['metadata']['code_bytes']['REMOTE']
    built['metadata']['funded_pool_free_start']=custom.remote_origin+built['metadata']['remote_code_bytes']
    built['metadata']['funded_pool_free_bytes']=Huff.FINISH-built['metadata']['funded_pool_free_start']
    assert len(image)==len(raw)and image[1048592:]==raw[1048592:]
    return built


def compose(raw):
    if is_remote(raw):return bytes(raw)
    return build(raw)['image']


def inverse(image,records=None):
    if records is None:records=_JOURNALS.get(H(image))
    if records is None:
        for path in(Path('docs/qa/bgm-ui-source-1214.json'),Path('build/shared-attribute-render-1214/receipt.json')):
            if not path.exists():continue
            q=json.loads(path.read_bytes()).get('BGM_UI_remote_names_1214',{})
            if q.get('candidate_SHA256')==H(image):records=q['journal'];break
    assert records is not None,'Exact source journal required'
    result=bytearray(image)
    for r in records:
        at=r['offset'];after=bytes.fromhex(r['after']);before=bytes.fromhex(r['before']);assert result[at:at+len(after)]==after
        result[at:at+len(before)]=before
    assert Huff.Five.bank_hash(result)==Huff.Five.PARENT_BANK
    return bytes(result)
