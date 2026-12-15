"""Source-funded literal menu VRAM header admission, qualification separate.

The C116 helper shares the actual NMI mapping, including E109/E110 music.
No palette capture, native pointer tail, name ordering or new RAM is used.
"""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import argparse,json,re
import compose_menu_palette_budget_1214 as Budget

H=lambda b:sha256(b).hexdigest()
off=Budget.off
ROOT=Path(__file__).resolve().parents[2]
PRE,PRE_END=0xcd28,0xce70
INVERSE={'jne':'beq','jeq':'bne','jcc':'bcs','jcs':'bcc'}
OLD_WORKER=bytes.fromhex('c911d018bdb104c903d011a50338e9068503a906850420b0bd4c5bbc4cbdbcff')
ADMISSION='''
.segment "ADMIT"
Admit:
jsr $bdcf
lda $7307
cmp #2
bne AdmitDone
lda $0779
and #5
bne AdmitDone
lda $0146
beq AdmitDone
lda #$81
sta $0146
AdmitDone:
rts
'''

def assembler():return Budget.Compiler.Asm.Compact.Base.Prior.Compiler.Joint.Kirby.V1

def pre_source(short=()):
    text=(ROOT/'src/parodius_hud_queue.s').read_text()
    text=text.split('.proc PnHudPreUpdateScreen\n',1)[1].split('.endproc',1)[0]
    lines=['.segment "PRE"','Pre:'];branches=[];seen={'Pre'}
    for index,line in enumerate(text.splitlines()):
        line=line.split(';',1)[0].strip()
        if not line:continue
        if not line.endswith(':'):lines.append(f'Source{index}:')
        if line.split()[0]in INVERSE:
            mn,target=line.split();branches.append((index,mn,target))
            lines.append(f'Long{index}:')
            if index in short or target in seen:lines.append(f'b{mn[1:]} {target}')
            else:lines.extend((f'{INVERSE[mn]} Skip{index}',f'jmp {target}',f'Skip{index}:'))
        else:
            lines.append(line)
            if line.endswith(':'):seen.add(line[:-1])
    lines.append('PreEnd:')
    labels={line[:-1]for line in lines if line.endswith(':')}
    tokens=set(re.findall(r'\b[A-Za-z_][A-Za-z_0-9]*\b','\n'.join(lines)))
    bundle=Budget.Compiler.Asm.Fields.W.Symbols.bundle()
    imported={n:Budget.Compiler.Asm.Fields.W.address(bundle,n)for n in tokens if n in bundle['syms']and n not in labels}
    declarations='\n'.join(f'{n}=${v:04x}'for n,v in sorted(imported.items()))+'\n'
    return declarations+'\n'.join(lines)+'\n',branches

@lru_cache(None)
def funding():
    compiler=assembler();source,branches=pre_source()
    original=compiler.assemble(source,{'PRE':(PRE,PRE_END-PRE)})
    before=original['images']['PRE'];assert len(before)==328
    short=set()
    while True:
        source,_=pre_source(short)
        image=compiler.assemble(source,{'PRE':(PRE,PRE_END-PRE)})
        added={i for i,mn,target in branches if -128<=image['symbols'][target]-image['symbols'][f'Long{i}']-2<=127}
        if added<=short:break
        short|=added
    code=image['images']['PRE'];assert len(code)+19<=328,(len(code),len(short))
    return dict(before=before,code=code,short=sorted(short),symbols=image['symbols'],source=source,
        helper=PRE+len(code),capacity=328-len(code),original_source=pre_source()[0])

