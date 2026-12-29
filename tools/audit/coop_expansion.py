"""In-memory private co-op 128 KiB MMC5 experiment. No installation."""
from hashlib import sha256
from coop_mario_kernel import assemble
from coop_full_selector import code as menu, EXTENDED
from coop_ram_mount import build, PAGES
from coop_pose_space import farcall

FLIGHT='c85acb0435b3a2a8e6752054e2027e319d780dbc575b4646f796c6f420a914c6'
H=lambda b:sha256(b).hexdigest()
CHR=16+128*8192
at=lambda b,addr:16+b*8192+(addr&8191)


def call(tag,addr,tail=True):
    return farcall(addr,tag,tail=tail).replace(f'#${tag|128:02x}',f'#${tag:02x}')


def bootstrap():
    # Only reset's CrossoverInit call is intercepted. The next native
    # InitializeNameTables overwrites the PPU address before reading it.
    original=build(0xa880,window='C',staged=False)['source']
    body=original[original.index('MountBody:'):]
    probe=original[original.index('Admitted:'):original.index(' jsr MountBody')]
    abort=original[original.index('ProbeRestore:'):original.index('Outcome:')]
    # Bank4's DFF3 is 03/80..83. A failed alias probe must leave it intact.
    source=call(191,0xb5df,False)+"""
sei
lda $077a
and #$18
bne Denied
lda $0779
bpl Admitted
Denied:
rts
"""+probe+"""
lda #$00
sta $dff3
"""+call(253,0xaa9a,False)+"""
cmp #$00
bne Outcome
lda #$a5
sta $dff3
jmp Outcome
"""+abort+"""
Outcome:
pla
sta $0146
pla
jsr Map
lda $0146
pha
jsr $809a
pla
sta $0146
jmp $ab3f
Map:
sta $7da1
sta $5116
rts
"""
    rest="""
bit $2002
lda $0779
sta $2000
lda $073f
sta $2005
lda $0740
sta $2005
ldx #$00
restore:
pla
sta $03,x
inx
cpx #$07
bne @restore
rts
"""
    from coop_ram_mount import assemble as ca
    head=ca('.segment "B"\n'+source,{'B':(0xa880,1024)})['images']['B']
    tail=assemble(rest,0xab3f)
    readback=ca('.segment "B"\n'+body,{'B':(0xaa9a,256)})['images']['B']
    return head,tail,readback


def menu_bridge(entry):
    # Check the cookie via C before fetching any new A-window instructions.
    # Unsupported carts retain the original solo input path.
    return assemble("""
lda $7da1
pha
lda #$0c
sta $7da1
sta $5116
ldx $dff3
pla
sta $7da1
sta $5116
cpx #$a5
beq @valid
lda $dc
ora $dd
tax
stx $7308
eor $6003
and $7308
sta $7308
stx $6003
rts
valid:
"""+call(12,entry),0xa9a1)


def dispatcher(entry):
    return assemble(f"""
lda $0768
cmp #${EXTENDED:02x}
beq @extra
lda #$80
sta $016c
lda #$a8
sta $016d
lda $0768
and #$9f
cmp #$15
lda #$f7
adc #$00
jmp $015a
extra:
jsr $a000
"""+call(237,0xa970),entry)


def payload(image,rows,*,full=False):
    from coop_multibody import compile_worker
    module=compile_worker(image) if not full else compile_worker(image,all_partners=True)
    worker=module['blob']
    entry=0xa000+len(worker)
    select=menu(rows,module['names'],entry)
    draw=entry+len(select)
    data=worker+select+dispatcher(draw)
    assert len(data)<=6144
    return module,data,entry,draw

def compose(parent,rows,*,full=False,alias=False,spectator=True):
    from coop_nmi import BANKS
    from coop_mario_kernel import SOURCE
    assert H(parent)==FLIGHT
    image=bytearray(parent)
    if spectator:
        from coop_lead_spectator import install
        install(image)
    module,data,entry,draw=payload(parent,rows,full=full)
    changes=[]
    def put(bank,pc,end,new):
        off=at(bank,pc)
        assert len(new)<=end-pc,(bank,hex(pc),len(new),end-pc)
        assert pc>>13==(end-1)>>13
        old=parent[off:off+len(new)]
        assert image[off:off+len(new)]==old
        image[off:off+len(new)]=new
        changes.append((bank,hex(pc),len(new)))
    head,tail,body=bootstrap()
    put(109,0xa880,0xa970,head)
    put(109,0xab3f,0xab92,tail)
    put(125,0xaa9a,0xab68,body)
    put(125,0xa9a1,0xaa10,menu_bridge(entry))
    for bank in BANKS:
        old=bytes.fromhex('a9df8d6c01a9b58d6d01a9bf205a01')
        assert image[at(bank,0xe2e7):at(bank,0xe2f6)]==old
        put(bank,0xe2e7,0xe2f6,assemble(call(237,0xa880,False),0xe2e7))
    pos=at(66,0xb0c3)
    assert image[pos:pos+15]==assemble(call(253,0xaa9a,False),0xb0c3)
    put(66,0xb0c3,0xb0d2,assemble(call(253,0xa9a1,False),0xb0c3))
    alive=assemble(SOURCE.split('alive:\n',1)[1].split('head:',1)[0],0xa000)
    pos=image.index(alive,at(43,0xa880),at(43,0xabcc))
    pc=0xa000+(pos-16)%8192
    put(43,pc,pc+len(alive),assemble(call(12,draw),pc))
    assert image[10]==10
    image[10]=10 if alias else 11
    for n,page in enumerate(PAGES):
        offset=CHR+page*1024
        chunk=data[n*1024:(n+1)*1024]
        image[offset:offset+len(chunk)]=chunk
    if full:
        for block in module['repack']['chunks']:
            start=PAGES.index(block['page'])*1024+block['offset']
            assert start>=len(data) and block['offset']+block['bytes']==1024
            offset=CHR+block['page']*1024+block['offset']
            image[offset:offset+block['bytes']]=block['data']
    assert len(image)==len(parent)
    from coop_multibody import report
    return bytes(image),dict(parent=H(parent),candidate_SHA256=H(image),spans=changes,menu=entry,
        draw=draw,worker=len(module['blob']),mounted=len(data),names=module['names'],alias=alias,
        spectator=spectator,pages=report(module)['source_pages'])
