"""Source-only Celeste whole-entry repair in existing engine/gate/host leases.

All candidate bytes remain in memory. No installer, native runner, ROM output,
allocation expansion, full composer or original-driver reconstruction API.
"""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from unittest.mock import patch
import argparse,json,re
from py65.assembler import Assembler
from py65.disassembler import Disassembler
from py65.devices.mpu6502 import MPU
import compose_celeste_host_1214 as Frozen
import audit_celeste_mmc5_status_1225 as Status
import study_card_music_bpl_1225 as Store
from component_fast_music_1214 import encode

ROOT=Path(__file__).resolve().parents[2]
KEY='EB8C_Celeste_DMC_entry_plan_1225'
PIN='eb8c67e81a75412708f2d881d117e370692ee0efd7f50ed32e1e84769e233aa0'
ENGINE_SHA='587c56deaedde927ed96b6e2e11322622ec2e2ea9cc0759d07299a2b74804889'
HOST_SHA='9f04bf6637ec5a000357f2b899adb2211f6d70896050d433e878cc0acb95bb74'
ALIASES=(43,109,110,119,120,125,127)
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)

PREFIX='''
Entry:
 lda $07c7
 bne NativePause
 lda $0100
 cmp #1
 bne CelesteRun
NativePause:
 lda #NativeReturnHi
 pha
 lda #NativeReturnLo
 pha
 lda $7da1
 jmp $e7fd
CelesteRun:
 lda #$ff
 sta $4017
EnableRead:
 lda $4015
 and #$10
 bne VoicesReady
 lda #$0f
EnableWrite:
 sta $4015
VoicesReady:
 jsr $ab7a
 jsr $aced
 jsr $adf0
'''
GATE='''
 lda $730a
 eor #4
 ora $6002
 bne Native
 lda #6
 sta $5116
 jmp $db00
Native:
 jmp NativeSndOn
'''


def assemble(text,origin,imports=None):
    """In-memory three-pass py65 assembly, including literal table bytes."""
    lines=[s.split(';',1)[0].strip()for s in text.splitlines()]
    labels={s[:-1]:origin for s in lines if s.endswith(':')};labels.update(imports or {})
    compiler=Assembler(MPU(memory=[0]*65536))
    for iteration in range(3):
        code=bytearray()
        for line in lines:
            if not line:continue
            if line.endswith(':'):labels[line[:-1]]=origin+len(code);continue
            def resolve(m):
                name=m[1]
                if name not in labels:return m[0]
                v=labels[name]+int(m[2]or 0)
                return '$%04x'%v
            line=re.sub(r'\b([A-Za-z_][A-Za-z_0-9]*)([+]\d+)?\b',resolve,line)
            if line.lower().startswith('.byte '):
                for v in line.split(None,1)[1].split(','):code.append(int(v[1:],16)if v.strip().startswith('$')else int(v))
                continue
            line=re.sub(r'#(\d+)\b',lambda m:'#$%02x'%int(m[1]),line)
            if iteration==2 and line[:3].upper()in('BCC','BCS','BEQ','BNE','BMI','BPL','BVC','BVS'):
                delta=int(line.split('$')[1],16)-(origin+len(code)+2)
                assert -128<=delta<=127,('Branch range',line,hex(origin+len(code)),delta)
            code.extend(compiler.assemble(line,pc=origin+len(code)))
    return bytes(code),labels


def instructions(blob,origin):
    memory=[0]*65536;memory[origin:origin+len(blob)]=blob;cpu=MPU(memory=memory);d=Disassembler(cpu)
    p=origin;out=[]
    while p<origin+len(blob):
        n,text=d.instruction_at(p);op,mode=cpu.disassemble[memory[p]]
        assert op not in('BRK','???'),(hex(p),text)
        value=(memory[p+1]+256*memory[p+2])if n==3 else None
        target=p+n+(memory[p+1]if memory[p+1]<128 else memory[p+1]-256)if mode=='rel'else value if op in('JMP','JSR')else None
        out.append(dict(PC=p,bytes=blob[p-origin:p-origin+n].hex(),text=text,op=op,mode=mode,target=target));p+=n
    assert p==origin+len(blob)
    return out


