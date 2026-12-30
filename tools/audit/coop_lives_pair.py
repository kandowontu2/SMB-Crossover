"""Source-only co-op lives card. No installer, emulator, or ROM writer.

Only the original bank4 OAM-clear container, direct ring-clear caller, and
computed tail-clear consumer fund this child. All three entries are
qualified against the exact previous instructions. The ready relay remains
safe on the original 64 KiB configuration; only committed co-op calls RAM12.
"""
from hashlib import sha256
from pathlib import Path
from coop_mario_kernel import assemble
from coop_expansion import at, call

H=lambda data:sha256(data).hexdigest()
CLEAR=0xa325
END=0xa3ed
PROXY=0xbeeb
BASE=Path('build/coop-physics/SMB-Crossover-2P-Physics-MMC5.nes')

def clear_source():
    return '''
txa
ldy #$00
sty $06de
ldx #$00
withX:
pha
lda #$f8
loop:
sta $0200,x
inx
inx
inx
inx
bne @loop
pla
tax
lda #$f8
rts
'''

def worker_source():
    return call(194,0xa2d8,False)+'''
php
lda $0767
cmp #$c2
beq @task
done:
plp
lda #$00
rts
task:
lda $073f
cmp #$07
bne @done
txa
pha
tya
pha
lda $dd
pha
lda $013c
pha
lda $0774
pha
ldy #$00
ldx #$20
save:
lda $5d9c,x
pha
tya
sta $5d9c,x
dex
bpl @save
sta $dd
sta $013c
lda #$01
sta $0774
lda #$b0
sta $5d9d
lda #$68
sta $5d9e
'''+call(12,0xb0b1,False)+'''
ldx #$00
restore:
pla
sta $5d9c,x
inx
cpx #$21
bne @restore
pla
sta $0774
pla
sta $013c
pla
sta $dd
ldx #$07
packet:
lda @template,x
sta $04cd,x
dex
bpl @packet
ldy $0766
iny
tya
cmp #$0a
bcc @digit
sbc #$0a
ldx #$9f
stx $04d2
digit:
sta $04d3
lda #$25
sta $04ae
pla
tay
pla
tax
jmp @done
template:
.hex 21d9042924242400
'''

def program():
    clear=bytes(assemble(clear_source(),CLEAR))
    start=CLEAR+len(clear)
    worker=bytes(assemble(worker_source(),start))
    assert len(clear)+len(worker)<=END-CLEAR
    loop=int.from_bytes(assemble(clear_source()+'\njmp @loop',CLEAR)[-2:],'little')
    with_x=int.from_bytes(assemble(clear_source()+'\njmp @withX',CLEAR)[-2:],'little')
    legacy=bytes(assemble(f'pla\nsta $0b\ntxa\nldx $0b\njsr ${with_x:04x}\nclv\nclc\njmp $85b8',0xa24b))
    return dict(clear=clear,worker=worker,start=start,used=len(clear)+len(worker),legacy=legacy,loop=loop,with_x=with_x)

def edits():
    p=program()
    old=bytes(assemble('ldy #$00\nsty $06de\nlda #$f8\n'+
        '\n'.join(f'sta ${0x200+i*4:04x}' for i in range(64))+'\nrts',CLEAR))
    assert len(old)==200
    before_proxy=bytes(assemble(call(194,0xa2d8),PROXY))
    return ((at(4,CLEAR),old,(p['clear']+p['worker']).ljust(200,b'\xea')),
        (at(4,0xa030),bytes.fromhex('a9f8202ca3'),bytes(assemble(f'lda #$00\njsr ${p["with_x"]:04x}',0xa030))),
        (at(4,0xa24b),bytes.fromhex('684a850b4a650b692c850ba9a3850c4cb285'),p['legacy'].ljust(18,b'\xea')),
        (at(111,PROXY),before_proxy,bytes(assemble(call(132,p['start']),PROXY))))

def compose(parent):
    out=bytearray(parent)
    for pos,old,new in edits():
        assert len(old)==len(new)
        assert out[pos:pos+len(old)]==old,('lives exact preimage',pos)
        out[pos:pos+len(old)]=new
    return bytes(out)

def inverse(image):
    out=bytearray(image)
    for pos,old,new in reversed(edits()):
        assert out[pos:pos+len(new)]==new
        out[pos:pos+len(old)]=old
    return bytes(out)

