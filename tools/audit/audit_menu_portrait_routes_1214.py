"""Current colored selection-preview route, separate from initial lives."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json
import audit_lives_portraits_1214 as I

H=lambda b:sha256(b).hexdigest()
NAMES=('GETSU FUMA','SHINOBI','METAL STORM','DONKEY KONG JR','PRINCE PERSIA','EXCITEBIKE')

def observe(raw,name):
    row=I.Current.Cadence.Previous.roster(raw)[name];T=I.T;calls=Counter()
    with T.context():
        Base=T.N.NesMPU
        class CPU(Base):
            def step(self):
                m=self.memory
                if self.pc==0x16b:
                    target=m[0x16c]|m[0x16d]<<8
                    tag=m.rawtags[(target-0x8000)//8192]if target>=0x8000 else-1
                    calls[tag,target]+=1
                return super().step()
        with patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.W,'ControllerBus',I.Hot.Bus64),patch.object(T.B.Profile,'normal_nmi',I.Hot.normal_nmi),\
             patch.object(T.N,'Bus',I.Hot.Bus64):
            m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),row['slot'])
            for _ in range(row['cycle']):T.Q.P.O.UI.key(m,32)
            assert T.Q.P.O.UI.menu_name(m)[0]==name
            before=I.snapshot(m);I.Hot.normal_nmi(m)
            after=I.snapshot(m);pixels=I.pixel_summary(m)
    symbols={}
    for n in('FmDrawPreviewSelected','FmDrawPreview','FmPreviewTiles','FmPreviewColors','FmPending','MenuPreviewBudget','DrawSelectionPreview'):
        if n in m.bundle['syms']:
            pc=I.address(m.bundle,n);at=I.location(m.bundle,n)
            symbols[n]=dict(PC=pc,bank=(at-16)//8192,head=raw[at:at+24].hex())
    return dict(name=name,selector=dict(raw=row['raw'],slot=row['slot'],cycle=row['cycle'],variants=row['variants']),
        before=before,after=after,pixels=pixels,
        far_calls=[dict(tag=t,PC=pc,calls=count)for(t,pc),count in calls.most_common()],symbols=symbols)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('names',nargs='*');a=ap.parse_args()
    raw=I.ROM.read_bytes();q=dict(ROM_SHA256=H(raw),source_only=True,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),rows={})
    for name in a.names or NAMES:
        row=observe(raw,name);q['rows'][name]=row;p=row['pixels']
        print('MENU_PORTRAIT',name,p['visible_parts'],p['nontransparent_pixels'],p['physical_CHR_pages'],row['after']['fields'],flush=True)
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes());allq['current_menu_portrait_routes_1214']=q
    path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
if __name__=='__main__':main()
