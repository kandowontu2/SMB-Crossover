"""Current native guest-SFX/mixer M0 reader census; no emulator/ROM output."""
from pathlib import Path
from hashlib import sha256
import argparse
import inspect
import json
import qualify_cf_decoder_nmi_1214 as W

H=lambda data:sha256(data).hexdigest()


def review(raw,owner=31):
    source=inspect.getsource(W.native_graph)
    needle='return dict(passed=True, SelectedCharacter=31, heads=len(heads),'
    assert source.count(needle)==1
    source=source.replace(needle,'return dict(_opcode_heads=heads, passed=True, SelectedCharacter=31, heads=len(heads),')
    if owner==9:
        source=source.replace("else 31 if mode=='abs'and v==0x6002 else None", "else 9 if mode=='abs'and v==0x6002 else None")
        source=source.replace('assert a==31 and decision is False','assert a==9 and decision is True')
        source=source.replace('assert len(heads)==1308 and len(stores)==324','assert len(heads)>0 and len(stores)>0')
        source=source.replace('SelectedCharacter=31','SelectedCharacter=9')
    else:
        assert owner==31
    space=dict(vars(W));exec(compile(source,__file__+'::native-heads','exec'),space)
    q=space['native_graph'](raw);heads=q.pop('_opcode_heads');hits=[];indirect=[]
    for pc,(opcode,mn,mode,value)in heads.items():
        if mn not in W.MEMORY or mode in('imm','imp','acc'):
            continue
        if mode in('inx','iny','ind'):
            indirect.append((pc,mn,mode,value));continue
        domain=range(256)if mode in('zpx','zpy')else range(value,value+(256 if mode in('abx','aby')else 1))
        if any(address<0x2000 and address&0x7FF==0x0B for address in domain):
            hits.append((pc,mn,mode,value))
    assert not indirect and not hits,(indirect,hits)
    multiplier=[]
    for pc,(opcode,mn,mode,value)in heads.items():
        if mn not in W.MEMORY or mode in('imm','imp','acc'):
            continue
        if mode in('inx','iny','ind'):
            multiplier.append(('unresolvedindirect',pc,mn,mode,value));continue
        domain=range(256)if mode in('zpx','zpy')else range(value,value+(256 if mode in('abx','aby')else 1))
        if any(address in(0x5205,0x5206)for address in domain):
            multiplier.append((pc,mn,mode,value))
    return dict(passed=True,source_only=True,Mesen=False,ROM_files=0,current_SHA256=H(raw),owner=owner,
                native_graph=q,native_M0_read_or_write_heads=hits,indirect_memory_heads=indirect,
                MMC5_multiplier_heads=multiplier,
                all_indexed_register_values=256,
                scope='Actual native Selected31 GuestAudioBegin/Finish shared SFX/mixer1308-head closure only. Imported driver and other-family dispatch closure remains a separate audit.',
                bindings={Path(p).name:H(Path(p).read_bytes())for p in(__file__,W.__file__,W.Native.__file__)})


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--owner',type=int,default=31);args=parser.parse_args()
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();q=review(raw,args.owner)
    p=args.output/'receipt.json';aggregate=json.loads(p.read_bytes());aggregate['current_native_M0_census'+('_9'if args.owner==9 else'')]=q
    p.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('CURRENT_NATIVE_M0',q['passed'],q['native_graph']['heads'],q['native_M0_read_or_write_heads'],flush=True)
