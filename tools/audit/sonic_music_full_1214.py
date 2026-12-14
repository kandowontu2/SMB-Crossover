"""Full Sonic 3 NES arrangements in two WRAM banks, with fractional tempo.

The player stays at C000 in WRAM5. Pattern data at A000 is WRAM6, selected
only while the host runs; local register writers avoid the former A590 ROM
helper dependency. The installed E110 volume helper remains required.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import json,re
from py65.devices.mpu6502 import MPU
from py65.disassembler import Disassembler
import sonic_music_1214 as Original
import compile_gb_music_1214 as C
import component_mini_score_1214 as Score
from component_fast_music_1214 import encode

ROOT=Path(__file__).resolve().parents[2]
VOICES=(2,4,1,0)


def compile_set(which,owner=43,*,voices=VOICES):
    score,receipts=Original.scores(which,voices=voices,source_timing=True)
    tracks=[];tables={name:[]for name in C.FIELDS}
    for song in score['tracks']:
        for name in C.FIELDS:tables[name].append(song[name])
        seq=[]
        for pattern in song['patterns']:
            rows=[[Score.EMPTY]*4 for _ in range(64)]
            for at,ch,note,fx,arg in pattern:rows[at][ch]=bytes([note,fx,arg])
            seq.append(tuple(tuple(row)for row in rows))
        tracks.append((song['tempo'],seq))
    # Obtain the established helper bytes from the existing synthetic fixture.
    # No fixture file or ROM is written.
    _,_,writers=C.fixture()
    def compiler(extension='',private=False,origin=0xc003,tracks=None):
        assert private and origin==0xc003
        events,patterns,orders,streams=Score.pack(tracks)
        def table(name,vals):return name+': .byte '+','.join(map(str,vals))+'\n'
        src=Score.CODE
        names=['P'+str(i)for i in range(len(streams))]
        src+=table('Low',['<'+x for x in names])+table('High',['>'+x for x in names])
        for i,name in enumerate(('Pitch','Effect','Argument')):src+=table(name,[e[i]for e in events])
        src+=table('OrderOffsets',[sum(2+len(seq)for _,seq in orders[:i])for i in range(len(orders))])
        src+=table('Orders',[v for tempo,seq in orders for v in (tempo,len(seq),*seq)])
        src=src.replace('$03','$df')
        extension=re.sub(r'jsr \$([aA]5[0-9a-fA-F]{2})',
            lambda m:'jsr LocalWrite+'+str(int(m[1],16)-0xa590),extension)
        src+=extension+'\nLocalWrite:\n'
        # Relocate only actual helper instructions; data addresses stay literal.
        m=MPU();m.memory[0xa590:0xa590+len(writers)]=writers;d=Disassembler(m)
        pc=0xa590
        while pc<0xa590+len(writers):
            n,_=d.instruction_at(pc);data=bytes(m.memory[pc:pc+n]);op,mode=m.disassemble[data[0]]
            if op in ('JMP','JSR')and n==3:
                target=int.from_bytes(data[1:],'little')
                assert 0xa590<=target<0xa590+len(writers)
                expr='LocalWrite+'+str(target-0xa590)
                src+=f'.byte {data[0]},<({expr}),>({expr})\n'
            else:src+='.byte '+','.join(map(str,data))+'\n'
            pc+=n
        host=C.M.HOST[C.M.HOST.index(' lda $0777'):].split('Tracks:')[0]
        host=host.replace('lda #41',f'lda #{owner}').replace('$6f37','$df2b')
        host=host.replace(' jsr Init',' jsr Init\n ldx $df12\n lda SonicSkip,x\n sta $df2c')
        host=host.replace(' jsr Frame',' jsr TempoFrame')
        host=host.replace('HostReturn:\n','HostReturn:\n lda #$8e\n sta $5115\n')
        for label in re.findall(r'^(\w+):',host,re.M):
            host=re.sub(r'\b'+label+r'\b','SonicHost'+label,host)
        src+='\nHost:\n lda #6\n sta $5115\n'+host
        src+=table('Tracks',score['cues'])
        src+='''
TempoFrame:
 lda #0
 sta $df2d
 ldx $df12
 lda $df2c
 clc
 adc SonicSkip,x
 sta $df2c
 bcs SkipFrame
 inc $df2d
 jmp Frame
SkipFrame:
 rts
'''+table('SonicSkip',[row['frame_skip']for row in receipts])
        # Fill A000's bank first. Remaining whole streams follow the C-bank
        # code. No pattern crosses a physical bank boundary.
        a_used=0;ap=[];cp=[]
        for name,stream in zip(names,streams):
            if a_used+len(stream)<=8192:
                ap.append(table(name,stream));a_used+=len(stream)
            else:cp.append(table(name,stream))
        src+=''.join(cp)+'\n.segment "DATA"\n'+''.join(ap)
        obj=C.M.assemble(src,{'PLAYER':(0xc003,0x1efd),'DATA':(0xa000,8192)})
        obj['streams']=dict(patterns=len(streams),bytes=sum(map(len,streams)),a_bytes=a_used)
        return obj,streams
    with patch.object(Score,'compile_score',compiler):obj,_=C.M.player(tracks,tables)
    entry=obj['symbols']['Host']
    first=(b'\x4c'+entry.to_bytes(2,'little')+bytes(obj['images']['PLAYER'])).ljust(8192,b'\0')
    second=bytes(obj['images']['DATA']).ljust(8192,b'\0')
    assert len(first)==len(second)==8192
    return [first,second],entry,dict(owner=owner,which=which,source=Original.SOURCE_SHA,
        voices=list(voices),tracks=receipts,cues=score['cues'],symbols=obj['symbols'],
        streams=obj['streams'],c_used=3+len(obj['images']['PLAYER']),a_used=len(obj['images']['DATA']),
        packed=list(map(lambda b:len(encode(b)),(first,second)))),score


def qualify(which):
    banks,entry,meta,score=compile_set(which)
    installed=C.S.ROM.read_bytes();mem=[0]*65536
    mem[0xc000:0xe000]=banks[0];mem[0xa000:0xc000]=banks[1]
    at=C.M.off(110,0xe000);mem[0xe000:]=installed[at:at+8192]
    cpu=MPU(memory=mem)
    def frame():
        mem[:3]=[251,137,83];cpu.pc=entry;cpu.sp=0xd5;start=cpu.processorCycles
        while cpu.pc!=0x9a0c:
            assert mem[cpu.pc]and cpu.processorCycles-start<10000,hex(cpu.pc)
            cpu.step()
        assert cpu.sp==0xd5 and mem[:3]==[251,137,83]and mem[0x5115]==0x8e
        return cpu.processorCycles-start
    result=[];peak=0
    for cue,track in enumerate(score['cues']):
        song=score['tracks'][track]
        patterns=[[[90,0,0]for _ in range(4)]for _ in range(len(song['patterns'])*64)]
        for pi,pat in enumerate(song['patterns']):
            for row,ch,note,fx,arg in pat:patterns[64*pi+row][ch]=[note,fx,arg]
        mem[0x101+cue//7]=1<<(cue%7)
        pos=order=seen=0;phase=meta['tracks'][track]['frame_skip'];trace=sha256()
        seen_positions=set();looped=0
        for tick in range(45000):
            peak=max(peak,frame())
            assert mem[0xdf12]==track and mem[0x727d]==43
            phase+=meta['tracks'][track]['frame_skip']
            advancing=phase<256;phase&=255
            assert bool(mem[0xdf2d])==advancing and mem[0xdf2c]==phase
            if not advancing or mem[0xdf27]:continue
            state=(order,pos)
            if state in seen_positions:looped+=1;seen_positions.clear()
            seen_positions.add(state)
            ev=patterns[order*64+pos]
            assert mem[0xdf00:0xdf04]==[e[0]for e in ev],(which,cue,tick,order,pos)
            trace.update(bytes(mem[0xdf00:0xdf0c]));pos+=1
            for note,fx,arg in ev:
                if fx==11:order=arg-1;pos=0
                elif fx==13:pos=64
            if pos==64:order=(order+1)%len(song['patterns']);pos=0
            seen+=1
            if looped>=1:break
        else:raise AssertionError((which,cue,'full loop timeout'))
        result.append(dict(cue=cue,track=track,rows=seen,frames=tick+1,hash=trace.hexdigest()))
    return dict(**{k:v for k,v in meta.items()if k!='symbols'},entry=entry,
        bank_hashes=list(map(lambda b:sha256(b).hexdigest(),banks)),peak_cycles=peak,checks=result)


if __name__=='__main__':
    result={}
    for which in ('sonic','super'):
        result[which]=qualify(which)
        print(which,result[which]['packed'],result[which]['c_used'],result[which]['a_used'],flush=True)
    out=ROOT/'build/sonic-music-full-1214/proof.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(dict(source=Original.SOURCE_SHA,sets=result,
        scope='Full source-score NES arrangements, untruncated, compiled two-bank row playback and fractional frame gate. No mapper emulation, FM/sample equivalence or native gameplay qualification.'),indent=2)+'\n')
