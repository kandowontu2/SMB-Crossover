"""Standalone authentic Celeste source component, without cartridge placement.

Only compact disposable assembly/core files exist during the bounded compiler
call. They are removed immediately; the sole retained output is a receipt.
"""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import traceback
import check_celeste_original_api_1212 as Original

ROOT=Original.ROOT
SOURCE=Original.Reference.SOURCE
OUT=ROOT/'build/celeste-native-component-1212/receipt.json'
H=lambda b:hashlib.sha256(b).hexdigest()
RAM_START,RAM_END=0x7800,0x79a6
BASE,RAM,ZP=0xc000,0x7400,0xde
LISTING=SOURCE/'reference-rebuilt.lst'
CORE=SOURCE/'src/BankM_MusicCoreKarmic.65s'
DATA=SOURCE/'src/mcdata.65s'


@lru_cache(None)
def inputs():
    ref=json.loads((Original.Reference.OUT/'receipt.json').read_bytes())
    raw=Original.Reference.ORIGINAL.read_bytes();assert H(raw)==ref['original_SHA256']
    built=(Original.Reference.OUT/'reference.nes').read_bytes();assert H(built)==ref['candidate_SHA256']
    at=ref['music_core_file_half_open'][0]
    image=raw[at:at+8192];assert image==built[at:at+8192]and H(image)==ref['music_core_SHA256']
    for path,digest in ref['source_SHA256'].items():assert H(Path(path).read_bytes())==digest
    listing=LISTING.read_text(encoding='latin1');labels={}
    for name in('dpcmnstart','dpcmpstart','dpcmnbank','dpcmpbank'):
        match=re.search(r'(?m)^([0-9A-F]{5})[^\n]*?\b'+name+r':',listing);assert match,name
        labels[name]=int(match[1],16)
    data=DATA.read_text(encoding='latin1');imports={}
    for name,pc in labels.items():
        tail=data[data.index(name+':')+len(name)+1:];rows=[]
        for i,line in enumerate(tail.splitlines()):
            code=line.split(';')[0].strip()
            if not code:break
            if not code.lower().startswith('.db '):break
            rows+=code[4:].split(',')
        assert rows,(name,tail[:100])
        for i,expr in enumerate(rows):
            expr=expr.strip();value=image[pc-0x8000+i]
            if expr=='0':assert value==0;continue
            m=re.fullmatch(r'(\w+)(?:\+(\d+))?',expr);assert m,expr
            symbol=m[1];v=(value-int(m[2]or 0))&255
            assert symbol not in imports or imports[symbol]==v,(symbol,v,imports.get(symbol))
            imports[symbol]=v
    return ref,raw,image,data,imports


