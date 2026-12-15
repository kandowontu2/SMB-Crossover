"""Observe genuine current menu/Start/lives portraits, without ROM mutation.

One existing aggregate holds OAM/CHR/palette evidence for every selector.
Pixel hashes are source-model projections, not native screenshots.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
from collections import Counter
import argparse,json,time
import study_cf_main_hot_lag_1214 as Hot
import run_global_opening_lag_1129 as Current
from check_tmnt_render_oa import address,location

H=lambda b:sha256(b).hexdigest()
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
T=Hot.Main.T

class Captured(Exception):pass

def fields(m):
    names=('ObjectMetasprite','SmPosePtr','SmChrBank','PlayerChrBank','Player_X_Position',
        'Player_Y_Position','CurrentOAMOffset','ObjectVerticalFlip','RgOamRotation',
        'GuestOamRotationActive','Player_SprAttrib','SelectedCharacter','OperMode',
        'ScreenRoutineTask','ScreenTimer','ReloadCHRBank')
    return {n:m[address(m.bundle,n)]for n in names if n in m.bundle['syms']}

def snapshot(m):
    at=address(m.bundle,'SmPosePtr')
    return dict(fields=fields(m),SmPosePtr=m[at]|m[at+1]<<8,
        OAM=bytes(list.__getitem__(m,slice(0x200,0x300))).hex(),
        hardware_CHR=list(m.chr_latches),rawmaps=list(m.rawtags),
        sprite_palette=list(m.vram[0x3f10:0x3f20]))

def pixel_summary(m):
    raw=m.bundle['raw'];oam=bytes(list.__getitem__(m,slice(0x200,0x300)))
    parts=[];pixels={};pages=set();raw_visible=[]
    for slot in range(63,-1,-1):
        y,tile,attr,x=oam[slot*4:slot*4+4]
        if y>=239:continue
        page_slot=(4 if tile&1 else 0)+((tile&254)//64)
        physical=m.chr_latches[page_slot];pages.add(physical)
        at=1048592+physical*1024+((tile&62)*16)
        assert at+32<=len(raw),(physical,tile)
        tile_data=raw[at:at+32];part_pixels=0
        for dy in range(16):
            sy=15-dy if attr&128 else dy
            top=0 if sy<8 else 16;row=sy&7
            lo,hi=tile_data[top+row],tile_data[top+row+8]
            for dx in range(8):
                bit=dx if attr&64 else 7-dx
                color=((lo>>bit)&1)|(((hi>>bit)&1)<<1)
                if color:
                    xx,yy=x+dx,y+1+dy
                    if xx<256 and yy<240:
                        pixels[xx,yy]=(attr&3)*4+color;part_pixels+=1
        parts.append(dict(slot=slot,X=x,OAM_Y=y,visible_top=y+1,tile=tile,attributes=attr,
            physical_CHR=physical,CHR_tile_offset=(tile&62)*16,nontransparent_pixels=part_pixels,
            tile_SHA256=H(tile_data)))
        raw_visible.append((slot,y,tile,attr,x))
    bounds=None;digest=None
    if pixels:
        left=min(x for x,y in pixels);right=max(x for x,y in pixels)
        top=min(y for x,y in pixels);bottom=max(y for x,y in pixels)
        bounds=dict(left=left,top=top,right_inclusive=right,bottom_inclusive=bottom,width=right-left+1,height=bottom-top+1)
        blob=bytes(pixels.get((x,y),0)for y in range(top,bottom+1)for x in range(left,right+1))
        digest=H(bytes((right-left+1,bottom-top+1))+blob)
    return dict(visible_parts=len(parts),nontransparent_pixels=len(pixels),pixel_bounds=bounds,
        normalized_indexed_pixels_SHA256=digest,physical_CHR_pages=sorted(pages),
        parts=sorted(parts,key=lambda v:v['slot']),
        sprite_palette=list(m.vram[0x3f10:0x3f20]),
        projection='Current hardware sprite CHR latches, 8x16tile decoding, OAMflip/order, palette indices. No PPU screenshot/background/priority certification.')

def recorder(base):
    class CPU(base):
        def step(self):
            m=self.memory
            if self.pc==0xb3f0 and m.rawtags[1]&127==3 and m[0x771]==1:
                assert not getattr(m,'lives_active',None),'nestedDisplayIntermediate'
                ret=(m[0x100+((self.sp+1)&255)]|m[0x100+((self.sp+2)&255)]<<8)+1
                m.lives_active=dict(return_PC=ret,return_SP=(self.sp+2)&255,begin=snapshot(m),
                    DrawPlayer=None,portrait=None)
            active=getattr(m,'lives_active',None)
            if active:
                if(self.pc,self.sp)==(active['return_PC'],active['return_SP']):
                    active['end']=snapshot(m);m.lives_complete=active;m.lives_active=None
                elif self.pc==0xb345 and m.rawtags[1]&127==3:
                    active['DrawPlayer']=snapshot(m)
                elif self.pc==0xa09c and m.rawtags[1]&127==99:
                    active['portrait']=snapshot(m)
            return super().step()
    return CPU

def normal_nmi(m):
    complete=getattr(m,'lives_complete',None)
    cycles=Hot.normal_nmi(m)
    if complete:
        m.lives_after_NMI=snapshot(m);m.lives_pixels=pixel_summary(m)
        raise Captured
    return cycles

def observe(raw,name):
    started=time.monotonic();models=[]
    class Bus(Hot.Bus64):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);models.append(self)
    with T.context():
        CPU=recorder(T.N.NesMPU)
        with patch.object(T.N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),\
             patch.object(T.W,'ControllerBus',Bus),patch.object(T.B.Profile,'normal_nmi',normal_nmi):
            try:T.Q.P.start(raw,name)
            except Captured:pass
            else:raise AssertionError(('No genuine livesportrait captured',name))
    assert len(models)==1,len(models)
    m=models[0];record=m.lives_complete
    assert record['DrawPlayer'] and record['portrait'],('Missing genuine portrait chain',name)
    return dict(name=name,seconds=round(time.monotonic()-started,3),
        genuine_menu_Select_Start=True,actual_lives=record,after_first_normal_NMI=m.lives_after_NMI,
        pixels=m.lives_pixels)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--offset',type=int,default=0);ap.add_argument('--count',type=int,default=101);a=ap.parse_args()
    raw=ROM.read_bytes();roster=Current.Cadence.Previous.roster(raw);assert len(roster)==101
    path=a.output/'receipt.json';allq=json.loads(path.read_bytes())
    key='current_lives_portraits_1214';q=allq.get(key)
    if q is None or q['ROM_SHA256']!=H(raw):
        q=dict(ROM_SHA256=H(raw),source_only=True,Mesen=False,ROM_files=0,rows={},failures={},passed=False)
    q['source_SHA256']=H(Path(__file__).read_bytes());allq[key]=q
    def save():path.write_text(json.dumps(allq,separators=(',',':'))+'\n')
    save()
    for name in list(roster)[a.offset:a.offset+a.count]:
        row=roster[name]
        try:
            result=observe(raw,name)
            result['selector']=dict(raw=row['raw'],slot=row['slot'],cycle=row['cycle'],variants=row['variants'])
            q['rows'][name]=result;q['failures'].pop(name,None)
            p=result['pixels'];print('LIVES_PORTRAIT',name,p['visible_parts'],p['nontransparent_pixels'],p['pixel_bounds'],p['physical_CHR_pages'],flush=True)
        except Exception as error:
            q['failures'][name]=repr(error);print('LIVES_PORTRAIT_FAIL',name,repr(error),flush=True)
        save()
    q['tested']=len(q['rows']);q['passed']=q['tested']==101 and not q['failures']
    q['zero_parts']=[n for n,r in q['rows'].items()if r['pixels']['visible_parts']==0]
    q['zero_pixels']=[n for n,r in q['rows'].items()if r['pixels']['nontransparent_pixels']==0]
    mario=q['rows'].get('MARIO',{}).get('pixels',{}).get('normalized_indexed_pixels_SHA256')
    q['Mario_indexed_pixel_matches']=[n for n,r in q['rows'].items()if n!='MARIO'and r['pixels']['normalized_indexed_pixels_SHA256']==mario]
    q['scope']='Actual initialized menu/Select/Start, actualDisplayIntermediate/DrawPlayerIntermediate/X5PortraitRender and first normalNMI. OAM/CHR/palette model evidence; rootnativepixelsremainrequired.'
    save();print('LIVES_PORTRAITS_DONE',q['tested'],len(q['failures']),q['zero_parts'],q['zero_pixels'],q['Mario_indexed_pixel_matches'],flush=True)
if __name__=='__main__':main()