@lru_cache(None)
def program():
    p=funding();helper=p['helper']
    source=f'''.segment "HEADER"
Header:
lda $0146
cmp #$81
bne Generic
lda ($00),y
tax
jmp $c99b
Generic:
lda ($00),y
asl a
jmp $8051
'''
    h=assembler().assemble(source,{'HEADER':(helper,p['capacity'])})
    assert len(h['images']['HEADER'])==19
    admit=assembler().assemble(ADMISSION,{'ADMIT':(0xbb30,32)})
    assert len(admit['images']['ADMIT'])==28
    text=(ROOT/'src/nmi_vram_fast.s').read_text().split('.proc FastNmiVramCopy\n',1)[1].split('.endproc',1)[0]
    text=re.sub(r'\.repeat 8\s*(.*?)\.endrepeat',lambda m:m[1]*8,text,flags=re.S)
    copy='.segment "COPY"\nCopy:\nNmiR0=$00\nPPUDATA=$2007\nOutputToVRAM=$806b\n'+text+'\n.byte $ea,$ea,$ea\n'
    original=assembler().assemble(copy,{'COPY':(0xc999,99)})
    assert len(original['images']['COPY'])==99 and copy.count('\n sec\n')==1
    compact=assembler().assemble(copy.replace('\n sec\n','\n')+'\n.byte $ea\n',{'COPY':(0xc999,99)})
    assert len(compact['images']['COPY'])==99 and compact['symbols']['Copy']==0xc999
    assert original['images']['COPY'][2:4]==compact['images']['COPY'][2:4]==bytes.fromhex('e008')
    return dict(p,header=h['images']['HEADER'],admission=admit['images']['ADMIT'].ljust(32,b'\xea'),
        old_copy=original['images']['COPY'],copy=compact['images']['COPY'],copy_instructions=compact['instructions'],
        header_symbols=h['symbols'],header_source=source,copy_source=copy)

def changes():
    p=program()
    return ((66,0xbb30,OLD_WORKER,p['admission']),
        (66,0xbb75,bytes.fromhex('20cfbd'),bytes.fromhex('2030bb')),
        (126,0x804e,bytes.fromhex('b1000a'),bytes((0x4c,p['helper']&255,p['helper']>>8))),
        (116,PRE,p['before'],(p['code']+p['header']).ljust(328,b'\xea')),
        (116,0xc999,p['old_copy'],p['copy']))

def transform(raw,reverse=False):
    raw=bytes(raw);p=program();out=bytearray(raw)
    assert raw[off(66,0xbc33):off(66,0xbc33)+126]==Budget.program()['drop'],'Corrected palette parent required'
    assert raw[off(126,0x8051):off(126,0x8054)]==bytes.fromhex('48ad79')
    for bank,pc,before,after in changes():
        if reverse:before,after=after,before
        at=off(bank,pc);actual=raw[at:at+len(before)]
        if actual==after:continue
        assert actual==before,('Exact header component preimage',bank,hex(pc),H(actual),H(before))
        out[at:at+len(after)]=after
    assert out[off(116,0xc9fc):off(116,PRE)]==raw[off(116,0xc9fc):off(116,PRE)],'Capture and preceding HUD queue functions literal'
    assert out[off(126,0x8051):off(126,0x8092)]==raw[off(126,0x8051):off(126,0x8092)],'Generic header/pointer/scroll entries literal'
    assert out[1048592:]==raw[1048592:],'CHR and music archives literal'
    return bytes(out)

def compose(raw,*,grant=False):
    assert grant,'Source-only owned-function factoring and BB30 conditional retirement require root authorization'
    return transform(raw)

def inverse(raw,*,grant=False):
    assert grant
    return transform(raw,True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw=Budget.Compiler.ROM.read_bytes();p=funding()
    actual=raw[off(116,PRE):off(116,PRE_END)]
    assert actual==p['before'],('Complete current PreUpdate source binding',H(actual),H(p['before']))
    q=dict(source_only=True,Mesen=False,ROM_files=0,source_qualified=False,parent_SHA256=H(raw),
        source_SHA256=H(Path(__file__).read_bytes()),physical_PRG=116,owned_function=[PRE,PRE_END],
        original_bytes=len(p['before']),relaxed_bytes=len(p['code']),shortened_branches=p['short'],
        helper=p['helper'],capacity=p['capacity'],before_SHA256=H(p['before']),after_SHA256=H(p['code']),
        symbols=p['symbols'],scope='Exact original full328B PnHudPreUpdateScreen reassembly; only long conditional branches whose targets fit signed8bit become native branches. Entry/following entries retained. No executable ROM composed yet; branch/register/consumer closure and header qualification remain pending.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['menu_NMI_header_funding_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print(json.dumps(q,separators=(',',':')))

if __name__=='__main__':main()
