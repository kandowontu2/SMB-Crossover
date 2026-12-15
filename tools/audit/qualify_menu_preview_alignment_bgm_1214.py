"""The actual stopped Sunny BGM publisher keeps its own image placement."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_menu_preview_alignment_1214 as C
import compose_menu_preview_floor_1214 as Floor
import qualify_bgm_pictures_1214 as BGM

H=lambda b:sha256(b).hexdigest()


def run(output):
    UI,T,N=BGM.UI,BGM.T,BGM.N;raw=C.ROM.read_bytes()
    parent=UI.build(UI.Shared.compose(UI.Names.compose(raw)))['image']
    parent=C.Budget.compose(parent);image=C.compose(parent)
    assert C.inverse(image)==parent
    parent,image=Floor.compose(parent),Floor.compose(image)
    entries=[];scans=[];Base=UI.Names.Fixture.CurrentAuditCPU
    class CPU(Base):
        def step(self):
            m=self.memory
            if m.bundle['raw']==image and T.point(self)==(0xc2,C.START):entries.append(N.get(m,'CrossoverMenuState'))
            if m.bundle['raw']==image and T.point(self)==(0xc2,C.program()['symbols']['Scan']):scans.append(N.get(m,'CrossoverMenuState'))
            return super().step()
    with patch.object(UI.Names.Fixture,'CurrentAuditCPU',CPU):
        old=BGM.one(raw,parent,42);new=BGM.one(raw,image,42)
    assert old==new and entries==[8]and not scans,('State8 validator-only return',old,new,entries,scans)
    result=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(C.__file__).read_bytes()),
        actual_BGM_state_at_alignment_entries=entries,OAM_scan_calls=0,actual_stopped_Sunny_publisher=new,
        scope='Existing full-area palette+blank menu bootstrap and actual SoundTestQueue picture path, canonical Sunny row42. Entire returned canonical picture/queue/CHR/palettes/preferences/music8WRAM/maps/NMI timing exact; new alignment takes only its State8 validator-return path.')
    path=output/'receipt.json';outer=json.loads(path.read_bytes());outer['Menu_preview_alignment_BGM_1214']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('MENU_ALIGN_BGM',entries,new['bounds'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args().output)
