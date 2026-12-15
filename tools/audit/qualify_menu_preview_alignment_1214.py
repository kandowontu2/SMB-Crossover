"""Actual all101 menu publication, continuation and ISR alignment controls."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import compose_menu_preview_alignment_1214 as C
import qualify_shared_ui_preview_1214 as ISR

I,F,T,N=C.Walk.Funding.I,C.Walk.Funding.F,C.Walk.Funding.T,C.Walk.Funding.N
H=lambda b:sha256(b).hexdigest()


def inventory():
    return json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())['all_roster_palette_preview_pair_v2_1214']


def full_menu(raw,slot):
    m=N.fresh(dict(T.W.Symbols.bundle(),raw=raw))
    N.put(m,AreaType=1);N.invoke(m,'GetAreaPalette');F.P.normal_nmi(m)
    N.put(m,CrossoverMenuIndex=slot,CrossoverMenuState=1,DisableScreenFlag=1,Mirror_PPUMASK=0,NmiDisable=255)
    N.invoke(m,'CrossoverMenuInput')
    assert N.get(m,'BackgroundColorCtrl')==2
    return m


def models(raw,image):
    class Bus(F.P.Bus64):
        def __init__(self,*args,**kw):
            super().__init__(*args,**kw);self.align_alias_violations=[];self.align_point=None
        def __getitem__(self,at):
            if isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]==0xc2:
                pc=(at&8191)+0xa000
                if C.START<=pc<C.END or C.EXTRA<=pc<C.EXTRA_END or C.DATA<=pc<C.DATA_END:
                    point=self.align_point
                    allowed=point and point[0]==0xc2 and(C.START<=point[1]<C.END or C.EXTRA<=point[1]<C.EXTRA_END)
                    # CurrentAuditCPU checks the next opcode after JSR/RTS
                    # while our marker still names the preceding head. These
                    # are the two literal local control entries, not data
                    # readers of the reclaimed writer/text directory.
                    allowed=allowed or(point,pc)in(((0xc2,C.HOOK),C.START),((0xc2,0xbc30),C.START+3))
                    if self.bundle['raw']==image and not allowed:self.align_alias_violations.append((point,pc))
            return super().__getitem__(at)
    class CPU(F.CurrentAuditCPU):
        def step(self):
            self.memory.align_point=T.point(self)
            return super().step()
    return Bus,CPU


def persistent(a,b,delta,offset):
    x,y=T.peek(a,0,0x8000),T.peek(b,0,0x8000)
    allowed=set(range(0x100,0x1e1))|set(range(0x15a,0x17b))
    for at in range(0x200,0x200+offset,4):
        if x[at]<239:
            assert(y[at]-x[at])&255==delta&255,('Uniform OAM Y translation',hex(at),x[at],y[at],delta)
            allowed.add(at)
        else:assert x[at]==y[at],('Hidden authored part unchanged',hex(at))
    used=max(a[0x4ae],b[0x4ae]);allowed.update(range(0x4af+used+1,0x503))
    differences={at for at,(u,v)in enumerate(zip(x,y))if u!=v}
    assert differences<=allowed,('Persistent native state',sorted(differences-allowed))
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),'All7 actor/music WRAM banks'
    assert(a.rawtags,a.low_bank,a.upper,a.chr_latches)==(b.rawtags,b.low_bank,b.upper,b.chr_latches),'All maps'
    n=a[0x4ae];assert n==b[0x4ae]and T.peek(a,0x4af,0x4af+n+1)==T.peek(b,0x4af,0x4af+n+1),'Published queue'


def audio(m):
    return[(at,v)for at,v in m.joint_io_writes if 0x4000<=at<=0x4017 and at!=0x4014 or 0x5000<=at<=0x5015]


def matrix(raw,image,save):
    groups={};rows={}
    for name,row in inventory()['rows'].items():groups.setdefault(row['slot'],[]).append((row['select_cycle'],name))
    Bus,CPU=models(raw,image)
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        for slot,names in sorted(groups.items()):
            a=full_menu(raw,slot)
            b=full_menu(image,slot)
            F.P.normal_nmi(a);F.P.normal_nmi(b)
            for cycle,name in sorted(names):
                if cycle:old=T.Q.P.O.UI.key(a,32);new=T.Q.P.O.UI.key(b,32)
                else:old=N.invoke(a,'QueueSelection');new=N.invoke(b,'QueueSelection')
                assert T.Q.P.O.UI.menu_name(a)[0]==T.Q.P.O.UI.menu_name(b)[0]==name
                assert[old[k]for k in('A','X','Y','P')]==[new[k]for k in('A','X','Y','P')],('Public menu AXYP',name,old,new)
                # Observe the current artist's hardware pages only after the
                # same real normal NMI that publishes both complete queues.
                F.P.normal_nmi(a);F.P.normal_nmi(b)
                original,changed=I.pixel_summary(a),I.pixel_summary(b)
                offset=256
                assert N.get(a,'CurrentOAMOffset')==N.get(b,'CurrentOAMOffset'),('Original producer offset unchanged',name)
                delta=199-original['pixel_bounds']['bottom_inclusive']
                assert changed['pixel_bounds']['bottom_inclusive']==199,(name,'Opaque feet',original['pixel_bounds'],changed['pixel_bounds'])
                assert original['normalized_indexed_pixels_SHA256']==changed['normalized_indexed_pixels_SHA256'],('Exact authored art/flip/order',name)
                assert original['sprite_palette']==changed['sprite_palette']and original['physical_CHR_pages']==changed['physical_CHR_pages']
                assert original['pixel_bounds']['left']==changed['pixel_bounds']['left']and original['pixel_bounds']['right_inclusive']==changed['pixel_bounds']['right_inclusive']
                persistent(a,b,delta,offset)
                assert a.vram==b.vram and audio(a)==audio(b),('Final whole VRAM/palette and ordered music',name)
                assert not b.align_alias_violations,('External reader of released code/text/directory',name,b.align_alias_violations[:8])
                rows[name]=dict(passed=True,slot=slot,cycle=cycle,parts=original['visible_parts'],old_bounds=original['pixel_bounds'],new_bounds=changed['pixel_bounds'],delta=delta,
                    original_indexed_pixels_SHA256=original['normalized_indexed_pixels_SHA256'],external_alias_reads=0,public_AXYP_queue_VRAM_CHR_palettes_actor_music_exact=True)
                save(rows)
            print('MENU_ALIGN_SLOT',slot,len(rows),flush=True)
    assert len(rows)==101
    return rows


def stage(raw,image,name):
    row=inventory()['rows'][name];Bus,CPU=models(raw,image)
    with T.context(),patch.object(T.W,'ControllerBus',Bus),patch.object(N,'Bus',Bus),\
         patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        machines=[]
        for data in(raw,image):
            m=full_menu(data,row['slot'])
            m.align_selected_name=T.Q.P.O.UI.menu_name(m)[0]
            machines.append(m)
        a,b=machines
        for m in machines:
            F.P.normal_nmi(m)
            for _ in range(row['select_cycle']):
                T.Q.P.O.UI.key(m,32);m.align_selected_name=T.Q.P.O.UI.menu_name(m)[0]
            assert m.align_selected_name==name
            begin=T.Q.P.O.UI.key(m,16)
            N.invoke(m,'NativeRareGameMenuRoutineCore::ChkContinue',a=begin['A'],x=begin['X'],y=begin['Y'],p=begin['P'])
            N.invoke(m,'PauseRoutine',a=0)
        for step in range(300):
            for m in machines:T.B.main_step(m,0,I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176)for m in machines):break
        else:raise AssertionError(('Actual menu to stage bound',name))
        for _ in range(4):
            for m in machines:T.B.main_step(m,0,I.Hot.Main.Calls())
        persistent(a,b,0,256)
        assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300)and a.vram==b.vram
        assert T.peek(a,0x503,0x526)==T.peek(b,0x503,0x526),('Stage repays all Buffer2 scratch',name)
        assert not b.align_alias_violations
    return dict(passed=True,actual_confirm_lives_stage_updates=step+5,stage_OAM_VRAM_actor_music_maps_exact=True,PlayerY_never_borrowed=True)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--stage',action='store_true');p.add_argument('names',nargs='*');args=p.parse_args()
    raw=C.Budget.compose(I.ROM.read_bytes());image=C.compose(raw);assert C.inverse(image,H(raw))==raw
    assert image[C.off(66,0xbc30)]==0x60 and image[C.off(66,C.HOOK):C.off(66,C.HOOK)+3]==bytes.fromhex('20ecab')
    path=args.output/'receipt.json';aggregate=json.loads(path.read_bytes());key='Menu_preview_alignment_stage_1214'if args.stage else'Menu_preview_alignment_all101_1214'
    q=dict(passed=False,rows={},source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(C.__file__).read_bytes()),palette_parent_source_SHA256=H(Path(C.Budget.__file__).read_bytes()))
    aggregate[key]=q
    def save(rows):q['rows']=rows;path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    if args.stage:
        for name in args.names or inventory()['rows']:
            q['rows'][name]=stage(raw,image,name);save(q['rows']);print('MENU_ALIGN_STAGE',name,flush=True)
    else:q['rows']=matrix(raw,image,save)
    q['passed']=True;q['scope']='Normal initialized character-select State2 only; all64 OAM Y cells examined, hidden Y>=239 untouched. Bound all101 authored previews, exact notes/palettes/CHR and public caller ABI. No malformed identity/OAM or old-savestate claim. Native screenshots and actual ISR cuts are separate gates.'
    save(q['rows'])


if __name__=='__main__':main()
