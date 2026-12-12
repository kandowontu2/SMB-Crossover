"""Isolated inline archive/aliased RAM7 proof; no host or ROM integration."""
from pathlib import Path
import json
import traceback
import recover_sunny_parent_1212 as R
from verify_native_relocation import NesMPU

Cache=R.C.Base.Cache
Mapped=R.C.Base.Mapped
ROOT,H=R.ROOT,R.H
OUT=ROOT/'build/sunny-three-bank-boot-1212/receipt.json'


def component():
    n=Cache.NativeArchive.N;source,*_=n.inputs();p=Cache.NativeArchive.Raw.Public.component()
    boot=Cache.NativeArchive.Boot;decoder,s=boot.build_decoder_image();host=Mapped.component()
    rows=[];payload=bytearray()
    images=[(p['slots'][k][0],bytes(v),k,0)for k,v in p['images'].items()]
    images.append((Mapped.HOST_ORIGIN,host['image'],'SY_HOST',0))
    images.extend((0xa000,boot.codec.prg_bank(source,b),'SCORE_%d'%b,t)for b,t in((12,5),(11,6),(14,7)))
    for address,blob,name,tag in images:
        packed=boot.codec.encode(blob);payload.extend(packed)
        rows.append(dict(address=address,raw=blob,packed=packed,name=name,tag=tag))
    high_stage=0x8000-len(rows[-1]['packed']);assert high_stage>=0x6000
    text=next(v for v in Cache.NativeArchive.archive.__code__.co_consts if isinstance(v,str)and v.startswith('\n.segment "SY_COLD"'))
    old='''lda #7
sta $5113
lda #<SyNextPage
sta SySourcePage
lda #>SyNextPage
sta SySourcePage+1
lda #0
sta SyLeft
sta SyLeft+1
sta SyRow
'''
    new='''lda #7
sta $5113
lda #<SyNextPage
sta SySourcePage
lda #>SyNextPage
sta SySourcePage+1
lda #0
sta SyRow
lda #2
sta $5130
lda #$e7
sta $5127
sta $512b
bit $2002
lda #SyPpuHi
sta $2006
lda #SyPpuLo
sta $2006
lda $2007
lda #SyLeftLo
sta SyLeft
lda #SyLeftHi
sta SyLeft+1
'''
    assert text.count(old)==1;text=text.replace(old,new)
    pointer='''lda #0
sta $00
sta PpLdLoad+1
lda #$60
sta $01
sta PpLdLoad+2
ldy #0
'''
    revised='''lda SyDirectory+6,x
cmp #7
bne SyInputLow
lda #SyHighLo
sta $00
sta PpLdLoad+1
lda #SyHighHi
sta $01
sta PpLdLoad+2
jmp SyInputReady
SyInputLow:
'''+pointer[:-len('ldy #0\n')]+'''SyInputReady:
ldy #0
'''
    assert text.count(pointer)==1;text=text.replace(pointer,revised)
    assert text.count('cmp #42\nbne SyNextRow\n')==1
    text=text.replace('cmp #42\nbne SyNextRow\n',f'cmp #{len(rows)*7}\nbeq SyComplete\njmp SyNextRow\nSyComplete:\n')
    end='lda #$be\nsta $5115\n';assert text.count(end)==1
    text=text.replace(end,''.join('lda #%d\nsta $%04x\n'%(v,0xdff0+i)for i,v in enumerate((83,89,10,2)))+end)
    for row in rows:
        a,z,k,t=row['address'],len(row['raw']),len(row['packed']),row['tag']
        text+='.byte '+','.join(map(str,(a&255,a>>8,z&255,z>>8,k&255,k>>8,t)))+'\n'
    def assemble(offset):
        constants=dict(s,SyNextPage=744,SyPpuHi=(0x1c00+offset)>>8,SyPpuLo=(0x1c00+offset)&255,
            SyLeftLo=(1024-offset)&255,SyLeftHi=(1024-offset)>>8,SyHighLo=high_stage&255,SyHighHi=high_stage>>8)
        return n.Mixer.Joint.Kirby.V1.assemble(n.Mixer.Joint.declarations(constants)+text,{'SY_COLD':(0xd900,768)})
    a=assemble(600);offset=256+len(a['images']['SY_COLD']);assert offset<1024
    a=assemble(offset);assert offset==256+len(a['images']['SY_COLD'])
    header=decoder+b'\0'*(256-len(decoder))+a['images']['SY_COLD']
    archive=bytes(header)+bytes(payload);assert len(archive)<=13312
    return dict(archive=archive,decoder=decoder,kernel=a,rows=rows,payload_offset=offset,high_stage=high_stage,
        symbols=s,source=text,original_source_SHA256=H(source))


