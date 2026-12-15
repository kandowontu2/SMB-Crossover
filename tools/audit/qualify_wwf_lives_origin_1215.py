"""Actual six-owner WWF lives, public frame, stage and menu/BGM closure."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,ast,json,time
import compose_wwf_lives_origin_1215 as C
import compose_ui_frame_checkpoint_1215 as Full
import qualify_lives_ready_1215 as Life
import qualify_lives_ui_integration_1215 as UI

T,N,R=Life.T,Life.N,UI.R
H=lambda b:sha256(b).hexdigest()

def recorder(base):
    class CPU(base):
        def step(self):
            m=self.memory;point=T.point(self);m.wwf_point=point
            if point==(0xe0,C.START):
                assert m[0x6002]==29 and(m[0x5fe8]&7)<6
                assert m[0x771]==1 and m[0x73f]==6,('Only actual lives calls ColdBody',point,m[0x771],m[0x73f])
                assert not getattr(m,'wwf_body_active',None)
                ret=(m[0x100+((self.sp+1)&255)]|m[0x100+((self.sp+2)&255)]<<8)+1
                m.wwf_body_active=((ret,(self.sp+2)&255),self.processorCycles,T.regs(self))
            active=getattr(m,'wwf_body_active',None)
            if active and(self.pc,self.sp)==active[0]:
                m.wwf_body_calls=getattr(m,'wwf_body_calls',[])+[dict(entry=active[2],returns=T.regs(self),cycles=self.processorCycles-active[1])]
                m.wwf_body_active=None
            return super().step()
    return CPU

def watcher(base):
    class Bus(base):
        def __getitem__(self,at):
            if isinstance(at,int)and 0x8000<=at<=0xffff and self.rawtags[(at-0x8000)//8192]&127==C.BANK and at&8191==C.PC&8191:
                assert not(self[0x771]==0 and self[0x7307]in(2,8)),('Menu/BGM reads changed ColdBody byte',at,getattr(self,'wwf_point',None))
                self.wwf_operand_reads=getattr(self,'wwf_operand_reads',0)+1
            return super().__getitem__(at)
    return Bus

def one(parent,image,name):
    start=time.monotonic();Original=Life.I.recorder
    def composite(base):return recorder(Original(base))
    with patch.object(Life.I,'recorder',composite),patch.object(Life.I.Hot,'Bus64',watcher(Life.I.Hot.Bus64)):
        old,a=Life.capture(parent,name);new,b=Life.capture(image,name)
    assert a.ready_A1==b.ready_A1 and a.ready_return==b.ready_return,('Public A1/DisplayIntermediate AXYP/SP',name)
    assert len(a.wwf_body_calls)==len(b.wwf_body_calls)==1
    assert a.wwf_body_calls==b.wwf_body_calls,('Exact ColdBody public arguments/results/cycles',name,a.wwf_body_calls,b.wwf_body_calls)
    assert a.wwf_operand_reads and b.wwf_operand_reads
    x,y=old['pixels'],new['pixels']
    assert x['normalized_indexed_pixels_SHA256']==y['normalized_indexed_pixels_SHA256']and x['sprite_palette']==y['sprite_palette']
    assert y['pixel_bounds']['top']==x['pixel_bounds']['top']+24
    assert y['pixel_bounds']['bottom_inclusive']==x['pixel_bounds']['bottom_inclusive']+24
    assert y['pixel_bounds']['top']>=89 and y['pixel_bounds']['right_inclusive']<120
    for at in range(0x200,0x300,4):
        assert b[at]==(a[at]+24 if a[at]<239 else a[at]),('Visible-only Y displacement',name,at)
        assert T.peek(a,at+1,at+4)==T.peek(b,at+1,at+4)
    assert a.vram==b.vram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
    native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x300,0x2000),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
    assert not native,('All non-OAM persistent native state',name,native[:32])
    with T.context(),patch.object(N,'NesMPU',recorder(Life.F.CurrentAuditCPU)),patch.object(T.Q.P.O.UI.F,'NesMPU',recorder(Life.F.CurrentAuditCPU)),\
         patch.object(T.B.Profile,'normal_nmi',Life.F.P.normal_nmi):
        for updates in range(300):
            for m in(a,b):T.B.main_step(m,0,Life.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176)for m in(a,b)):break
        else:raise AssertionError(('Actual stage entry bound',name))
        for ordinal in range(4):
            for m in(a,b):T.B.main_step(m,0,Life.I.Hot.Main.Calls())
            assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8]))
            assert a.vram==b.vram and a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
            assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300),('Stage entire OAM exact',name,ordinal)
            native=[i for lo,hi in((0,0x100),(0x145,0x17b),(0x300,0x2000),(0x5c00,0x8000))for i in range(lo,hi)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
            assert not native,('Stage persistent native state',name,ordinal,native[:32])
    return dict(passed=True,name=name,seconds=round(time.monotonic()-start,3),old_bounds=x['pixel_bounds'],new_bounds=y['pixel_bounds'],
        full_lives_indexed_art_colors_world_text_OAM_tiles_attrs_X_actor_music_maps_exact=True,
        exact_ColdBody_and_DisplayIntermediate_AXYP_SP=True,ColdBody_cycles=a.wwf_body_calls[0]['cycles'],extra_cycles=0,
        WORLD_interval=[80,87],new_portrait_minimum_Y=y['pixel_bounds']['top'],overlap=False,
        actual_Main_updates_to_stage=updates+1,first4_Main_all_native_actor_music_entireOAM_PPU_CHR_maps_exact=True)

def menu_bgm(parent,image,save):
    oldBus,oldCPU=R.Bus,R.CPU
    MenuBus,MenuCPU=watcher(oldBus),recorder(oldCPU)
    menu={}
    with T.context(),patch.object(T.W,'ControllerBus',MenuBus),patch.object(N,'Bus',MenuBus),\
         patch.object(N,'NesMPU',MenuCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',MenuCPU):
        machines=[R.full_menu(data,28)for data in(parent,image)]
        for cycle,name in enumerate(C.NAMES):
            public=[]
            for m in machines:
                if cycle:
                    N.put(m,NmiDisable=255);public.append(T.Q.P.O.UI.key(m,32))
                    m.budget_selected_name=T.Q.P.O.UI.menu_name(m)[0];R.Probe.I.Hot.normal_nmi(m)
                assert m.budget_selected_name==name,(cycle,name,m.budget_selected_name)
                assert not getattr(m,'wwf_operand_reads',0)and not getattr(m,'wwf_body_calls',[])
            if public:assert all(public[0][k]==public[1][k]for k in('A','X','Y','P'))
            UI.HeaderQ.Compare.compare(*machines)
            menu[name]=dict(passed=True,slot=28,cycle=cycle,static_A4_index=18+cycle,
                changed_operand_alias_reads=0,ColdBody_calls=0,
                exact='Full menu/Select then real normalNMI: publicAXYP, VRAM/palette/OAM/CHR/all8WRAM/maps/persistentnative.')
    with patch.object(R,'Bus',MenuBus),patch.object(R,'CPU',MenuCPU):
        base=json.loads(Path('build/metal-warm-header-1214/receipt.json').read_bytes())['Lives_UI_integration_BGM_budget_1215']
        assert base['passed']and len(base['rows'])==75
        roster=R.Probe.I.Current.Cadence.Previous.roster(parent)
        directory=[dict(index=int(i),name=row['phases'][0]['name'],raw=roster[row['phases'][0]['name']]['raw'])for i,row in base['rows'].items()]
        assert len(directory)==75 and not any(row['raw']==29 for row in directory)
        assert directory==[dict(index=int(i),name=row['phases'][0]['name'],raw=R.Probe.I.Current.Cadence.Previous.roster(image)[row['phases'][0]['name']]['raw'])for i,row in base['rows'].items()]
        indices=[0,4,27,51,61,65,68,72]
        rows=UI.bgm(parent,image,save,indices)
    for row in rows.values():
        for kind in(0,1):
            old,new=[p for p in row['phases']if p['kind']==kind]
            for k in('hero_mask','details_mask','hero_queue','details_queue','hero_reload'):assert old[k]==new[k]
    return dict(passed=True,menu=menu,rows=rows,WWF_static_A4_indices=list(range(18,24)),
        actual_BGM75_directory=directory,WWF_BGM_rows=0,
        source_all6_menu_no_changed_operand_reads=True,BGM_kind_and_both_phase_queues_deadlines_exact=True,
        phase_image_labels=dict(UI373=H(parent),combined=H(image)),
        scope='All6 actual full menu/Select producers use staticA4 indices18..23 and never read96:BFE3. The actual75-row BGM directory has no WWF/raw29 entry. Eight representative real BGM routes, both BGM/SFX and both publication phases, retain exact queues/reload/mask budgets under an alias-read assertion. No fabricated WWF BGM rows; no whole101 cold replay.')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--menu-bgm',action='store_true');ap.add_argument('names',nargs='*');a=ap.parse_args()
    raw=Life.I.ROM.read_bytes();parent=Full.compose(raw);image=C.compose(parent)
    assert C.inverse(image,H(parent))==parent and C.compose(image)==image and Full.inverse(C.inverse(image))==raw
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.get('WWF_lives_origin_1215',{})
    bind=dict(parent_SHA256=H(parent),candidate_SHA256=H(image),source_SHA256=H(Path(__file__).read_bytes()),composer_source_SHA256=H(Path(C.__file__).read_bytes()))
    if any(q.get(k)!=v for k,v in bind.items()):
        old_source='a46afdae47157b3c1fb4645e362ce4a7193a7170e20a758a0be5845256b8b556'
        fixed_functions='6a15faa789e42a532e40b2341c2a3567c5f7a3d519f176264725cc00a58126b6'
        text=Path(__file__).read_text();tree=ast.parse(text)
        unchanged=H('\n'.join(ast.get_source_segment(text,n)for n in tree.body if isinstance(n,ast.FunctionDef)and n.name in('recorder','watcher','one')).encode())
        if q.get('source_SHA256')==old_source and unchanged==fixed_functions and all(q.get(k)==bind[k]for k in('parent_SHA256','candidate_SHA256','composer_source_SHA256')):
            q['lives_rows_fixture_source_SHA256']=old_source
            q['unchanged_lives_fixture_functions_SHA256']=fixed_functions
            q['fixture_revision_note']='Only invalid BGM six-row assumption replaced; actual six lives/stage function bodies unchanged. Prior source hash retained explicitly.'
        else:q=dict(rows={})
    q.update(bind,source_only=True,Mesen=False,ROM_files=0,passed=False,source_qualified=False,ownership=C.ownership(parent))
    outer['WWF_lives_origin_1215']=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();print('WWF_LIVES_SOURCE_IMAGE',H(parent),H(image),flush=True)
    if a.menu_bgm:
        def checkpoint(rows):q['menu_bgm_partial']=rows;save()
        q['menu_bgm']=menu_bgm(parent,image,checkpoint);q.pop('menu_bgm_partial',None);save()
    else:
        for name in a.names or C.NAMES:
            if name in q['rows']:continue
            q['rows'][name]=one(parent,image,name);save();print('WWF_LIVES_SOURCE',name,q['rows'][name]['seconds'],q['rows'][name]['new_bounds'],flush=True)
    q['source_qualified']=q['passed']=set(q['rows'])==set(C.NAMES)and q.get('menu_bgm',{}).get('passed',False)
    save();print('WWF_LIVES_QUALIFIED',q['source_qualified'],flush=True)

if __name__=='__main__':main()
