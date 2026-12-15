"""Actual granted source image and genuine six-case lives producer proof."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_lives_portraits_1214 as I
import audit_menu_portrait_routes_1214 as Menu
import compose_lives_menu_portraits_1214 as Bridge

H=lambda b:sha256(b).hexdigest()
NAMES=('GETSU FUMA','SHINOBI','METAL STORM','DONKEY KONG JR','PRINCE PERSIA','EXCITEBIKE')
BASE=I.Hot.Bus64
RECORDER=I.recorder

def fixture(raw,name,changed):
    models=[]
    image=Bridge.compose(raw,grant=True)if changed else raw
    class View(BASE):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);models.append(self)
    def recorder(base):
        Parent=RECORDER(base)
        class CPU(Parent):
            def step(self):
                m=self.memory
                if self.pc==0xb33c and m.rawtags[1]==0x83 and m[0x73f]==6:
                    active=getattr(m,'lives_active',None)
                    assert active,'Timer callback is in typed lives producer'
                    m.A1_complete=dict(offset=m[0x4ae],buffer=bytes(m[0x4af:0x503]).hex())
                return super().step()
        return CPU
    with patch.object(I.Hot,'Bus64',View),patch.object(I,'recorder',recorder):row=I.observe(image,name)
    assert len(models)==1
    row['A1_complete']=models[0].A1_complete
    return row,models[0]

def one(raw,name):
    old,a=fixture(raw,name,False);new,b=fixture(raw,name,True)
    assert old['A1_complete']==new['A1_complete'],('Original A1 text/palette effects',name)
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('Actor/musicbanks',name)
    if name in NAMES:
        reference=Menu.observe(raw,name);x=reference['pixels'];y=new['pixels']
        assert x['normalized_indexed_pixels_SHA256']==y['normalized_indexed_pixels_SHA256'],('pixelshape',name,x,y)
        assert x['visible_parts']==y['visible_parts'] and x['physical_CHR_pages']==y['physical_CHR_pages']
        assert x['sprite_palette'][1:4]==y['sprite_palette'][1:4],('bodypaletteP0',name,x['sprite_palette'],y['sprite_palette'])
        assert y['pixel_bounds']['bottom_inclusive']==120,(name,y['pixel_bounds'])
        assert y['pixel_bounds']['left']==x['pixel_bounds']['left']-24
        assert y['pixel_bounds']['top']==x['pixel_bounds']['top']-71
        oldo=bytes.fromhex(new['after_first_normal_NMI']['OAM'])
        assert all(oldo[i]==0xf8 for i in range(4*y['visible_parts'],256,4)),('hiddenOAM',name)
    else:
        assert old['actual_lives']==new['actual_lives'],('Foreignfullportrait',name)
        assert old['after_first_normal_NMI']==new['after_first_normal_NMI'] and old['pixels']==new['pixels'],('Foreignpublished',name)
        native_deltas=[i for i in range(0x17b)if a[i]!=b[i]]
        assert set(native_deltas)<={0x162,0x16a,0x16c,0x16d,0x179},('ForeignnativeRAM',name,native_deltas)
        assert bytes(a[0x200:0x8000])==bytes(b[0x200:0x8000]),('ForeignnativeRAMoutsideSMC',name)
    return dict(passed=True,old=old,new=new,
        exact_all_actor_and_music_WRAM1_7=True,foreign_exact=name not in NAMES,
        original_A1_text_palette_buffer_exact=True,
        note='Exact native32Btimer factoring and granted111 helper. Only standard five FRC arguments/results may remain dirty; no actor/music/cache writes.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('names',nargs='*');a=ap.parse_args()
    raw=I.ROM.read_bytes();path=a.output/'receipt.json';allq=json.loads(path.read_bytes())
    key='lives_menu_bridge_source_proof_1214';q=allq.get(key)
    if q is None or q['ROM_SHA256']!=H(raw):q=dict(ROM_SHA256=H(raw),rows={},allocation_qualified=False)
    q.update(source_SHA256=H(Path(__file__).read_bytes()),bridge_source_SHA256=H(Path(Bridge.__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0,allocation_qualified=True)
    allq[key]=q
    for name in a.names or NAMES:
        q['rows'][name]=one(raw,name)
        path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
        p=q['rows'][name]['new']['pixels'];print('LIVES_BRIDGE',name,p['visible_parts'],p['nontransparent_pixels'],p['pixel_bounds'],flush=True)
if __name__=='__main__':main()
