"""One compact six-cue archive: cold PPU bootstrap, code decode and two scores."""
from pathlib import Path
from unittest.mock import patch
import json
import run_sunny_ram_player_1212 as Raw
import study_sunny_code_bootstrap_1212 as Boot

ROOT,H,N=Raw.B.ROOT,Raw.H,Raw.N
OUT=ROOT/'build/sunny-archive-bootstrap-1212/receipt.json'
ORIGINAL_CONSTRUCT=Raw.construct
ORIGINAL_CONTROLLER=Raw.controller
ORIGINAL_COMPARE=Raw.compare
ARCHIVE_FIRST=743


def archive(p,source):
    decoder,s=Boot.build_decoder_image();rows=[];payload=bytearray()
    for name,blob in p['images'].items():
        packed=Boot.codec.encode(blob);payload.extend(packed)
        rows.append((p['slots'][name][0],len(blob),len(packed),0))
    for bank,tag in((12,5),(11,6)):
        blob=Boot.codec.prg_bank(source,bank);packed=Boot.codec.encode(blob);payload.extend(packed)
        rows.append((0xa000,8192,len(packed),tag))
    constants=dict(s)
    constants.update(SyNextPage=ARCHIVE_FIRST+1)
    text='''
.segment "SY_COLD"
SyCold:
lda #7
sta $5113
lda #<SyNextPage
sta SySourcePage
lda #>SyNextPage
sta SySourcePage+1
lda #0
sta SyLeft
sta SyLeft+1
sta SyRow
SyNextRow:
ldx SyRow
lda SyDirectory,x
sta PpLdStore+1
lda SyDirectory+1,x
sta PpLdStore+2
lda SyDirectory+2,x
sta PpLdRemain
lda SyDirectory+3,x
sta PpLdRemain+1
lda SyDirectory+4,x
sta SyPackedLeft
lda SyDirectory+5,x
sta SyPackedLeft+1
lda SyDirectory+6,x
beq SyNoScoreMap
sta $5115
SyNoScoreMap:
lda #0
sta $00
sta PpLdLoad+1
lda #$60
sta $01
sta PpLdLoad+2
ldy #0
SyCopy:
jsr SyRead
sta ($00),y
iny
bne SyCopyNoCarry
inc $01
SyCopyNoCarry:
lda SyPackedLeft
bne SyPackedLow
dec SyPackedLeft+1
SyPackedLow:
dec SyPackedLeft
lda SyPackedLeft
ora SyPackedLeft+1
bne SyCopy
jsr PpLdDecode
lda SyRow
clc
adc #7
sta SyRow
cmp #42
bne SyNextRow
lda #$be
sta $5115
lda #0
sta $5113
rts
SyRead:
lda SyLeft
ora SyLeft+1
bne SyReadByte
lda SySourcePage+1
sta $5130
lda SySourcePage
sta $5127
sta $512b
inc SySourcePage
bne SyMapNoCarry
inc SySourcePage+1
SyMapNoCarry:
bit $2002
lda #$1c
sta $2006
lda #0
sta $2006
lda $2007
lda #4
sta SyLeft+1
SyReadByte:
lda $2007
pha
lda SyLeft
bne SyReadLow
dec SyLeft+1
SyReadLow:
dec SyLeft
pla
rts
SyLeft:
.byte 0,0
SyPackedLeft:
.byte 0,0
SySourcePage:
.byte 0,0
SyRow:
.byte 0
SyDirectory:
'''
    for dest,size,packed,tag in rows:
        text+='.byte '+','.join(str(v)for v in(dest&255,dest>>8,size&255,size>>8,packed&255,packed>>8,tag))+'\n'
    a=N.Mixer.Joint.Kirby.V1.assemble(N.Mixer.Joint.declarations(constants)+text,{'SY_COLD':(0xd900,768)})
    bootstrap=bytearray(1024);bootstrap[:len(decoder)]=decoder;bootstrap[256:256+len(a['images']['SY_COLD'])]=a['images']['SY_COLD']
    result=bytes(bootstrap)+bytes(payload)
    assert len(result)<=13*1024
    return result,dict(rows=rows,bootstrap_code_bytes=len(decoder)+len(a['images']['SY_COLD']),
                       bootstrap_stored_bytes=1024,packed_payload_bytes=len(payload),archive_bytes=len(result),
                       unused_candidate_bytes=13*1024-len(result),SHA256=H(result))


