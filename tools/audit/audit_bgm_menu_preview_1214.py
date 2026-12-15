"""Bound genuine selection-preview I/O before reusing it in BGM Test.

This records actual menu publishers, not private cold-body assumptions.
Only compact per-row evidence is appended to the existing component receipt.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import component_music_menu_packed_1213 as Menu
import audit_lives_portraits_1214 as Portrait
import compose_roster_canonical_names_1214 as Names
from check_tmnt_render_oa import address,location

H=lambda b:sha256(b).hexdigest()
ALIAS={'SAMUS':'SAMUS ARAN','BILL':'BILL RIZER','LANCE':'LANCE BEAN','SIMON':'SIMON BELMONT','SCROOGE':'SCROOGE MCDUCK','RYU':'RYU HAYABUSA','SOPHIA':'SOPHIA III'}


def text(glyphs):return ''.join(' 'if x==36 else str(x)if x<10 else chr(x+55)for x in glyphs).rstrip()


def observe(raw,name,pair=False):
    T,N=Names.Fixture.T,Names.Fixture.N
    identity=Portrait.Current.Cadence.Previous.roster(raw)[name]
    b=dict(T.W.Symbols.bundle(),raw=raw);pc=address(b,'DrawSelectionPreview');tag=128|((location(b,'DrawSelectionPreview')-16)//8192)
    class Bus(Names.Fixture.P.Bus64):
        def __init__(self,*args,**kwargs):
            self.preview_active=None;self.previews=[];self.palettes=[];self.observe_opcode=False;self.preview_point=None;self.preview_sequence=0
            super().__init__(*args,**kwargs)
        def __getitem__(self,at):
            if self.preview_active is not None and isinstance(at,int)and at in(0x2002,0x2007):self.preview_active['PPU_reads'].append(at)
            if self.observe_opcode and self.preview_active is not None and isinstance(at,int):
                if at<0x2000 or 0x5c00<=at<0x8000:self.preview_active['native_read_sites'].add((*self.preview_point,at))
                if 0x8000<=at<=0xffff:
                    tag=self.rawtags[(at-0x8000)//8192]
                    if not tag&128:self.preview_active['WRAM_read_sites'].add((*self.preview_point,tag&7,at&8191))
            return super().__getitem__(at)
        def __setitem__(self,at,value):
            if self.preview_active is not None and isinstance(at,int):
                if at in(0x2000,0x2001,0x2005,0x2006,0x2007,0x5113):self.preview_active['hardware_writes'].append((at,value))
                physical=None
                if 0x6000<=at<0x8000:physical=(self.low_bank,at&8191)
                elif 0x8000<=at<=0xffff:
                    bank=self.rawtags[(at-0x8000)//8192]
                    if not bank&128:physical=(bank&7,at&8191)
                if physical is not None:self.preview_active['WRAM_writes'].add(physical)
                if self.observe_opcode and(at<0x2000 or 0x5c00<=at<0x8000):self.preview_active['native_write_sites'].add((*self.preview_point,at))
            return super().__setitem__(at,value)
    class CPU(Names.Fixture.CurrentAuditCPU):
        def step(self):
            m=self.memory;active=m.preview_active
            point=T.point(self);self.memory.preview_point=point
            if point==(tag,pc)or pair and point==(0x83,0xb4ac):
                assert active is None
                m.preview_sequence+=1
                stop=((m[0x101+self.sp]|m[0x102+self.sp]<<8)+1,self.sp+2)
                m.preview_active=dict(stop=stop,cycles=self.processorCycles,PPU_reads=[],hardware_writes=[],WRAM_writes=set(),
                    raw=N.get(m,'SelectedCharacter'),menu=N.get(m,'CrossoverMenuIndex'),far_calls=[],
                    phase='palette'if point==(0x83,0xb4ac)else'preview',queue_before=m[0x4ae],
                    sequence=m.preview_sequence,native_read_sites=set(),native_write_sites=set(),WRAM_read_sites=set())
                active=m.preview_active
            if active is not None:
                if(self.pc,self.sp)==active['stop']:
                    active['cycles']=self.processorCycles-active['cycles']
                    active['WRAM_writes']=sorted(active['WRAM_writes'])
                    for key in('native_read_sites','native_write_sites','WRAM_read_sites'):active[key]=sorted(active[key])
                    active['queue_after']=m[0x4ae]
                    active['appended_queue']=T.peek(m,0x4af+active['queue_before'],0x4af+active['queue_after']).hex()
                    (m.palettes if active['phase']=='palette'else m.previews).append(active);m.preview_active=None
                elif self.pc==0x16b:
                    active['far_calls'].append((m[0x145],m[0x16c]|m[0x16d]<<8))
            m.observe_opcode=True
            try:return super().step()
            finally:m.observe_opcode=False
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',Names.Fixture.P.normal_nmi),patch.object(N,'Bus',Bus):
        m=T.Q.P.O.UI.seed(b,identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        assert T.Q.P.O.UI.menu_name(m)[0]==name
        assert m.previews and m.preview_active is None,(name,'Genuine preview captured')
        Names.Fixture.P.normal_nmi(m)
        pixels=Portrait.pixel_summary(m)
    result=m.previews[-1]
    if pair:
        if m.palettes and m.palettes[-1]['sequence']==result['sequence']-1:
            palette=m.palettes[-1];palette.pop('stop');palette['present']=True
        else:
            palette=dict(present=False,reason='Current selected route bypasses publicGetPlayerColors; preview owns its final palette',PPU_reads=[],hardware_writes=[],WRAM_writes=[],native_read_sites=[],native_write_sites=[],WRAM_read_sites=[],appended_queue='')
        result['palette']=palette
    result.pop('stop');result.update(name=name,slot=identity['slot'],select_cycle=identity['cycle'],
        visible_parts=pixels['visible_parts'],nontransparent_pixels=pixels['nontransparent_pixels'],
        image_SHA256=pixels['normalized_indexed_pixels_SHA256'],CHR_pages=pixels['physical_CHR_pages'],bounds=pixels['pixel_bounds'])
    return result


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--count',type=int,default=101);ap.add_argument('--pair',action='store_true');ap.add_argument('--all-roster',action='store_true');a=ap.parse_args()
    raw=Menu.ROM.read_bytes();rows=Menu.read_rows(raw);path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    key='all_roster_palette_preview_pair_v2_1214'if a.all_roster else'BGM_palette_preview_pair_v2_1214'if a.pair else'BGM_preview_reuse_inventory_1214'
    q=outer.get(key,{})
    if q.get('parent_SHA256')!=H(raw):q=dict(rows={})
    q.update(parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    outer[key]=q
    targets=[(name,name)for name in Portrait.Current.Cadence.Previous.roster(raw)]if a.all_roster else[(str(i),ALIAS.get(text(row['name']),text(row['name'])))for i,row in enumerate(rows)]
    for key_name,name in targets[:a.count]:
        if key_name in q['rows']:continue
        q['rows'][key_name]=observe(raw,name,a.pair)
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
        r=q['rows'][key_name]
        print('BGM_PREVIEW '+json.dumps(dict(row=key_name,name=name,cycles=r['cycles'],PPU_reads=len(r['PPU_reads']),hardware_writes=len(r['hardware_writes']),WRAM_writes=len(r['WRAM_writes']),parts=r['visible_parts']),separators=(',',':')),flush=True)
    q['complete']=len(q['rows'])==len(targets)
    q['no_preview_cold_PPU_IO']=q['complete']and all(not phase['PPU_reads']and not phase['hardware_writes']for r in q['rows'].values()for phase in((r,r['palette'])if a.pair else(r,)))
    q['scope']='Genuine character-selection preview routes only. Reusing the route in BGM requires explicit scratch/identity lifetime, CHR/OAM atomicity and real music ISR qualification; this inventory alone grants none.'
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')


if __name__=='__main__':main()
