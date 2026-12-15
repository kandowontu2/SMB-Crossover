"""Bound stable-ID alphabetical input and all current BGM text producers."""
from hashlib import sha256
from pathlib import Path
import argparse,json
import component_bgm_navigation_1214 as UI
import check_music_menu_packed_1213 as Previous

CPU=Previous.CPU
H=lambda b:sha256(b).hexdigest()


def packet(m,s):
    size=m[s['VRAM_Buffer1_Offset']];at=s['VRAM_Buffer1'];assert size==65 and m[at+size]==0
    data=bytes(m[at:at+size+1]);result={};cursor=0
    while cursor<size:
        address=m[at+cursor]<<8|m[at+cursor+1];n=m[at+cursor+2]
        result[address]=bytes(m[at+cursor+3:at+cursor+3+n]);cursor+=n+3
    assert cursor==size
    return data,result


def cases(image,rows,music,s):
    navigation=category=queues=0
    for kind in(0,1):
        order=[r['old_id']for r in UI.visible_rows(image,kind)]
        assert len(order)==(75 if kind else 72)
        for position,row in enumerate(order):
            for playing in(0,1):
                for button,delta in((4,1),(8,-1)):
                    m=CPU.fresh(image,s,row,kind,3,playing);m[s['CrossoverMenuPressed']]=button
                    CPU.invoke(m,s,'SoundTestInput',True)
                    assert(m[s['SoundTestHero']],m[s['SoundTestIndex']],m[s['SoundTestPlaying']],m[s['SoundTestCommand']])==(order[(position+delta)%len(order)],0,0,2)
                    packet(m,s);navigation+=1
            m=CPU.fresh(image,s,row,kind,3);m[s['CrossoverMenuPressed']]=32
            CPU.invoke(m,s,'SoundTestInput',True)
            expected=UI.MUSIC_ALIAS.get(row,row)if kind else row
            assert(m[s['SoundTestHero']],m[s['SoundTestKind']],m[s['SoundTestIndex']])==(expected,kind^1,0)
            packet(m,s);category+=1
    for row,model in enumerate(rows):
        for kind in(0,1):
            cues=model['common']+model['native'];count=len(cues)if kind else 14
            for index in range(count):
                for playing in(0,1):
                    m=CPU.fresh(image,s,row,kind,index,playing);CPU.invoke(m,s,'SoundTestQueue')
                    data,lines=packet(m,s)
                    name=UI.SHARED.get(row,UI.text(model['name']))if not kind else UI.text(model['name'])
                    assert lines[0x20c5]==UI.Names.glyphs(name).ljust(22,b'\x24'),(row,kind,'Hero label',lines)
                    assert lines[0x2284]==(cues[index][2]if kind else music[1][index])
                    assert UI.text(lines[0x222b])==('SFX 'if kind else'BGM ')+('PLAY'if playing else'STOP')
                    assert m[s['R5']]==0xa5
                    queues+=1
    return dict(passed=True,navigation_cases=navigation,category_cases=category,full_queue_cases=queues,
        music_rows=72,SFX_rows=75,all_old_playback_ids_retained=True,all_current_cue_labels_and_R5_exact=True,
        maximum_queue_bytes_including_terminator=66)


def static_page(image,s):
    class Bus(CPU.Bus):
        def __init__(self,data):super().__init__(data);self.latch=0;self.ppu=0;self.vram=bytearray(0x4000)
        def __getitem__(self,at):
            if at==0x2002:self.latch=0;return 0
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if at==0x2006:
                self.ppu=((value&63)<<8)if not self.latch else(self.ppu&0x3f00)|value
                self.latch^=1
            elif at==0x2007:self.vram[self.ppu&0x3fff]=value;self.ppu=(self.ppu+1)&0x3fff
            return super().__setitem__(at,value)
    m=Bus(image);CPU.invoke(m,s,'SoundTestBuildPage')
    expected=((0x204c,'BGM TEST'),(0x22e8,'UD HERO LR TRACK'),(0x232a,'SELECT TYPE'),(0x2364,'A PLAY START STOP B BACK'))
    occupied=set()
    for at,value in expected:
        glyphs=UI.Names.glyphs(value);assert m.vram[at:at+len(glyphs)]==glyphs;occupied.update(range(at,at+len(glyphs)))
    assert all(m.vram[at]==36 for at in range(0x2000,0x23c0)if at not in occupied)
    assert m.vram[0x23c0:0x2400]==bytes([0xaa])*64
    return dict(passed=True,static_text_commands=len(expected),blank_image_region=[72,135],all_unoccupied_tiles_blank=True,existing_gold_font_attributes_retained=True)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();built=UI.build(raw);image=built['image'];assert UI.inverse(image,built['journal'])==raw and UI.compose(image)==image
    rows,music=UI.semantic(image);s=Previous.Previous.symbols();s=dict(s,SoundTestBuildPage=0xa2c5)
    result=cases(image,rows,music,s);page=static_page(image,s)
    q=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,portraits_implemented=False,interrupt_qualified=False,
        parent_SHA256=H(raw),candidate_SHA256=H(image),candidate_PRG99_SHA256=UI.Huff.Five.bank_hash(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(UI.__file__).read_bytes()),
        huffman_source_SHA256=H(Path(UI.Huff.__file__).read_bytes()),metadata=built['metadata'],symbols=built['symbols'],
        source=built['source'],journal=built['journal'],actual_callers=result,static_page=page,inverse_exact=True,
        scope='Private navigation/layout component. User-facing portrait support and changed-lifetime ISR/native pixel checks remain pending; not a delivery claim.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_navigation_layout_1214']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('BGM_NAV_LAYOUT '+json.dumps(dict(passed=True,candidate=H(image),metadata=q['metadata'],cases=result),separators=(',',':')),flush=True)


if __name__=='__main__':main()