class Bus(list):
    def __init__(self,p):
        super().__init__([0]*65536);self.ram=[bytearray([0x5a]*8192)for _ in range(8)]
        self.low=0;self.a=6;self.c=4;self.archive=p['archive'].ljust(13312,b'\x5a');self.high=2;self.page=743
        self.ppu_address=0;self.ppu_latch=0;self.ppu_hi=0;self.buffer=0;self.ppu_reads=0
        self.watch=False;self.input=set();self.seen=set();self.bad=None;self.write_banks=set()
        self.ram[4][0x1800:0x1c00]=p['archive'][:1024]
    def physical(self,k):
        if 0x6000<=k<0x8000:return self.low,k-0x6000
        if 0xa000<=k<0xc000:return self.a,k-0xa000
        if 0xc000<=k<0xe000:return self.c,k-0xc000
        return None
    def __getitem__(self,k):
        if not isinstance(k,int):return super().__getitem__(k)
        if k==0x2002:self.ppu_latch=0;return 0
        if k==0x2007:
            at=(self.page-743)*1024+(self.ppu_address&1023)
            assert 0<=at<len(self.archive),('PPU outside archive',at)
            result=self.buffer;self.buffer=self.archive[at];self.ppu_address+=1;self.ppu_reads+=1;return result
        physical=self.physical(k)
        if physical is not None:
            bank,offset=physical
            if self.watch and physical in self.input:self.seen.add(physical)
            return self.ram[bank][offset]
        return super().__getitem__(k)
    def __setitem__(self,k,v):
        if not isinstance(k,int):return super().__setitem__(k,v)
        if k==0x5113:self.low=v;return
        if k==0x5115:self.a=v;return
        if k==0x5130:self.high=v&3;return
        if k in(0x5127,0x512b):self.page=v+256*self.high;return
        if k==0x2006:
            if not self.ppu_latch:self.ppu_hi=v;self.ppu_latch=1
            else:self.ppu_address=self.ppu_hi*256+v;self.ppu_latch=0
            return
        physical=self.physical(k)
        if physical is not None:
            bank,offset=physical;assert 0<=bank<8
            if self.watch and physical in self.input and physical not in self.seen:self.bad=physical
            self.ram[bank][offset]=v;self.write_banks.add(bank);return
        super().__setitem__(k,v)


def verify(p):
    m=Bus(p);c=NesMPU(memory=m,pc=0xd900);c.sp=0xd7;c.stPushWord(0x7aff)
    hits=0;last=None
    for steps in range(5000000):
        if c.pc==0x7b00:break
        if c.pc==p['symbols']['PpLdDecode']:
            row=p['rows'][hits]
            if row['tag']==7:
                offset=p['high_stage']-0x6000
                assert bytes(m.ram[7][offset:offset+len(row['packed'])])==row['packed']
                m.input={(7,i)for i in range(offset,8192)};m.watch=True;last=row
            hits+=1
        c.step()
    else:raise AssertionError(('Kernel bound',hex(c.pc),hits))
    assert hits==len(p['rows'])and m.bad is None
    assert m.seen==m.input and last is not None
    for row in p['rows']:
        bank=row['tag']or 4;offset=row['address']-(0xa000 if row['tag']else 0xc000)
        assert bytes(m.ram[bank][offset:offset+len(row['raw'])])==row['raw'],row['name']
    assert bytes(m.ram[4][0x1ff0:0x1ff4])==bytes((83,89,10,2))
    assert m.low==0 and m.a==0xbe
    return dict(passed=True,real_whole_kernel_and_decoder=True,decoded_images=hits,steps=steps,cycles=c.processorCycles,
        PPUDATA_reads=m.ppu_reads,source_bytes=len(p['archive']),bank14_packed_bytes=len(last['packed']),
        bank14_high_input_CPU=p['high_stage'],bank14_high_physical_offset=p['high_stage']-0x6000,
        true_A000_RAM7_and_6000_RAM7_physical_alias=True,unread_input_overwrite=None,
        every_packed14_byte_read=len(m.seen),complete_literal_score_banks=[12,11,14],
        restored_5113_bank0=True,restored_A_ROM62=True)


def main():
    q=dict(passed=False,isolated=True,ROM_files=0,installed=False,host_role_mapping_qualified=False)
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        p=component();q.update(archive_bytes=len(p['archive']),reserved_bytes=13312,remaining_bytes=13312-len(p['archive']),
            payload_offset=p['payload_offset'],kernel_bytes=len(p['kernel']['images']['SY_COLD']),
            source_SHA256=H(Path(__file__).read_bytes()),archive_SHA256=H(p['archive']),
            packed_rows=[dict(name=r['name'],raw_bytes=len(r['raw']),packed_bytes=len(r['packed']),tag=r['tag'],SHA256=H(r['raw']))for r in p['rows']]);save()
        q['actual_CPU']=verify(p)
        q.update(passed=True,scope='Real isolated cold kernel, PPU archive reader, unchanged decoder and true aliased RAM7 input/output. Full source banks12/11/14 and prior currenthost bytes retained; no final event tuple/admission/native/IRQ claim.',
            requires='Root final cue map and versioned A62 warm-cookie checks must match kernel53/59/0A/02; no installed byte changed.')
    except BaseException as e:q['failure']=dict(error=repr(e),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('SUNNY_THREE_BANK_BOOT',q.get('passed'),H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
