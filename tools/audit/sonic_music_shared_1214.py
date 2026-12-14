"""One shared player/score bank and two distinct full Sonic 3 area-score banks.

Both families load their selected A000 score into WRAM5, then the identical
common C000 image into WRAM6. The common compressed image is the archive tail;
the ordinary two-bank decoder writes A first and common C second.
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
HEADER=0x120
VOICES=(2,4,1,0)
H=lambda b:sha256(b).hexdigest()


def directory():
    scores={};receipts={};tracks={};events=[Score.EMPTY];patterns=[];orders={}
    for which in ('sonic','super'):
        score,rows=Original.scores(which,voices=VOICES,source_timing=True)
        scores[which]=score;receipts[which]=rows;tracks[which]=[];orders[which]=[]
        for song in score['tracks']:
            seq=[];order=[]
            for pattern in song['patterns']:
                rows=[[Score.EMPTY]*4 for _ in range(64)]
                for at,ch,note,fx,arg in pattern:rows[at][ch]=bytes([note,fx,arg])
                value=tuple(tuple(r)for r in rows)
                seq.append(value)
                if value not in patterns:patterns.append(value)
                order.append(patterns.index(value))
            tracks[which].append((song['tempo'],seq));orders[which].append((song['tempo'],order))
    streams=[]
    for pattern in patterns:
        stream=bytearray();skip=0
        for row in pattern:
            mask=sum(1<<i for i,e in enumerate(row)if e!=Score.EMPTY)
            if not mask:skip+=1;continue
            if skip:stream.append(128+skip)
            skip=0;stream.append(mask)
            for e in row:
                if e!=Score.EMPTY:
                    if e not in events:events.append(e)
                    stream.append(events.index(e))
        if skip:stream.append(128+skip)
        streams.append(bytes(stream))
    assert len(events)<=256 and len(patterns)<=256
    sets={which:{p for _,row in orders[which]for p in row}for which in orders}
    common=sets['sonic']&sets['super'];promoted=[]
    # Sonic's unique data already fits. Promote whole Super-only patterns
    # until the other A bank fits, retaining source pattern boundaries.
    size=sum(len(streams[p])for p in sets['super']-common)
    for p in sorted(sets['super']-common,key=lambda p:(-len(streams[p]),p)):
        if size<=8192-HEADER:break
        common.add(p);promoted.append(p);size-=len(streams[p])
    assert all(sum(len(streams[p])for p in sets[k]-common)<=8192-HEADER for k in sets)
    return scores,receipts,tracks,orders,events,streams,sets,common,promoted


def compile_shared(owner=43):
    scores,receipts,tracks,orders,events,streams,sets,common,promoted=directory()
    assert scores['sonic']['cues']==scores['super']['cues']
    tables={key:[t[key]for t in scores['sonic']['tracks']]for key in C.FIELDS}
    assert all(tables[key]==[t[key]for t in scores['super']['tracks']]for key in C.FIELDS)
    _,_,writers=C.fixture()
    def compiler(extension='',private=False,origin=0xc003,tracks=None):
        assert private and origin==0xc003
        def table(name,vals):return name+': .byte '+','.join(map(str,vals))+'\n'
        names=['P'+str(i)for i in range(len(streams))]
        src='OrderOffsets=$a000\nOrders=$a010\nSonicSkip=$a100\n'+Score.CODE
        src+=table('Low',['<'+x for x in names])+table('High',['>'+x for x in names])
        for i,name in enumerate(('Pitch','Effect','Argument')):src+=table(name,[e[i]for e in events])
        src=src.replace('$03','$df')
        extension=re.sub(r'jsr \$([aA]5[0-9a-fA-F]{2})',
            lambda m:'jsr LocalWrite+'+str(int(m[1],16)-0xa590),extension)
        src+=extension+'\nLocalWrite:\n'
        m=MPU();m.memory[0xa590:0xa590+len(writers)]=writers;d=Disassembler(m);pc=0xa590
        while pc<0xa590+len(writers):
            n,_=d.instruction_at(pc);data=bytes(m.memory[pc:pc+n]);op,_=m.disassemble[data[0]]
            if op in ('JMP','JSR')and n==3:
                target=int.from_bytes(data[1:],'little');assert 0xa590<=target<0xa590+len(writers)
                expr='LocalWrite+'+str(target-0xa590)
                src+=f'.byte {data[0]},<({expr}),>({expr})\n'
            else:src+='.byte '+','.join(map(str,data))+'\n'
            pc+=n
        host=C.M.HOST[C.M.HOST.index(' lda $0777'):].split('Tracks:')[0]
        host=host.replace('lda #41',f'lda #{owner}').replace('$6f37','$df2b')
        host=host.replace(' jsr Init',' jsr Init\n ldx $df12\n lda SonicSkip,x\n sta $df2c')
        host=host.replace(' jsr Frame',' jsr TempoFrame')
        host=host.replace('HostReturn:\n','HostReturn:\n lda #$8e\n sta $5115\n')
        for label in re.findall(r'^(\w+):',host,re.M):host=re.sub(r'\b'+label+r'\b','SonicHost'+label,host)
        src+='\nHost:\n lda #5\n sta $5115\n'+host+table('Tracks',scores['sonic']['cues'])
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
'''
        src+=''.join(table(names[p],streams[p])for p in sorted(common))
        for which,segment in (('sonic','SONIC'),('super','SUPER')):
            head=bytearray(HEADER);flat=bytearray()
            for i,(tempo,row)in enumerate(orders[which]):
                head[i]=len(flat);flat.extend((tempo,len(row),*row))
            assert len(flat)<=240
            head[16:16+len(flat)]=flat
            head[256:268]=bytes(r['frame_skip']for r in receipts[which])
            src+='\n.segment "'+segment+'"\n'+table('Header'+which,head)
            src+=''.join(table(names[p],streams[p])for p in sorted(sets[which]-common))
        obj=C.M.assemble(src,{'PLAYER':(0xc003,0x1efd),'SONIC':(0xa000,8192),'SUPER':(0xa000,8192)})
        return obj,streams
    with patch.object(Score,'compile_score',compiler):obj,_=C.M.player(tracks['sonic'],tables)
    entry=obj['symbols']['Host']
    images=dict(common=(b'\x4c'+entry.to_bytes(2,'little')+bytes(obj['images']['PLAYER'])).ljust(8192,b'\0'),
        sonic=bytes(obj['images']['SONIC']).ljust(8192,b'\0'),
        super=bytes(obj['images']['SUPER']).ljust(8192,b'\0'))
    assert all(len(b)==8192 for b in images.values())
    packed={name:encode(b)for name,b in images.items()}
    cursor=0;layout={}
    for name in ('sonic','super','common'):
        blob=packed[name];layout[name]=dict(offset=cursor,size=len(blob));cursor+=len(blob)
    aligned={};padded=0
    for name in ('sonic','super','common'):
        padded=(padded+31)&~31
        aligned[name]=dict(offset=padded,size=len(packed[name]));padded+=len(packed[name])
    return images,entry,dict(owner=owner,source=Original.SOURCE_SHA,voices=list(VOICES),
        hashes={k:H(v)for k,v in images.items()},packed={k:len(v)for k,v in packed.items()},
        total=cursor,archive=layout,archive_aligned_32=aligned,total_aligned_32=padded,
        bank_paths={k:[k,'common']for k in ('sonic','super')},
        wram=dict(sonic=5,super=5,common=6),common_is_shared_tail=True,
        source_tracks=receipts,cues=scores['sonic']['cues'],events=len(events),patterns=len(streams),
        shared_patterns=len(common),promoted_patterns=promoted,
        used={k:len(obj['images'][seg])+(3 if k=='common'else 0)
              for k,seg in (('common','PLAYER'),('sonic','SONIC'),('super','SUPER'))}),scores


def qualify(images,entry,meta,scores):
    installed=C.S.ROM.read_bytes();result={}
    for which in ('sonic','super'):
        class Memory(list):
            def __setitem__(self,k,v):
                if isinstance(k,int)and k==0x5115:self.mapping.append(v)
                super().__setitem__(k,v)
        mem=Memory([0]*65536);mem.mapping=[]
        mem[0xc000:0xe000]=images['common'];mem[0xa000:0xc000]=images[which]
        at=C.M.off(110,0xe000);mem[0xe000:]=installed[at:at+8192]
        cpu=MPU(memory=mem);rows=[];peak=0
        def frame():
            mem[:3]=[251,137,83];mem.mapping.clear();cpu.pc=entry;cpu.sp=0xd5;start=cpu.processorCycles
            while cpu.pc!=0x9a0c:
                assert mem[cpu.pc]and cpu.processorCycles-start<10000,hex(cpu.pc)
                cpu.step()
            assert cpu.sp==0xd5 and mem[:3]==[251,137,83]and mem.mapping==[5,0x8e]
            return cpu.processorCycles-start
        for cue,track in enumerate(meta['cues']):
            song=scores[which]['tracks'][track]
            patterns=[[[90,0,0]for _ in range(4)]for _ in range(len(song['patterns'])*64)]
            for pi,pat in enumerate(song['patterns']):
                for row,ch,note,fx,arg in pat:patterns[64*pi+row][ch]=[note,fx,arg]
            mem[0x101+cue//7]=1<<(cue%7)
            pos=order=seen=0;phase=meta['source_tracks'][which][track]['frame_skip'];digest=sha256()
            seen_positions=set();looped=0
            for tick in range(45000):
                peak=max(peak,frame())
                phase+=meta['source_tracks'][which][track]['frame_skip'];advancing=phase<256;phase&=255
                assert mem[0xdf12]==track and mem[0x727d]==meta['owner']
                assert bool(mem[0xdf2d])==advancing and mem[0xdf2c]==phase
                if not advancing or mem[0xdf27]:continue
                state=(order,pos)
                if state in seen_positions:looped+=1;seen_positions.clear()
                seen_positions.add(state)
                expected=patterns[order*64+pos]
                assert mem[0xdf00:0xdf04]==[e[0]for e in expected],(which,cue,tick,order,pos)
                digest.update(bytes(mem[0xdf00:0xdf0c]));pos+=1
                for note,fx,arg in expected:
                    if fx==11:order=arg-1;pos=0
                    elif fx==13:pos=64
                if pos==64:order=(order+1)%len(song['patterns']);pos=0
                seen+=1
                if looped:break
            else:raise AssertionError((which,cue,'full traversal timeout'))
            rows.append(dict(cue=cue,track=track,rows=seen,frames=tick+1,hash=digest.hexdigest()))
        result[which]=dict(peak_cycles=peak,cues=rows)
    return result


if __name__=='__main__':
    images,entry,meta,scores=compile_shared()
    meta['checks']=qualify(images,entry,meta,scores);meta['entry']=entry
    meta['scope']='Identical full-score common C bank plus variant A data. Complete source-derived compiled row traversals and fractional gates; no hardware mapper/emulator qualification.'
    print(meta['packed'],meta['total'],meta['used'],flush=True)
    out=ROOT/'build/sonic-music-shared-1214/proof.json';out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(meta,indent=2)+'\n')
