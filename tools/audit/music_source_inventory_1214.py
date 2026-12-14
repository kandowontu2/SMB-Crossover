"""Read-only source identity and static audio register store census. No payloads."""
import json
from pathlib import Path
from hashlib import sha256
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/music-sources-1214'
FILES={
 'GETSU FUMA':'Getsu Fuuma Den (Japan).nes',
 'SHINOBI':'Shinobi (USA) (Unl).nes',
 'JAY MCCRAY':'Journey to Silius (USA).nes',
 'STEVE HERMANN':'Shatterhand (USA).nes',
 'MR GIMMICK':'Mr. Gimmick (Europe).nes',
}
def inspect(path):
    raw=path.read_bytes()
    assert raw[:4]==b'NES\x1a' and not raw[6]&4
    n=raw[4]*16384
    assert len(raw)==16+n+raw[5]*8192
    prg=raw[16:16+n]
    bybank=defaultdict(list)
    for i in range(n-2):
        op,reg,hi=prg[i:i+3]
        if op in (0x8c,0x8d,0x8e,0x99,0x9d) and hi==64 and (reg<=19 or reg in (21,23)):
            bybank[i//8192].append((reg,op))
    groups=[]
    for bank,items in sorted(bybank.items()):
        direct={r for r,op in items if op in (140,141,142)}
        indexed={r for r,op in items if op in (153,157)}
        groups.append(dict(bank=bank,sites=len(items),direct=sorted(direct),indexed=sorted(indexed)))
    return dict(filename=path.name,sha256=sha256(raw).hexdigest(),mapper=raw[6]>>4|raw[7]&240,
                prg_bytes=n,chr_bytes=raw[5]*8192,possible_stores=groups)
def inspect_gb(path):
    raw=path.read_bytes()
    assert len(raw)==32768<<raw[0x148]
    header=(-sum(raw[0x134:0x14d])-25)&255
    checksum=(sum(raw)-sum(raw[0x14e:0x150]))&65535
    assert header==raw[0x14d]
    sites=defaultdict(int)
    for i in range(len(raw)-2):
        if (raw[i]==0xe0 or (raw[i]==0xea and raw[i+2]==255)) and 0x10<=raw[i+1]<=0x26:
            sites[i//16384]+=1
    return dict(filename=path.name,sha256=sha256(raw).hexdigest(),title=raw[0x134:0x144].rstrip(b'\0').decode('ascii'),
                revision=raw[0x14c],cartridge_type=raw[0x147],rom_bytes=len(raw),header_valid=True,
                global_checksum_valid=checksum==int.from_bytes(raw[0x14e:0x150],'big'),
                possible_direct_apu_stores_by_16k_bank=dict(sites))

def main():
    menu=json.loads((ROOT/'docs/qa/music-layout-1214.json').read_bytes())
    identities={r['name']:r for r in menu['identities']}
    result={}
    for name,file in FILES.items():
        d=inspect(Path('C:/NES')/file)
        d['selector']=identities[name]
        result[name]=d
        print(name,[(g['bank'],g['sites'])for g in d['possible_stores']])
    assert len({r['sha256'] for r in result.values()})==5
    gb=inspect_gb(Path('C:/from laptop/Miyoo Onion Backup/Roms/GB')/'Kid Icarus - Of Myths and Monsters (USA, Europe).gb')
    print(gb)
    controls=json.loads((ROOT/'docs/qa/music-menu-1214.json').read_bytes())
    gb['selector']=next(r for r in controls['checks'] if r['character']=='GB PIT')
    result['GB PIT']=gb
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(dict(sources=result,
        scope='File identity and potential APU stores per physical bank (8 KiB NES, 16 KiB GB). Linear scan may include data and misses indirect writes. No score extraction or playback.'),indent=2)+'\n')
if __name__=='__main__':main()
