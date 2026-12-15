"""Move the authenticated ROM-only Thomas standing UI portrait down8px.

The exact resident service17 uses this origin. Ordinary gameplay uses the
separate ThDraw/ThGraphics paths. No asset, cache, cookie or music edits.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_lives_ready_1215 as Ready

H=lambda b:sha256(b).hexdigest()
off=Ready.off
BANK,PC=85,0xb81e
OLD=bytes.fromhex('a5bd38e9318509a901e900850a')
NEW=bytes.fromhex('a5bd38e9298509a901e900850a')


def ownership(raw):
    raw=bytes(raw);at=off(BANK,PC-4);actual=raw[at:at+len(OLD)]
    assert actual in(OLD,NEW),('Exact Thomas UI origin arithmetic',actual.hex())
    table=raw[off(79,0xa000):off(79,0xa000)+8192];row=17;index=table[0x1975+row]
    tag=table[0x1a33+index];legacy_entry=table[0x18e5+row]|table[0x1a05+index]<<8
    veneer=raw[off(85,0xb433):off(85,0xb433)+3]
    assert veneer[0]==0x4c
    entry=int.from_bytes(veneer[1:],'little')
    assert entry<PC-4
    prefix=bytes.fromhex('08488a489848')+b''.join(bytes((0xa5,zp,0x48))for zp in range(3,11))
    assert raw[off(85,entry):off(85,entry)+len(prefix)]==prefix,('Current UI AXYP/R0..R7 save contract',hex(entry))
    source=Path('tools/reference/thomas_resident_1031_v3.s').read_text()
    body=source.split('ThColdPortrait:\n',1)[1].split('; Proposed private common funding:',1)[0]
    assert 'lda Player_Y_Position\n sec\n sbc #49\n sta R6'in body and 'ThFar MetaspriteRenderLoop,jsr'in body
    references=[(i,line.strip())for i,line in enumerate(source.splitlines(),1)if 'ThColdPortrait'in line]
    assert len(references)==3 and all('export'in line or 'jmp ThColdPortrait'in line or line=='ThColdPortrait:'for i,line in references)
    direct=[];block=raw[off(85,0xa000):off(85,0xa000)+8192]
    for i in range(8190):
        if block[i]in(0x20,0x4c)and int.from_bytes(block[i+1:i+3],'little')==entry:direct.append(0xa000+i)
    assert direct==[0xb433],('Actual same-bank direct standing UI entry',direct)
    canonical=bytearray(raw[off(85,0xb33a):off(85,0xb900)]);canonical[PC-0xb33a]=0x31
    return dict(passed=True,owner='Thomas existing ROM-only UI resident/service17',physical_PRG=BANK,operand_PC=PC,
        unchanged_legacy_public144_row17=[tag,legacy_entry],resident_service17=[85,0xb433,entry],source_references=references,
        sole_current_same_bank_direct_entry=direct,canonical_resident_SHA256=H(canonical),
        source_SHA256=H(Path('tools/reference/thomas_resident_1031_v3.s').read_bytes()),
        displacement=dict(old_subtraction=49,new_subtraction=41,standing_UI_Y_delta=8),
        scope='Normal initialized Thomas raw10/FmAlts40. Lives moves81..119→89..127. Menu normalizer can compensate maxOAMY175→183 via table8→0; must qualify actual pixels. BGM intentionally moves8down within its image window. Gameplay ThDraw/ThGraphics and every other role remain unchanged.')


def transform(raw,reverse=False):
    raw=bytes(raw);ownership(raw);before,after=(NEW,OLD)if reverse else(OLD,NEW);at=off(BANK,PC-4)
    if raw[at:at+len(before)]==after:return raw
    assert raw[at:at+len(before)]==before
    out=bytearray(raw);out[off(BANK,PC)]=after[4]
    assert sum(a!=b for a,b in zip(raw,out))==1
    return bytes(out)


def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=Ready.Parent.P.ROM.read_bytes();image=compose(raw);assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    result=dict(passed=True,source_only=True,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),binding=ownership(raw),
        changed_byte=[BANK,PC,49,41],all_other_ROM_bytes_exact=True)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Thomas_standing_UI_origin_component_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('THOMAS_STANDING_UI_COMPONENT',H(image),flush=True)


if __name__=='__main__':main()
