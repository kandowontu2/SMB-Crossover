"""Public-call source check for the private BGM transport experiment."""
import json
from pathlib import Path
import qualify_bgm_cold_oam_and_colors_1225 as q
from probe_bgm_private_1226 import trial,H
def run():
    raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    data,z=trial(raw)
    ledger=json.loads(Path('docs/qa/bgm-bank-fit-1226.json').read_bytes())['rows']
    rows=[]
    for tag in range(16):
        v=q.execute(data,dict(symbols=z),tag,False,0)
        print(tag,v['regs'],v['cycles'],v['maps'],v['ppu'],v['minimum_SP'],flush=True)
        for bank in ledger:
            if bank['tag']==tag:
                assert H(v['RAM'][bank['bank']])==bank['output_SHA256']
        assert v['low']==0 and v['native'][:8]==bytes(q.Old.V.ZP)
        assert not any(a==0x2001 and not value&24 for _,a,value in v['IO'])
        rows.append(dict(tag=tag,cycles=v['cycles'],regs=v['regs'],maps=v['maps'],minimum_SP=v['minimum_SP']))
    Path('docs/qa/bgm-private-call-1226.json').write_text(json.dumps(dict(
        parent=H(raw),private=H(data),rows=rows),indent=2)+'\n')

if __name__=='__main__':
    run()
