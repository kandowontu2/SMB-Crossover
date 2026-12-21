"""Bind generic Game selectors to actual compiled menu/Select roster states."""
from pathlib import Path
from hashlib import sha256
import argparse,inspect,json
import check_remaining_roster_starts_1110 as Inventory
import music_source_pin_1221 as Pin

H=lambda b:sha256(b).hexdigest()


def target(owner,s):
    if owner==5:
        v=s['5fe7']
        return None if v==0 or v>4 else 8 if v==4 else v+2
    if owner==16:return {32:10,64:11}.get(s['730b']&96)
    if owner==43:return {3:13,4:14}.get(s['5ffe'])
    if owner==6:return 15 if s['5fe0']==1 else None
    if owner==0:return 6 if s['730a']==4 else None
    return {23:0,31:1,41:2,32:7,42:8,36:9,26:12}.get(owner)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    source=inspect.getsource(Inventory.inventory)
    needle='profile = dict(raw=I.N.get(model, \'SelectedCharacter\'),'
    assert source.count(needle)==1
    source=source.replace(needle,"profile = dict(group_fields={name:I.N.get(model,name)for name in('FmGroups','FmAlts')},selector_bytes={('%04x'%at):model[at]for at in(0x730a,0x730b,0x5fe7,0x5ffe,0x5fe0)}, raw=I.N.get(model, 'SelectedCharacter'),")
    scope=dict(vars(Inventory));exec(compile(source,'<compiled-menu-music-selectors>','exec'),scope);census=scope['inventory'](raw)
    rows=[]
    for row in census['rows']:
        number=target(row['raw'],row['selector_bytes'])
        if number is not None:rows.append(dict(target=number,**row))
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,installed_SHA256=installed,source_SHA256=H(Path(__file__).read_bytes()),
        rows=rows,all_roster=census['rows'],scope='Actual compiled menu/Select states and names, evaluated against literal Game selector branch tree. Owner uses SelectedCharacter as nearest native cached6002 owner; selector bytes are observed menu-state bytes, not RAM-target constructor calls. Native Game entry should confirm6002 and any menu-to-game selector transformation.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_shared_fetch_roster_1221']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (Pin.ROOT/'docs/qa/music-shared-fetch-roster-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    for number in range(16):print('MUSIC_TARGET_ROSTER',number,[(r['name'],r['raw'],r['variants'],r['selector_bytes'],r['group_fields'])for r in rows if r['target']==number],flush=True)


if __name__=='__main__':main()