def construct(raw,p,source,bank,index):
    packed,meta=archive(p,source)
    empty=dict(p,images={})
    image,a=ORIGINAL_CONSTRUCT(raw,empty,source,bank,index);image=bytearray(image)
    off=lambda pc:16+127*8192+pc-0xe000
    load=a['symbols']['Load8K'];fields=a['symbols']['Fields']
    calls=[r['pc']for r in a['instructions']if r['op']=='JSR'and r.get('operand')==load]
    setfields=[r['pc']for r in a['instructions']if r['op']=='JSR'and r.get('operand')==fields]
    assert len(calls)==2 and len(setfields)==4
    image[off(calls[1]):off(calls[1])+3]=b'\xea'*3
    # Change the existing reader's first destination and source to a single
    # 1KiB bootstrap at physical page743, copied to RAM4 offset$1800.
    code=a['instructions'];first=calls[0]
    before=[r for r in code if r['pc']<first]
    pointer=next(r for r in reversed(before)if r['op']=='LDA'and r['mode']=='imm'and r.get('operand')==0x60)
    page=next(r for r in before if r['op']=='LDA'and r['mode']=='imm'and r.get('operand')==0xe4)
    image[off(pointer['pc'])+1]=0x78;image[off(page['pc'])+1]=ARCHIVE_FIRST&255
    assert image[off(load):off(load)+2]==b'\xa2\x08';image[off(load)+1]=1
    tag=5 if bank==12 else 6
    store=next(i for i,r in enumerate(code)if r['op']=='STA'and r.get('operand')==N.SCORE_TAG)
    assert code[store-1]['op']=='LDA'and code[store-1]['operand']==5
    image[off(code[store-1]['pc'])+1]=tag
    extra=0xe000+len(a['images']['DIAG'])
    wrapper=b'\x20\x00\xd9\xa9'+bytes([tag])+b'\x8d\x15\x51\x4c'+fields.to_bytes(2,'little')
    image[off(extra):off(extra)+len(wrapper)]=wrapper
    image[off(setfields[0]):off(setfields[0])+3]=b'\x20'+extra.to_bytes(2,'little')
    # Undo the raw diagnostic payload; only the compact archive is present.
    image[1048592:]=raw[1048592:]
    at=1048592+ARCHIVE_FIRST*1024;image[at:at+len(packed)]=packed
    a['archive']=meta
    return bytes(image),a


def controller(pin,p,a):
    text=ORIGINAL_CONTROLLER(pin,p,a)
    assert text.count('frame<180')==1
    text=text.replace('frame<180','frame<360',1)
    extra='''
local decompressions=0
local ppuReads=0
emu.addMemoryCallback(function()decompressions=decompressions+1 end,emu.callbackType.exec,0xd800)
emu.addMemoryCallback(function()ppuReads=ppuReads+1 end,emu.callbackType.read,0x2007)
'''
    text=text.replace('local calls={}\n',extra+'\nlocal calls={}\n',1)
    text=text.replace('calls=calls,script_RAM_writes=0',
        "archive={decompressions=decompressions,PPUDATA_reads=ppuReads,PC=emu.getState()['cpu.pc'],probe={read(0xc000),read(0xcd17),read(0xd780),read(0x7501),read(0x7502)}},calls=calls,script_RAM_writes=0",1)
    return text


def compare(obs,source,bank,index):
    p=Raw.Public.component();_,meta=archive(p,source)
    reads=meta['archive_bytes']+(meta['archive_bytes']+1023)//1024
    assert obs['archive']['decompressions']==6 and obs['archive']['PPUDATA_reads']==reads,obs['archive']
    row=ORIGINAL_COMPARE(obs,source,bank,index);row['archive']=meta
    return row


def main():
    with patch.multiple(N.Source,CUE_BANKS=(12,12,12,11,11,11),CUE_INDICES=(0,1,2,0,1,2)):
        with patch.multiple(Raw,OUT=OUT,construct=construct,controller=controller,compare=compare):Raw.main()
    q=json.loads(OUT.read_bytes());assert q['passed']and len(q['rows'])==6
    q.update(source_SHA256=H(Path(__file__).read_bytes()),raw_harness_SHA256=H(Path(Raw.__file__).read_bytes()),
        decoder_helper_SHA256=H(Path(Boot.__file__).read_bytes()),score_cold_loaded_bytes=0,
        scope='Private reset-only candidate, six originalcues: one10606Barchive in13KiBcandidateCHR, actual1KiBPPUbootstrap then fourcomponentimages and two complete scorebanks decoded fromcoldRAM7input. Original402API state/AXYP/orderedintents. No game host, allocator lease,IRQ/SFX or gameplay admission.')
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')


if __name__=='__main__':main()
