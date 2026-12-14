"""Compile normalized four-channel scores into the shared MMC5 audio interface."""
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU
import compose_mini_music_1214 as M
from indexed_music_loader_1214 import PIN,S
OUT=S.ROOT/'build/gb-music-1214'
FIELDS=('PulseGain','PulseLength','PulseDuty','PulseMod','WaveLength')
EMPTY=M.Audio.S.EMPTY

def compile_bank(score,owner):
    if len(score['cues'])!=14 or not 0<=owner<44:raise ValueError('Invalid host mapping')
    tracks=[]
    tables={key:[] for key in FIELDS}
    for song in score['tracks']:
        for key,allowed in zip(FIELDS,(range(1,16),range(1,256),range(0,256,64),range(2),range(256))):
            value=song[key]
            if value not in allowed:raise ValueError(key)
            tables[key].append(value)
        seq=[]
        for pattern in song['patterns']:
            rows=[[EMPTY]*4 for _ in range(64)]
            for at,ch,note,fx,arg in pattern:
                if not (0<=at<64 and 0<=ch<4 and 0<=note<=90 and fx in (0,7,11,13,14,15)):
                    raise ValueError('Invalid event')
                if (fx==15 and not arg) or (fx==11 and not 1<=arg<=len(song['patterns'])):
                    raise ValueError('Invalid tempo or loop target')
                if rows[at][ch]!=EMPTY:raise ValueError('Duplicate channel event')
                rows[at][ch]=bytes((note,fx,arg))
            seq.append(tuple(tuple(r) for r in rows))
        tracks.append((song['tempo'],seq))
    if not all(0<=i<len(tracks) for i in score['cues']):raise ValueError('Track index')
    obj,writes=M.player(tracks,tables)
    code=bytes(obj['images']['PLAYER'])
    asm=''.join(f'{k}=${obj["symbols"][k]:04x}\n' for k in ('Init','Frame','Silence'))
    # Host runs after WRAM5 has been mapped. Keep its active flag private.
    host=M.HOST[M.HOST.index(' lda $0777'):].split('Tracks:')[0]
    host=host.replace('lda #41',f'lda #{owner}').replace('$6f37','$df2b')
    asm+='.segment "HOST"\n'+host+'Tracks: .byte '+','.join(map(str,score['cues']))+'\n'
    pos=0xc003+len(code)
    add=M.assemble(asm,{'HOST':(pos,0xdf00-pos)})
    bank=(b'\x4c'+pos.to_bytes(2,'little')+code+bytes(add['images']['HOST'])).ljust(8192,b'\0')
    return bank,pos,writes

def fixture():
    # Independent synthetic scales for each cue. No commercial score data.
    tracks=[]
    for i in range(14):
        events=[[0,ch,18+i+ch*4,0,0] for ch in range(4)]
        events+=[[1,0,90,14,0],[2,1,39,7,1],[3,2,90,11,1]]
        tracks.append(dict(tempo=3,patterns=[events],PulseGain=12,PulseLength=4,
                           PulseDuty=(i%4)*64,PulseMod=0,WaveLength=6))
    score=dict(tracks=tracks,cues=list(range(14)))
    return compile_bank(score,6)

def test(raw):
    assert S.H(raw)==PIN
    old,w=M.player()
    assert bytes(old['images']['PLAYER']).ljust(8192,b'\0')==bytes(S.decode(raw,111,1)[0])
    assert w==raw[M.off(14,0xa590):M.off(14,0xa590)+len(w)]
    data,entry,stores=fixture()
    assert stores==w
    mem=[0]*65536
    mem[0xc000:0xe000]=data
    for base,bank in [(0xa000,14),(0xe000,110)]:
        p=M.off(bank,base)
        mem[base:base+8192]=raw[p:p+8192]
    cpu=MPU(memory=mem)
    def tick():
        mem[:3]=[255,128,17]
        cpu.pc=entry
        cpu.sp=0xd5
        now=cpu.processorCycles
        while cpu.pc!=0x9a0c:
            assert cpu.processorCycles-now<5000 and mem[cpu.pc],hex(cpu.pc)
            cpu.step()
        assert cpu.sp==0xd5 and mem[:3]==[255,128,17] and cpu.a==0xa6
        return cpu.processorCycles-now
    periods=[]
    peak=0
    for i in range(14):
        mem[0x101+i//7]=1<<(i%7)
        peak=max(peak,tick())
        assert mem[0x727d]==6 and mem[0xdf12]==i and mem[0x4015]==15
        period=mem[0x7284]+256*(mem[0x7285]&7)
        periods.append(period)
        assert mem[0x7282]&192==(i%4)*64
        snapshot=mem[0xdf00:0xdf2c]
        mem[0x777]=1
        tick()
        assert snapshot==mem[0xdf00:0xdf2c]
        mem[0x777]=0
        for j in range(1,25):
            peak=max(peak,tick())
            if j%12==0:assert mem[0x7284]+256*(mem[0x7285]&7)==period and mem[0xdf27]==0
        mem[0x102]=128
        tick()
        assert not any(mem[a] for a in (0x4015,0x72e5,0x72e6,0xdf2b))
    assert len(set(periods))==14
    return dict(parent=PIN,mini_identical=True,helper_bytes=len(w),test_cues=14,periods=periods,
                peak_cycles=peak,compressed_fixture=len(S.encode(data)),entry=entry,
                scope='Synthetic scales on 6502 with installed register helpers. No GB Pit score or ROM delivery.')
if __name__=='__main__':
    proof=test(S.ROM.read_bytes())
    print(proof)
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(proof,indent=2)+'\n')
