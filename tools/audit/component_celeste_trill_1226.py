"""Celeste pulse transport within its existing two-bank music packet."""
from hashlib import sha256
import plan_celeste_dmc_entry_1225 as P
from component_fast_music_1214 import encode

PIN='380abe942c24c32efe55ebb150eb86d6f719fc08856921c766a04216636cd2d1'
H=lambda b:sha256(b).hexdigest()

def pulse_banks(banks):
    score,old=banks
    code=bytearray(old)
    # Length status is not an enable latch. Enabling an already enabled
    # voice preserves its length, envelope and phase. Resume explicitly
    # invalidates the cached high bytes before the native pause handler.
    assert code[0x1bbc:0x1bd8]==bytes.fromhex('ad15502903c903f013a9038d1550a9ff8d70de8d71de8db8de8db9de')
    code[0x1bbc:0x1bd8]=bytes.fromhex('a9038d15504cd8db').ljust(28,b'\0')
    assert code[0x1b0c:0x1b0f]==bytes.fromhex('a9aa48')
    assert code[0x1cb6:0x1d00]==bytes(74)
    resume,_=P.assemble('''
 lda #$ff
 sta $de70
 sta $de71
 sta $deb8
 sta $deb9
 lda #$aa
 pha
 jmp $db0f
''',0xdcb6)
    code[0x1b0c:0x1b0f]=bytes.fromhex('4cb6dc')
    code[0x1cb6:0x1cb6+len(resume)]=resume
    # The original core sometimes deliberately repeats an identical high
    # byte to restart phase/envelope. Carry that intent through the shadow
    # writer so the host's second cache cannot suppress it.
    helper,_=P.assemble('''
 php
 sta $deb3,y
 eor #$ff
 sta $deb8,x
 plp
 rts
''',0xdaad)
    assert code[0x1aad:0x1b00]==bytes(83)
    hits=[i for i in range(0x1aad-2) if code[i:i+3]==bytes.fromhex('99b3de')]
    assert hits==[2083,2137,2183],hits
    for at in hits:code[at:at+3]=bytes.fromhex('20adda')
    code[0x1aad:0x1aad+len(helper)]=helper
    # Each of the three successors is JMP C539. BIT DD90 then either
    # LDA DD24,X or paused LDA DE90 kills A; BIT's A-derived Z is unused.
    # Marker FF for high=0 additionally refreshes disabled sweep 08.
    return (score,bytes(code)),dict(status_reads_removed=True,pause_cache_invalidation=True,
        original_high_write_sites=hits,resume_bytes=len(resume),intent_bytes=len(helper))

def pack(raw,banks):
    stream=b''.join(encode(b)for b in banks)
    capacity=sum(1024-s for s in P.Status.TAILS.values())
    assert len(stream)<=capacity,('Existing Celeste archive full',len(stream),capacity)
    padded=stream.ljust(capacity,b'\0');image=bytearray(raw);records=[]
    for page,start in P.Status.TAILS.items():
        at=1048592+page*1024+start;n=1024-start
        records.append(dict(offset=at,before=raw[at:at+n],after=padded[:n],role='Existing Celeste music tail'))
        image[at:at+n]=padded[:n];padded=padded[n:]
    assert not padded
    out=bytes(image)
    assert P.decode_candidate(out)==(list(banks),len(stream))
    assert P.apply(out,records,True)==raw
    return out,dict(records=records,compressed_bytes=len(stream),capacity=capacity,reserved_tail=capacity-len(stream))

def build(raw,*,chase=True):
    assert H(raw)==PIN
    banks,_=P.decode_candidate(raw)
    prepared=banks
    chase_info=None
    if chase:
        from compact_celeste_chase_1226 import compact_banks
        prepared,chase_info=compact_banks(banks)
    revised,info=pulse_banks(prepared)
    image,packet=pack(raw,revised)
    return image,dict(info,**packet,banks=banks,revised_banks=revised,chase=chase_info)
