"""Reduce the source kit to seven short attacks for the shared E125 mirror."""
from component_split_music_1214 import ROOT,M
from hashlib import sha256
# Bank-tag and original CPU address. Four pitched attacks plus three drums.
KIT=((178,0xc480),(178,0xc740),(178,0xca00),(178,0xccc0),
     (177,0xc4c0),(177,0xc580),(177,0xc980))
ALIASES={(177,0xc200):4,(177,0xc380):5,(177,0xc7c0):6,
         (177,0xd0c0):0,(177,0xd8c0):3,(178,0xc400):4}
BASE=0xf6c0
def overlay(data,donor):
    bass=(ROOT/'audio/bass/water-shield.dmc').read_bytes()
    p=M.off(127,0xf140)
    assert data[p:p+len(bass)]==bass
    p=M.off(125,BASE)
    assert data[p:p+448]==bass[0x580:0x740]
    for i,(bank,pc) in enumerate(KIT):
        a=16+8192*(bank&127)+pc-0xc000
        data[p+64*i:p+64*i+49]=donor[a:a+49]
    assert p+448==M.off(125,0xf880)
def route(code,sy,profiles):
    seen=set()
    for typ in ('n','p'):
        start,length,bank=[sy['dpcm'+typ+key]-0xc000 for key in ('start','len','bank')]
        assert length>start
        for i in range(length-start):
            key=code[bank+i],0xc000+64*(code[start+i]&127)
            if key in KIT:slot=KIT.index(key)
            elif key in ALIASES:slot=ALIASES[key]
            else:continue
            seen.add(key)
            code[start+i]=(BASE-0xc000)//64+slot
            code[length+i]=min(3,code[length+i])
            code[bank+i]=0xfd
    needed={(b,a)for song in (23,54,55,56,58,25,59,32,35,10,9) for b,a,*_ in profiles[song]['samples']}
    assert needed<=seen,needed-seen
    # No source mapper tag may reach $5117, even on an unexpected note.
    k=sy['dpcmstart']-0xc000
    assert code[k:k+8]==bytes.fromhex('8d1751a91f8d1540')
    code[k:k+3]=b'\xea'*3