def build(parent=None):
    return compose(BASE.read_bytes() if parent is None else parent)

def clear_checks(parent,image):
    from py65.devices.mpu6502 import MPU
    from itertools import product
    cases=0;costs=[];direct=[]
    for entry,offset,x,p in product(('public','tail','direct'),range(0,256,4),(0,37,255),(0x20,0x61,0xe7)):
        if entry=='direct' and offset:continue
        outputs=[]
        for raw in (parent,image):
            memory=bytearray(65536)
            memory[:0x800]=bytes((i*37+offset)&255 for i in range(0x800))
            memory[0xa000:0xc000]=raw[at(4,0xa000):at(4,0xa000)+8192]
            memory[0x8000:0xa000]=raw[at(126,0x8000):at(126,0x8000)+8192]
            # Both paths reach the unchanged continuation at $85B8.
            cpu=MPU(memory=memory,pc=CLEAR if entry=='public' else 0xa24b if entry=='tail' else 0xa02e)
            cpu.a,cpu.x,cpu.y,cpu.p,cpu.sp=248 if entry=='direct' else 17,x,99 if entry=='public' else 0,p,0xdf
            cpu.stPushWord(0x5aff)
            if entry=='tail':cpu.stPush(offset)
            low=cpu.sp
            for _ in range(2000):
                if cpu.pc==({'tail':0x85b8,'direct':0xa035}.get(entry,0x5b00)):break
                cpu.step();low=min(low,cpu.sp)
            else:raise AssertionError(('clear bound',entry,offset,hex(cpu.pc)))
            assert cpu.pc==({'tail':0x85b8,'direct':0xa035}.get(entry,0x5b00))
            outputs.append((cpu,bytes(memory[:0x100]),bytes(memory[0x200:0x800]),low))
        a,b=outputs
        assert a[2]==b[2],('clear RAM',entry,offset,[(hex(0x200+i),v,b[2][i]) for i,v in enumerate(a[2]) if v!=b[2][i]][:8])
        assert (a[0].a,a[0].x,a[0].y,a[0].sp)==(b[0].a,b[0].x,b[0].y,b[0].sp),(entry,offset)
        assert a[0].p==b[0].p,(entry,offset,a[0].p,b[0].p)
        costs.append(b[0].processorCycles-a[0].processorCycles)
        if entry=='direct':direct.append(costs[-1])
        cases+=1
    return dict(cases=cases,cycles_added_min=min(costs),cycles_added_max=max(costs),guest_direct_delta=max(direct),
        scope='Public325 and actual4:A02E direct caller AXYP/SP/non-stack RAM; all64 aligned tail offsets through newClearWithX then unchanged85B8, AXYP/SP/OAM exact. Only private tailM0/M1 differ;85B8 dispatch remains literal.')

def qualify(output):
    import json
    from check_coop_lives_pair import check
    parent=BASE.read_bytes();image=compose(parent);p=program()
    assert inverse(image)==parent and len(image)==len(parent)
    # A later disjoint PRG119 child commutes with both forward and inverse
    # transformations. The mutation is in-memory only, never a test ROM.
    later=bytearray(parent);later[at(119,0xaa98)]^=1;later=bytes(later)
    after=bytearray(image);after[at(119,0xaa98)]^=1
    assert compose(later)==bytes(after) and inverse(bytes(after))==later
    rejected=0
    for pos,old,new in edits():
        bad=bytearray(parent);bad[pos]^=1
        try:compose(bytes(bad))
        except AssertionError:rejected+=1
        else:raise AssertionError('Changed parent preimage accepted')
        bad=bytearray(image);bad[pos+len(new)-1]^=1
        try:inverse(bytes(bad))
        except AssertionError:rejected+=1
        else:raise AssertionError('Changed child preimage accepted')
    result=dict(source_only=True,ROM_files=0,Mesen=False,
        clear_bytes=len(p['clear']),worker_bytes=len(p['worker']),
        container_bytes=END-CLEAR,used=p['used'],start=hex(p['start']),
        parent_SHA256=H(parent),candidate_SHA256=H(image),exact_inverse=True,
        disjoint_forward_inverse=True,rejected_modified_owned_spans=rejected,
        clear=clear_checks(parent,image),worker=check(image),native_pending=True)
    output=Path(output);output.mkdir(parents=True,exist_ok=True)
    (output/'receipt.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True)
    qualify(ap.parse_args().output)