def engine_source(before):
    rows=instructions(before,0xaa23)
    labels={r['target']:'Old_%04X'%r['target']for r in rows if r['target']is not None and 0xaa23<=r['target']<0xaae0}
    labels[0xaa2c]='NativeSndOn';labels[0xaa89]='PauseDec';labels[0xaab7]='CommonClear'
    out=[' lda $0771',' beq Title',' jmp $bb92','Title:',' jmp $b79f']
    for r in rows:
        p=r['PC']
        if p<0xaa2c:continue
        if p in labels:out.append(labels[p]+':')
        if p==0xaa89:out.append(' lda #0')
        if p in(0xaa8e,0xaab7):continue
        text=r['text']
        if p==0xaaac:text='JSR $ae22'
        elif r['target']in labels:text=r['op']+' '+labels[r['target']]
        out.append(' '+text)
    return '\n'.join(out)+'\n'


def software_tail(before):
    rows=instructions(before[0xaaaf-0xaa23:0xaadc-0xaa23],0xaaaf)
    labels={r['target']:'Tail_%04X'%r['target']for r in rows if r['target']is not None}
    assert set(labels)=={0xaad6,0xaadc}
    out=[]
    for r in rows:
        if r['PC']in labels:out.append(labels[r['PC']]+':')
        out.append(' '+(r['op']+' '+labels[r['target']]if r['target']in labels else r['text']))
    out.append(labels[0xaadc]+':')
    return '\n'.join(out)+'\n'


@lru_cache(None)
def program(raw,stop_DAC=True):
    assert H(raw)==PIN
    banks,binding=Status.decode(raw);before=raw[off(5,0xaa23):off(5,0xaa23)+189]
    assert H(before)==ENGINE_SHA and H(banks[1][0x1b00:0x1d00])==HOST_SHA
    engine_text=engine_source(before);engine,labels=assemble(engine_text,0xaa23)
    assert len(engine)==189 and labels['NativeSndOn']==0xaa2e
    gate,gl=assemble(GATE,0xbb92,labels);assert len(gate)==21
    assert raw[off(5,0xbb92):off(5,0xbb92)+21]==bytes.fromhex('ad0a7349040d0260d008a9068d16514c00db4c22ae')
    host_text=Frozen.SRC.split('.segment "HOST"\n',1)[1]
    old_tracks=' .byte 23,54,55,56,58,25,59,32,32,35,10,32,35,9'
    current_tracks=' .byte 23,2,25,48,58,25,44,32,32,35,10,32,35,9'
    assert host_text.count(old_tracks)==1
    host_text=host_text.replace(old_tracks,current_tracks)
    original,original_labels=assemble(host_text,0xdb00,dict(Init=0xc6cd,Play=0xc124,Current=0xde8f,MHi=0xde70))
    assert original.ljust(512,b'\0')==banks[1][0x1b00:0x1d00]
    # These exact original bodies are frozen; only the entry, originalPlay
    # call target and owned queue/DAC software tail change.
    new=PREFIX+host_text.replace(' jsr Play\n',' jsr $c129\n')
    exit_text=' bne Pop\n lda #$85\n'
    assert new.count(exit_text)==1
    new=new.replace(exit_text,' bne Pop\n'+software_tail(before)+' lda #$85\n')
    if stop_DAC:
        target=' sta $5015\n sta $4015\nExit:';assert new.count(target)==1
        new=new.replace(target,' sta $5015\n sta $4015\n sta $4011\nExit:')
    imports=dict(Init=0xc6cd,Play=0xc124,Current=0xde8f,MHi=0xde70,
        NativeReturnHi=(labels['NativeSndOn']-1)>>8,NativeReturnLo=(labels['NativeSndOn']-1)&255)
    host,hl=assemble(new,0xdb00,imports);assert len(host)<=512
    revised=list(banks);code=bytearray(banks[1]);code[0x1b00:0x1d00]=host.ljust(512,b'\0');revised[1]=bytes(code)
    assert revised[0]==banks[0]and revised[1][:0x1b00]==banks[1][:0x1b00]and revised[1][0x1d00:]==banks[1][0x1d00:]
    assert code[0x124:0x129]==bytes.fromhex('a9ff8d1740')
    return dict(engine=engine,gate=gate,host=host.ljust(512,b'\0'),engine_labels=labels,gate_labels=gl,host_labels=hl,
        sources=dict(engine=engine_text,gate=GATE,host=new),banks=banks,revised_banks=revised,
        old_host_used=len(original),host_used=len(host),archive_binding=binding,owned_Stop_DAC_reset=stop_DAC)


