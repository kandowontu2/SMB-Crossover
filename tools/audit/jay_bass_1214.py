"""Play the Silius sample sequencer through MMC5 square two."""
from silius_events_1214 import S, TABLE, START, SOURCE

PERIODS=(428,380,340,320,286,254,226,214,190,160,142,128,106,84,72,54)


def cycles(raw,slot):
    # Recover the sample's repeat period in DPCM bits from the sustained body.
    start=16+14*8192+slot*64
    signal=[]
    level=52
    for byte in raw[start:start+993]:
        for bit in range(8):
            level=max(0,min(126,level+(2 if byte>>bit&1 else -2)))
            signal.append(level)
    return min(range(208,310),key=lambda k:sum(
        (signal[j]-signal[j+k])**2 for j in range(400,6500)))


def adapt(banks,raw):
    assert S.H(raw)==SOURCE
    periods={i:cycles(raw,i) for i in range(176,256,16)}
    assert list(periods.values())==[288,256,226,272,240]
    a,b=map(bytearray,banks)
    table=TABLE-0xa000
    # The donor has 28 entries. Silence out-of-table requests.
    b[table:table+208]=bytes(208)
    for i in range(0,112,4):
        rate,level,slot,length=raw[START+0x3f51+i:START+0x3f55+i]
        # Fold only notes below the 11-bit pulse timer's lowest pitch.
        clocks=periods[slot]*PERIODS[rate]
        while clocks>32768:
            clocks/=2
        timer=round(clocks/16)-1
        assert level==52 and length in (62,63) and 8<=timer<2048
        b[table+i:table+i+3]=bytes((timer&255,0x50|(timer>>8),0x43))
    assert a[9:14]==bytes.fromhex('a91f8d1540')
    a[10]=15
    src="""
.segment "BASS"
 lda #3
 sta $5015
 lda $ba32,y
 beq Skip
 sta $5004
 lda $ba30,y
 sta $5006
 lda $ba31,y
 sta $5007
Skip:
 iny
 iny
 iny
 iny
 lda $e5
 jmp $86f7
"""
    assert TABLE==0xba30 and a[0x758:0x75b]==bytes.fromhex('b930ba')
    code=S.M.assemble(src,{'BASS':(0x8758,43)})['images']['BASS']
    a[0x758:0x783]=code.ljust(43,b'\xea')
    return bytes(a),bytes(b)


def mixer(image):
    data=bytearray(image)
    def put(bank,addr,old,new):
        p=16+8192*bank+(addr&8191)
        assert data[p:p+len(old)]==old and len(new)<=len(old)
        data[p:p+len(old)]=new.ljust(len(old),b'\xea')
    # Music Test temporarily restores owner zero before vanilla audio.
    # Retain Celeste and preserve the expansion channel for Jay's variant.
    put(63,0xae8d,b'\xea'*6,bytes.fromhex('ad0a73c90460'))
    put(63,0xaec9,b'\xea'*18,bytes.fromhex('4cdbae d00a 208dae f005 ad0b73 c920 60'))
    put(63,0xb565,bytes.fromhex('ad0a7349040d02604cd8f0'),bytes.fromhex('ad026020ccae4cd8f0'))
    old=bytes.fromhex('adde7229038d1550')+b''.join(
        bytes((0xad,0x92+i,0x72,0x8d,0xe7+i,0x72)) for i in reversed(range(8)))
    src="""
.segment "MIX"
 lda $6002
 cmp #16
 bne Normal
 lda $730b
 cmp #32
 bne Normal
 lda $72de
 and #3
 ora #2
 bne Publish
Normal:
 lda $72de
 and #3
Publish:
 sta $5015
 txa
 pha
 ldx #7
Copy:
 lda $7292,x
 sta $72e7,x
 dex
 bpl Copy
 pla
 tax
"""
    put(29,0xaab5,old,S.M.assemble(src,{'MIX':(0xaab5,len(old))})['images']['MIX'])
    return bytes(data)