def compile_component(base=BASE,ram=RAM,zp=ZP,port=True):
    ref,raw,image,data,imports=inputs()
    core=CORE.read_text(encoding='latin1')
    variables=(SOURCE/'6000-7FFF.65s').read_text(encoding='latin1')
    variables=variables[variables.index(';---MUSIC RELATED---'):]
    variables=variables[:variables.index('.ende')+len('.ende')]
    variables=variables.replace('.enum $7800','.enum $%04x'%ram).replace('m_zp    EQU $fd','m_zp    EQU $%02x'%zp)
    core=core.replace('.BASE $8000','.BASE $%04x'%base)
    assert core.count('.include src\\mcdata.65s')==1
    core=core.replace('.include src\\mcdata.65s',data)
    if port:
        # The original sample window C000..DFFF becomes E000..FFFF. The
        # caller/physical allocation is deliberately outside this component.
        for label in('dpcmnstart','dpcmpstart'):
            begin=core.index(label+':');lines=core[begin:].splitlines(True);changed=[]
            for i,line in enumerate(lines):
                head,sep,comment=line.partition(';')
                if i==0:prefix,head=head.split(':',1);prefix+=':'
                else:prefix=''
                m=re.fullmatch(r'(\s*\.db\s+)(.*?)(\s*)',head,re.I)
                if not m:break
                changed.append(prefix+m[1]+','.join('('+v.strip()+'+128)'for v in m[2].split(','))+'\n')
            original=''.join(lines[:len(changed)]);assert original
            core=core[:begin]+core[begin:].replace(original,''.join(changed),1)
    s=ref['music_symbols'];songs=[]
    for name in('song_bank','song_lo','song_hi'):
        blob=image[s[name]-0x8000:s[name]-0x8000+60]
        songs.append(name+':\n.db '+','.join(str(v)for v in blob)+'\n')
    imports=dict(imports,MusicBankStart=s['MusicBankStart'],PRGPort1=0x5115,PRGPort2=0x5117 if port else 0x5116,
        SBSFXFlag=0x52d,NoReplaceSongFlag=0x7ff3,CursedStatus=0x760,CursedBGM=6,MusicRowCount=ram+422 if port else 0x767)
    declarations='\n'.join(k+' = '+str(v)for k,v in sorted(imports.items()))+'\n'
    names=['songinit','m_play','ptnfx','ptnfxend','dpcmstart','v_fxptr','v_bank','v_cursong','v_eventflag','v_songflag','v_sfxflag',
           'clrvars','clrend','w7nclearstart','w7nclearend','initclr','initclrend','m_zp','MusicRowCount','CoreEnd',
           'dpcmnstart','dpcmpstart','dpcmnlen','dpcmplen','dpcmnbank','dpcmpbank','v_seqptrlo','v_ptnptrlo','v_mfreqhi']
    text='_IllegalOpcode_ = 1\n_CANPAUSEMUSIC_ = 1\n_CELESTEMARIOBUILD_ = 1\n'+declarations+variables+'\n.include "'+(SOURCE/'Macros.65s').as_posix()+'"\n'+core+'\n'+''.join(songs)+'CoreEnd:\n.pad $%04x\n'%(base+8192)
    marker=b'CM-NATIVE-META'
    text+='\n.db "'+marker.decode()+'"\n.dw '+','.join(names)+'\n'
    OUT.parent.mkdir(parents=True,exist_ok=True)
    asm=OUT.parent/'component.65s';binary=OUT.parent/'component.bin'
    try:
        asm.write_bytes(text.encode('latin1'))
        run=subprocess.run([str(SOURCE/'asm6.exe'),str(asm),str(binary)],cwd=SOURCE,capture_output=True,timeout=120,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt'else 0)
        assert run.returncode==0,(run.stdout.decode(errors='replace')[-2500:],run.stderr.decode(errors='replace')[-2500:])
        blob=binary.read_bytes();assert blob[8192:8192+len(marker)]==marker
        meta=blob[8192+len(marker):];assert len(meta)==2*len(names)
        syms={k:int.from_bytes(meta[i*2:i*2+2],'little')for i,k in enumerate(names)}
        result=dict(image=blob[:8192],symbols=syms,source_SHA256=H(text.encode('latin1')),base=base,ram=ram,zp=zp,
                    used=syms['CoreEnd']-base,borrowed_ZP=[0,1,2,zp,zp+1,zp+2],state_half_open=[ram,ram+423],
                    original_sample_constants=imports,DPCM_E=port,score_banks=sorted({ref['songs'][n]['bank_tag']for n in Original.SONGS}))
        if not port:assert result['image']==image,'Isolated source recompile does not match authentic full core'
        return result
    finally:
        asm.unlink(missing_ok=True);binary.unlink(missing_ok=True)


@lru_cache(None)
def component():return compile_component()


class Bus(Original.Bus):
    def __init__(self,raw,s,p=None,status=0):
        super().__init__(raw,s);self.p=p;self.status=status;self.score_reads=Counter();self.core_reads=Counter();self.DMC=[];self.regs={};self.last_read=None
    def __getitem__(self,at):
        if at in(0x4015,0x5015):self.reads[at]+=1;return self.status
        if at>=0x8000:
            if self.p and 0xc000<=at<0xe000:
                self.core_reads[at]+=1;return self.p['image'][at-0xc000]
            if self.p and at>=0xe000:
                return self.raw[16+(self.tags[3]&127)*8192+(at&8191)]
            if 0xa000<=at<0xc000:self.score_reads[(self.tags[1],at)]+=1
        return super().__getitem__(at)
    def __setitem__(self,at,value):
        value&=255
        if at in(0x4010,0x4012,0x4013):self.regs[at]=value
        if at==0x4015 and value&16:
            start=0xc000+64*self.regs.get(0x4012,0);length=16*self.regs.get(0x4013,0)+1
            bank=self.tags[3]if self.p else self.tags[2]
            if self.p:assert start>=0xe000;start-=0x2000
            assert 0xc000<=start<start+length<=0xe000,('DMC crosses8K',bank,start,length)
            offset=16+(bank&127)*8192+start-0xc000
            self.DMC.append((bank,start,length,H(self.raw[offset:offset+length])))
        return super().__setitem__(at,value)


def invoke(m,pc,y=0,flags=0x24):
    c=Original.CPU(memory=m,pc=pc);c.a=c.x=0;c.y=y;c.sp=253;c.p=flags
    m.ram[0x1fe:0x200]=b'\xff\x7e';m.events=[];m.DMC=[]
    for _ in range(100000):
        if c.pc==0x7f00:break
        m.pc=c.pc;assert m[c.pc]!=0,('BRK',hex(c.pc));c.step()
    else:raise AssertionError(('API bound',hex(c.pc)))
    assert c.sp==255
    return c


def pairs(p,frames=256):
    ref,raw,original,_,_=inputs();s=ref['music_symbols'];sy=p['symbols'];rows=[];total=0;reads=Counter();sample=set()
    for status in(0,16):
        for song,title in Original.SONGS.items():
            a=Bus(raw,s,status=status);z=Bus(raw,s,p,status);z.tags[2]=s['MusicBankStart']
            costs=[];events=0
            for tick in range(frames+2):
                init=tick<2;y=254 if tick==0 else song if tick==1 else 0
                if tick==1:
                    for m,base in((a,RAM_START),(z,RAM)):
                        m.ram[base+3]=254;m.ram[base+2]=255;m.ram[base+4:base+8]=bytes([255])*4
                x=invoke(a,s['songinit'if init else'm_play'],y)
                t=invoke(z,sy['songinit'if init else'm_play'],y)
                if tick==1:a.ram[s['v_cursong']]=song;z.ram[sy['v_cursong']]=song
                before=bytearray(a.ram[RAM_START:RAM_END]);after=bytearray(z.ram[RAM:RAM+422])
                # This is the one live code pointer in the engine state.
                fx=s['w7nclearstart']-2-RAM_START
                assert before[fx]==after[fx]and after[fx+1]==before[fx+1]+64
                after[fx+1]-=64
                assert before==after,('Full422state',song,status,tick,[(i,v,after[i])for i,v in enumerate(before)if v!=after[i]][:8])
                assert a.ram[0x767]==z.ram[RAM+422]
                assert(x.a,x.x,x.y,x.p&0xcf)==(t.a,t.x,t.y,t.p&0xcf),('AXYP',song,status,tick,(x.a,x.x,x.y,x.p),(t.a,t.x,t.y,t.p))
                projected=[(at,(v-128)&255 if at==0x4012 else v)for at,v in z.events]
                assert a.events==projected,('OrderedAPU',song,status,tick)
                assert a.DMC==z.DMC,('DMC bytes',song,status,tick,a.DMC,z.DMC)
                assert a.reads==z.reads
                assert not any(at==0x5116 for at,v in z.maps)
                assert a.tags[1]==z.tags[1]
                total+=1;events+=len(a.events);costs.append((x.processorCycles,t.processorCycles));sample.update(a.DMC)
            reads.update(a.score_reads)
            rows.append(dict(id=song,status=status,frames=frames,calls=frames+2,intents=events,
                original_peak=max(a for a,z in costs),relocated_peak=max(z for a,z in costs),
                original_mean=sum(a for a,z in costs)/len(costs),relocated_mean=sum(z for a,z in costs)/len(costs)))
            print(json.dumps(rows[-1]),flush=True)
    banks=[]
    for tag in sorted({tag for tag,pc in reads}):
        addresses={pc for bank,pc in reads if bank==tag}
        banks.append(dict(tag=tag,unique_prefix_bytes=len(addresses),minimum=min(addresses),end=max(addresses)+1))
    return dict(passed=True,API_pairs=total,rows=rows,source422_RAM_plus_row_counter_exact=True,
        sole_code_pointer_projection='v_fxptr high+64, exact low; no other state projection',
        original_AXYP_SP_ordered_APU_MMC5_pulses_and_status_reads_exact=True,
        DPCM_start_delta=128,DPCM_mapper_old=0x5116,DPCM_mapper_new=0x5117,
        exact_original_DMC_sample_bytes=[dict(bank=b,start=a,bytes=n,SHA256=h)for b,a,n,h in sorted(sample)],
        score_prefix_read_bounds=banks,no_PCM_or_tick_omission=True)


def main():
    q=dict(passed=False,source_only=True,ROM_files=0,host_changes=0,Mesen=0,placement_granted=False)
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_failures']=old.get('prior_failures',[])
        if old.get('failure'):q['prior_failures'].append(old['failure'])
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        baseline=compile_component(0x8000,0x7800,0xfd,False)
        q['authentic_isolated_recompile']=dict(full8192_exact=True,SHA256=H(baseline['image']),used=baseline['used'])
        p=component();q['component']={k:v for k,v in p.items()if k not in('image','original_sample_constants')}
        q['component']['image_SHA256']=H(p['image']);save()
        q['paired']=pairs(p);save()
        q.update(passed=True,bindings={str(path):H(path.read_bytes())for path in(Path(__file__),CORE,DATA,LISTING,SOURCE/'Macros.65s',SOURCE/'6000-7FFF.65s',SOURCE/'asm6.exe')},
            scope='Standalone C000 actual-source recompile and423-byte relocated private state;15original logical cues at both4015classes for256Play calls. DPCMbytes compared, MMC5pulses retained. No host, placement, full-song closure, SFX integration, IRQ cuts, native timing or audible qualification; sixZPloan still required before admission.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('CELESTE_NATIVE_COMPONENT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
