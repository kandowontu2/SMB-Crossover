"""In-place two-store nametable fill with the same tile/attribute stream."""
import json
from pathlib import Path
import study_lives_pairs_1215 as P
from py65.devices.mpu6502 import MPU
from study_prince_byte_group_1215 import assemble

AT=16+3*8192+0x1298
TABLE=16+3*8192+0x1226
OLD=bytes.fromhex('a204a0c0a9248d072088d0facad0f7a0408a8dae048daf048d072088d0fa8d42078d43074c8b80a9002088b64c61b6ad470748ad5b0748a900ae0260d0038d5b07')

def program():
    # 224 pairs then 256 pairs, and 32 pairs of zero attributes.
    # At the following SetupIntermediate store X is already proven zero.
    code,labels=assemble('''ldx #2
 ldy #224
 lda #36
Pair:
 sta $2007
 sta $2007
 dey
 bne Pair
 dex
 bmi Done
 bne Pair
 txa
 sta $04ae
 sta $04af
 ldy #32
 bne Pair
Done:
 inx
 sta $0742
 sta $0743
 jmp $808b
Top:
 lda #0
 jsr $b688
 jmp $b661
Setup:
 lda $0747
 pha
 lda $075b
 pha
 ldx $6002
 bne Skip
 stx $075b
Skip:''',0xb298)
    assert len(code)==len(OLD) and labels['Top']==0xb2c1 and labels['Setup']==0xb2c9
    return code

def transform(raw,reverse):
    image=bytearray(raw)
    for offset,old,new in [(TABLE,bytes.fromhex('c7b2bfb2'),bytes.fromhex('c9b2c1b2')),(AT,OLD,program())]:
        assert raw[offset:offset+len(old)] in (old,new)
        image[offset:offset+len(old)]=old if reverse else new
    return bytes(image)

def compose(raw):return transform(P.compose(raw),False)
def inverse(raw):return P.inverse(transform(raw,True))

def test(raw,pc,stop,owner):
    class Bus(list):
        def __setitem__(self,i,v):
            if isinstance(i,int):writes.append((i,v))
            super().__setitem__(i,v)
    m=Bus([0xa5]*65536)
    m[0xa000:0xc000]=raw[16+3*8192:16+4*8192]
    m[0x8000:0xa000]=raw[16+126*8192:16+127*8192]
    m[0x6002:0x6003]=[owner]
    m[0x1de:0x1e0]=[0x5f,0xb2]
    writes=[]
    if pc in (1,2):
        slot=0xb224+pc*2
        pc=m[slot]+256*m[slot+1]
    c=MPU(memory=m,pc=pc)
    c.sp=0xdd;c.p=0x65;c.a=77;c.x=12;c.y=58
    while c.pc!=stop:
        assert c.processorCycles<30000,hex(c.pc)
        c.step()
    return (c.a,c.x,c.y,c.p,c.sp,writes),c.processorCycles

def run():
    raw=P.Clear.Lives.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    # Ignore the private JSR return address at the relocated Top site.
    for task,end in [(0xb279,0xb260),(1,0xb2db),(2,0xb688)]:
        for owner in (0,1,16,255):
            left,a=test(raw,task,end,owner);right,b=test(image,task,end,owner)
            if task==2:
                assert left[:5]==right[:5] and right[5][-1][1]==left[5][-1][1]+2
            else:assert left==right,(task,left[:5],right[:5])
            if task==0xb279:
                assert [v for i,v in left[-1] if i==0x2007]==([36]*960+[0]*64)*2
                costs=[a,b]
    print(costs,P.Clear.H(image))
    path=Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    data['shared_lives_fill_1215']=dict(parent=P.Clear.H(raw),candidate=P.Clear.H(image),cycles=costs)
    path.write_text(json.dumps(data))

def clock(names):
    import profile_lives_exit_native_1215 as Trace
    T=Trace.T
    raw=T.B.ROM.read_bytes()
    image=compose(raw)
    assert inverse(image)==raw
    bundle=Trace.Menu.E.W.Symbols.bundle()
    timer=Trace.Menu.E.W.address(bundle,'ScreenTimer')
    path=Path('build/global-lag-1214/dispatch.json')
    data=json.loads(path.read_bytes())
    group=data.setdefault('shared_fill_clocks',{})
    script=T.B.SHARED/'controller.lua'
    target=T.B.SHARED/'candidate.nes'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    try:
        for name in names:
            for rom in (raw,image):
                lua=Trace.Lives.controller(rom,T.Q.R.PREV.roster(rom)[name],transition=True,settled=True,foot=True)
                mark='q.frames=q.frames+1;if not controllerRead then'
                shot="print('SMB_NATIVE_IMAGE '..base64(emu.takeScreenshot()))"
                assert lua.count(mark)==1 and lua.count(shot)==2
                lua=lua.replace(shot,'-- no images').replace(mark,f'''
 if lifeSeen and not qm.first_stage_frame then
  local k=tostring(r(0x773))..'/'..tostring(r(0x73f))..'/'..tostring(r({timer}))
  qm.clocks=qm.clocks or {{}}
  qm.clocks[k]=(qm.clocks[k] or 0)+1
 end
 '''+mark)
                script.write_text(lua,encoding='utf8')
                target.write_bytes(rom)
                result=T.B.Native.run(script,target,T.B.SHARED/'capture',T.H(rom),180)
                assert result['passed'] and not result['images']
                clocks=result['receipt']['qm']['clocks']
                group.setdefault(T.H(rom),{})[name]=clocks
            a,b=[group[T.H(x)][name] for x in (raw,image)]
            print(name,[(k,a.get(k),b.get(k))for k in a.keys()|b.keys() if a.get(k)!=b.get(k)],flush=True)
            path.write_text(json.dumps(data))
    finally:
        script.write_bytes(idle)
        target.write_bytes(raw)

if __name__=='__main__':
    import sys
    if sys.argv[1:]:clock(sys.argv[1:])
    else:run()
