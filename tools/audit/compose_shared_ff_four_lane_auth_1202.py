"""Four-lane FF authentication funded by its existing cold-loader envelope.

All16 cookie bytes and the owner check remain. Four long cold failures share
the existing fifth-guard rejection jump. Two nonzero JMPs become branches;
MapPage moves LDY0 before its discarded PPU read. The two genuine callers
immediately execute LDX4. No padding, RAM or new header cache is borrowed.
"""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reference'))
from sonic_sms_compact_cold_worker_1110 import assemble
import check_ff_header_pair_1124 as Pair

PARENT='84cf6c64c37f79eb5e08900e10470b5aaa411f1c4df5e50af0ba7f29a7bad2de'
CANDIDATE='06ad910b83f2e5d9f41c7248ad1671580c45b8ed75d213578c9d75ca19495dc0'
ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'tools/audit/ff_wram_loader_v3.s'
H=lambda data:sha256(data).hexdigest()
off=Pair.offset
START,END=0xAA2D,0xABA8
OLD_LOAD,LOAD,OLD_MAP,MAP=0xAA6E,0xAA7E,0xAB83,0xAB85
FIELDS=dict(CurrentBankC=0x7DA1,SelectedCharacter=0x6002,OperMode=0x771,
    Mirror_PPUMASK=0x77A,DisableScreenFlag=0x775,NmiDisable=0x139,
    ReloadCHRBank=0x146,X5PublishChr=0xA03D,Mirror_PPUCTRL=0x779,R0=3,R1=4,
    HorizontalScroll=0x742,VerticalScroll=0x743,FwCheck=START,FwCookie=0xAF0E,
    Cookie=0xAF0E,CookieHigh=0xAF16,Cookie4=0xAF12,Cookie8=0xAF16,
    Cookie12=0xAF1A,Restore=0xBFF5)


def lower_long_branches(text):
    number=0
    def branch(match):
        nonlocal number
        inverse={'jne':'beq','jeq':'bne','jpl':'bmi','jcs':'bcc'}[match[1]]
        label='LongContinue'+str(number);number+=1
        return ' '+inverse+' '+label+'\n jmp '+match[2]+'\n'+label+':'
    return re.sub(r'(?m)^ (jne|jeq|jpl|jcs) (\w+)\s*$',branch,text)


@lru_cache(maxsize=1)
def program():
    preamble='\n'.join(f'{name}=${value:04x}'for name,value in FIELDS.items())+'\n'
    text=SOURCE.read_text()
    cold='FwLoad:\n'+text.split('FwLoad:\n',1)[1].split('; Context-safe explicit retirement',1)[0]
    old_load=assemble(preamble+'.segment "LOAD"\n'+lower_long_branches(cold),
                      {'LOAD':(OLD_LOAD,END-OLD_LOAD)})
    old_check=assemble(preamble+'.segment "CHECK"\n'+Pair.CHECK_SOURCE,
                       {'CHECK':(START,65)})
    new=cold.replace(' jne FwLoadRejected',' bne FwLoadRejectJump').replace(
        ' jeq FwLoadRejected',' beq FwLoadRejectJump')
    assert new.count('FwLoadRejectJump')==4
    new=new.replace(' jpl FwLoadRejected',
        ' bmi FwLoadPassedGuards\nFwLoadRejectJump:\n jmp FwLoadRejected\nFwLoadPassedGuards:')
    new=new.replace(' sta $0108,x\n jmp FwRestorePPU',
                    ' sta $0108,x\n bne FwRestorePPU')
    at=new.index('FwLoadWarm:');left,right=new[:at],new[at:]
    assert right.count(' jmp FwRestoreContext')==1
    new=left+right.replace(' jmp FwRestoreContext',' bne FwRestoreContext')
    needle=' lda #0\n sta $2006\n lda $2007                    ; actual buffered-read discard\n ldy #0\n rts'
    assert new.count(needle)==1
    new=new.replace(needle,' ldy #0\n sty $2006\n lda $2007                    ; actual buffered-read discard\n rts')
    new_load=assemble(preamble+'.segment "LOAD"\n'+lower_long_branches(new),
                      {'LOAD':(LOAD,END-LOAD)})
    check=Pair.CHECK_SOURCE.replace(' ldx #7',' ldx #3').replace(
        ' lda $dfe8,x\n cmp CookieHigh,x\n bne Reject',
        ' lda $dfe4,x\n cmp Cookie4,x\n bne Reject\n'
        ' lda $dfe8,x\n cmp Cookie8,x\n bne Reject\n'
        ' lda $dfec,x\n cmp Cookie12,x\n bne Reject')
    new_check=assemble(preamble+'.segment "CHECK"\n'+check,{'CHECK':(START,81)})
    assert old_load['used']['LOAD']==314 and new_load['used']['LOAD']==298
    assert old_check['used']['CHECK']==65 and new_check['used']['CHECK']==81
    assert new_load['symbols']['FwLoad']==LOAD and new_load['symbols']['FwMapPage']==MAP
    assert new_check['images']['CHECK'][:4]==old_check['images']['CHECK'][:4]
    return dict(old=old_check['images']['CHECK']+old_load['images']['LOAD'],
        new=new_check['images']['CHECK']+new_load['images']['LOAD'],
        old_check=old_check,new_check=new_check,old_load=old_load,new_load=new_load,
        old_source=cold,new_source=new,check_source=check)


def static_extents(raw=None):
    p=program()
    return ((off(0xAA1B),bytes.fromhex('206eaa'),bytes.fromhex('207eaa')),
            (off(START),p['old'],p['new']))


def guard(raw):
    assert len(raw)==2097168 and raw[:4]==b'NES\x1a'
    assert raw[off(0xBFF5):off(0xBFF5)+11]==Pair.OLD[-11:]
    assert raw[off(0xB48E):off(0xB493)]==bytes.fromhex('4c2faaeaea')
    assert raw[off(0xABA8):off(0xABAD)]==bytes.fromhex('0848ad0260')


def transform(raw,reverse=False):
    raw=bytes(raw);guard(raw);image=bytearray(raw)
    for at,old,new in static_extents():
        before,after=(new,old)if reverse else(old,new)
        assert raw[at:at+len(before)]==before,('FF four-lane preimage',hex(at),reverse)
        image[at:at+len(after)]=after
    result=bytes(image);guard(result)
    return result


def compose(raw):
    image=transform(raw)
    if CANDIDATE is not None and H(raw)==PARENT:assert H(image)==CANDIDATE
    return image


def inverse(image,expected_parent=None):
    raw=transform(image,True)
    assert transform(raw)==image
    if expected_parent is not None:
        assert H(raw)==(expected_parent if isinstance(expected_parent,str)else H(expected_parent))
    if CANDIDATE is not None and H(image)==CANDIDATE:assert H(raw)==PARENT
    return raw
