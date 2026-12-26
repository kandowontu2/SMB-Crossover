"""Narrow current return-latch reader classification and first-use binding.

No CPU, candidate composition, ROM output or global dead-SMC assertion.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json

ROOT=Path(__file__).resolve().parents[2]
KEY='BGM_restore_return_latch_classification_1225'
PIN='4d9a296b983a9c87cd25ead15cad8a97029dd835c6139d1694c125423d4c7967'
H=lambda b:sha256(b).hexdigest()
off=lambda b,p:16+b*8192+(p&8191)


def bind(raw,b,p,hexbytes):
    value=bytes.fromhex(hexbytes);assert raw[off(b,p):off(b,p)+len(value)]==value,(b,hex(p))
    return dict(bank=b,PC=f'{p:04X}',hex=hexbytes,SHA256=H(value))


def review(raw):
    assert H(raw)==PIN
    path=ROOT/'build/music-page-wait-1215/receipt.json';table=json.loads(path.read_bytes())
    k='BGM_restore_actual_SMC_first_use_1225';proof=table[k]
    assert proof['passed']and H(json.dumps(proof,separators=(',',':')).encode())=='d1af63e4bed5e115f0bc0a20632f108a0517699848a2cd2a2f872abd10f52315'
    first_source=ROOT/'tools/audit/qualify_bgm_restore_smc_first_use_1225.py'
    assert H(first_source.read_bytes())=='05fb1ed68d77df2ef48c51ac60dec92e8934d070f03285b62e10b03299ebea53'
    saves=(0xa9b7,0xa9e3,0xaa27,0xaabc,0xab0d,0xab6a,0xabb9,0xac08,0xac57,0xaca6,0xacf5,0xad44,0xad93)
    loops=[bind(raw,96,pc-2,'a200bcd0adb95a0148e8e00590f4ad')for pc in saves]
    restore=bind(raw,96,0xab3d,'a20468bcd0ad995a01ca10f6a207')
    saved_p=bind(raw,96,0xab25,'babd130129fe900209019d1301')
    index=bind(raw,96,0xadd0,'081012131f')
    game=bind(raw,20,0xbe58,'adfc7f2920f02eadfc7f291faa4a4a8d64078d6b078a29038d61078d6807bd8ebe8d65078d6c07a9008d60078d67078d57078d0b7360')
    aliases=[]
    for b in(43,109,110,119,120,125,127):
        aliases.append(bind(raw,b,0xe57f,'ad7901488d6a01a9aa8d6c01a9be8d6d01a9ba205a01688d7901'))
        aliases.append(bind(raw,b,0xe698,'ad7901488d6a01a9b38d6c01a9bd8d6d01a987205a01688d7901'))
        assert raw[off(b,0xfffa):off(b,0xfffa)+6]==bytes.fromhex('3ce38fe20080')
    source=(ROOT/'src/megaman_environment.s').read_text()
    assert '.proc EasyLinkFirebarBridge' in source and '.proc EasyLinkHeadResponseBridge' in source
    fire=source.split('.proc EasyLinkFirebarBridge',1)[1].split('.endproc',1)[0]
    head=source.split('.proc EasyLinkHeadResponseBridge',1)[1].split('.endproc',1)[0]
    assert 'farcall CrossoverSourceFirebarDisjoint' in fire and 'farcall EasyLinkHeadResponse' in head
    assert 'lda SafereturnA_SMC+1\n  pha' in fire and 'pla\n  sta SafereturnA_SMC+1' in fire
    assert 'lda SafereturnA_SMC+1\n  pha' in head and 'pla\n  sta SafereturnA_SMC+1' in head
    assert H(raw[off(126,0x8000):off(126,0x8000)+68])=='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9'
    return dict(passed=True,source_only=True,CPU=False,Mesen=False,ROM_files=0,installed=False,new_allocation=False,
        source_SHA256=H(Path(__file__).read_bytes()),current_ROM_SHA256=PIN,
        exact_actual_first_use=dict(path=path.relative_to(ROOT).as_posix(),key=k,
            canonical_insertion_SHA256=H(json.dumps(proof,separators=(',',':')).encode()),
            source=first_source.relative_to(ROOT).as_posix(),source_SHA256=H(first_source.read_bytes()),
            scope='GenuineMode0/Menu8 scores10/11 cold/warm and actualMode0/Menu2 Jay/SteveStart; allfive overwritten beforeanyread on4coldcases,20writes,zero forbiddenreads. This bound receipt remains the actualroute gate.'),
        Game_next_callee=dict(binding=game,
            contract='94:BE58..<BE8E is a closed no-call leaf. Reads7FFC plus its bounded local table and writes0760..076C/0757/730B only. NoSMCread exists before itsRTS; outer016E storesnew0179 before0178 readsit.'),
        WWF_preservation_reader=dict(save_loops=loops,restore=restore,index_table=index,saved_P_patch=saved_p,
            dataflow='Each loop X0..4 loads Y fromADD0, reads015A,Y, pushesbyte, and incrementsX/compares5. LastY=1F reads0179 onlyintoPHA; nextLDA7DA1 killsA. Restore firstPLA old0179, LDYADD0,STA015A,Y; DEX/nextPLA killA. The copiedvalue has no local control, arithmetic, public-register orcallee-argument consumer.',
            stack_contract='SaveOwner pushesP/A/X/Y,8ZP,5SMC,oldC,Reload. At commonAB25 SP is19 below savedP; 0113,X selects savedP. The0179 copy is3aboveSP and is notthatcarry-patchslot. Existing authenticatedprivatecallback/live-frame contract is required; arbitrary corruptstack/pointers areexcluded.',
            scope='Preservation-only localdataflow, not anassertion that every normalNMI entersWWF or that every possiblegraphreader was enumerated.'),
        EasyLink_fixed_readers=dict(bindings=aliases,
            source='src/megaman_environment.s',source_SHA256=H((ROOT/'src/megaman_environment.s').read_bytes()),
            roles=['EasyLinkFirebarBridge foregroundadmittedfirebarcollision','EasyLinkHeadResponseBridge foregroundheadresponse'],
            classification='These two functions save0179 on genuine stack and restoreit. They are foregroundcollision callbacks, not the nativeNMI E33C orIRQ8000 entry; the two immediate nextcallees are UIinput and theclosedGameleaf. They are not substituted as unexplainedNMIreaders.'),
        decision='No unexplainedsemantic0179reader is identified in these named sites. Exactactualcaller first-use proof supplies the finite route closure; source/public/native qualification receipts retain their own scope. No global0179mask or arbitrarycaller waiver.',
        exact_IRQ=dict(vector='8000',physical_PRG=126,bytes=68,
            SHA256=H(raw[off(126,0x8000):off(126,0x8000)+68]),
            expected_SHA256='8af1e8156ac2ae750a69466fd0437f18d089645a0df552b01f02345b8a3e55b9',
            reader_contract='Straight-line68B nativeHUD IRQ savesA/X, accesses5204/0138/0137/03 andPPU/5128, thenRTI. NoSMC/audio/PRGmapping read/write ornestedcall.',
            Cold_I_contract='A3E6 SEI persists throughresidentpublisher,2000reenable,A473Restore untilA47CPLP. IRQ acceptancebeforePLP isexcludedbyI; afterPLP the sameIRQ isSMCindependent.'),
        ISR_window_limit='Publisherreturn→2000reenable→A473Restore occursbefore the first-use receipt armsatLoadreturn. ActualpostenablegenuineNMI read/write qualification is separate and required; preservation-reader classification alone doesnotcloseISRreachability.',
        preserved_review_key='BGM_restore_Colors_independent_static_1225')


def save(path,q):
    old=path.read_bytes();text=old.decode();assert KEY not in json.loads(old);end=text.rfind('}')
    add=(','if json.loads(old)else'')+json.dumps(KEY)+':'+json.dumps(q,separators=(',',':'))
    temp=path.with_name('receipt.return-latch.tmp');temp.write_bytes((text[:end]+add+text[end:]).encode());assert path.read_bytes()==old;temp.replace(path)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    q=review((Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes());save(a.output/'receipt.json',q)
    print('BGM_RETURN_LATCH_REVIEW',q['passed'],H(json.dumps(q,separators=(',',':')).encode()),flush=True)


if __name__=='__main__':main()