def packed_banks(raw,parts):
    old=Status.TAILS
    current=b''.join(raw[1048592+p*1024+s:1048592+(p+1)*1024]for p,s in old.items())
    original=b''.join(encode(b)for b in parts['banks'])
    assert current[:len(original)]==original and len(original)==10294
    streams=[encode(b)for b in parts['revised_banks']];packed=b''.join(streams)
    assert len(packed)<=len(current),(len(packed),len(current))
    return packed,dict(original_bytes=len(original),new_bytes=len(packed),bank_bytes=list(map(len,streams)),
        capacity=len(current),remaining_reserved_bytes=len(current)-len(packed),SHA256=H(packed))


def local_records(raw,stop_DAC=True):
    obj=program(raw,stop_DAC);packed,info=packed_banks(raw,obj)
    records=[]
    for pc,body,role in((0xaa23,obj['engine'],'Existing189B nativeengine'),(0xbb92,obj['gate'],'Existing21B Celestegate')):
        at=off(5,pc);records.append(dict(offset=at,before=raw[at:at+len(body)],after=body,role=role))
    for p,s in Status.TAILS.items():
        at=1048592+p*1024+s;n=min(len(packed),1024-s)
        if n:
            records.append(dict(offset=at,before=raw[at:at+n],after=packed[:n],role=f'ExistingCelesteCHRtail{p}:{s}'))
            packed=packed[n:]
    assert not packed
    return records,info


def apply(raw,records,reverse=False):
    image=bytearray(raw);previous=0
    for r in sorted(records,key=lambda r:r['offset']):
        at=r['offset'];a,b=(r['after'],r['before'])if reverse else(r['before'],r['after'])
        assert len(a)==len(b)and previous<=at and image[at:at+len(a)]==a
        image[at:at+len(a)]=b;previous=at+len(a)
    return bytes(image)


def decode_candidate(raw):
    """Independent token parser without the installed-bank SHA assertions."""
    payload=b''.join(raw[1048592+p*1024+s:1048592+(p+1)*1024]for p,s in Status.TAILS.items())
    at=0;out=[]
    for _ in range(2):
        bank=bytearray()
        while len(bank)<8192:
            v=payload[at];at+=1
            if v<128:
                bank.extend(payload[at:at+v+1]);at+=v+1
            else:
                distance=((v&15)<<8)+payload[at]-4096;at+=1;n=(v>>4)-5
                if n==10:n=payload[at]or 256;at+=1
                assert 0<-distance<=len(bank)
                for _ in range(n):bank.append(bank[distance])
            assert len(bank)<=8192
        out.append(bytes(bank))
    return out,at


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==PIN
    obj=program(raw);records,packed=local_records(raw);image=apply(raw,records)
    assert apply(image,records,True)==raw
    decoded,consumed=decode_candidate(image);assert decoded==obj['revised_banks']and consumed==packed['new_bytes']
    assert image[:16]==raw[:16]
    for lo,hi in((740,743),(743,756)):
        assert image[1048592+lo*1024:1048592+hi*1024]==raw[1048592+lo*1024:1048592+hi*1024]
    allowed=set()
    for r in records:allowed.update(range(r['offset'],r['offset']+len(r['before'])))
    changed=[i for i,(x,y)in enumerate(zip(raw,image))if x!=y];assert set(changed)<=allowed
    for e in ALIASES:
        assert raw[off(e,0xe7fd):off(e,0xe7fd)+4]==bytes.fromhex('8d165160')
        assert raw[off(e,0xf0e8):off(e,0xf0e8)+6]==bytes.fromhex('2023aa4ccef0')
        assert raw[off(e,0xf0ce):off(e,0xf0ce)+5]==bytes.fromhex('688d155160')
    source_bindings={str(Path(x.__file__).relative_to(ROOT)).replace('\\','/'):H(Path(x.__file__).read_bytes())for x in(Frozen,Status,Store)}
    q=dict(source_only=True,CPU_qualification=False,native_qualified=False,installed=False,Mesen=False,ROM_files=0,new_allocation=False,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=PIN,candidate_SHA256=H(image),
        code_budget=dict(engine=[len(obj['engine']),189],gate=[len(obj['gate']),21],host=[obj['host_used'],512],old_host_used=obj['old_host_used']),
        archive=packed,labels={k:v for k,v in obj['host_labels'].items()if k not in('Init','Play','Current','MHi')},engine_labels=obj['engine_labels'],
        templates=obj['sources'],source_bindings=source_bindings,exact_inverse=True,header_literal=True,
        current_area_table_source=dict(path='tools/audit/celeste_star_1214.py',SHA256=H((ROOT/'tools/audit/celeste_star_1214.py').read_bytes()),tracks=[23,2,25,48,58,25,44,32,32,35,10,32,35,9]),
        authoring_stop='Initialcompileassertcaughtfrozen1214hosttablepredatingceleste_star; reboundexactcurrent14-byteTracksbeforecandidateassembly. Nochangedscore/songtableisintroduced.',
        core_C000_DB00_literal=True,score_bank5_literal=True,RAM6_DD00_E000_literal=True,Celeste_CHR740_742_literal=True,joint_CHR743_755_literal=True,
        owned_Stop_DAC_reset=obj['owned_Stop_DAC_reset'],CheckEnable5015_literal=True,kit49B_literal=True,
        changed_bytes=len(changed),records=[dict(offset=r['offset'],before_hex=r['before'].hex(),after_hex=r['after'].hex(),role=r['role'])for r in records],
        expected_typed_owned_routes=['InitializedgameplayMode1/raw0/alt4','BrowserHero66musictemporaryMode1/raw0/alt4','ExistingtypedCelesteKindSFXtemporaryMode1/raw0/alt4'],
        intended_delta=['Singlepre-nativeSFX4017clock; corebytesliteral, callC129','Conditional4015readDMCstatus0writesconstant0F; neverwritesbit4=1',
            'OwnedsoftwareDACcounter/queuesupdatedbutnoafterPlay4011write','OwnedStoprequestwrites4011=0 once','AllnativeSFX4015writesretained'],
        public_successor_contract='SoundEngineinternalA/NZmaydifferafterhostmaprestore. ActualF0E8wrapperreturnsF0EBJMPF0CE; PLAkillsA/NZbeforeconsume. X/Y/C/V/I/D/SPmustbeexact; arbitrarydirectSoundEngineABIisnotqualified.',
        blockers=['RootacceptactualcallerA/NZfirst-useprojection','All-bytepausehoistfunctionalproofandcandidatefullentrycomparison',
            'I0IRQraceproofandactualnonnestedNMIphasebound','OwnedStop/SFXlifecyclequalification','Rootnativecandidatequalification'])
    with patch.object(Store,'KEY',KEY):Store.save(a.output/'receipt.json',q)
    print('CELESTE_DMC_ENTRY_PLAN',q['candidate_SHA256'],q['code_budget'],packed,flush=True)


if __name__=='__main__':main()
