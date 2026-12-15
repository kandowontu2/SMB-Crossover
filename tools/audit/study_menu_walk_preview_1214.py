"""Typed menu-only call arena for existing Mario/Luigi/Mega Man walk records.

No ROM patch or storage claim. Root owns the eventual idle hook and Mesen.
The real DrawSelectionPreview first establishes its ordinary standing context;
this study then lends only the existing renderer inputs/scratch for walk art.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_lives_portraits_1214 as I
import qualify_empty_actor_music_m0_1214 as F

T,N=I.T,I.T.N
H=lambda b:sha256(b).hexdigest()


def render(m,frame,name):
    b=m.bundle;fields={n:I.address(b,n)for n in('ObjectMetasprite','CurrentOAMOffset')}
    extra=[]
    if name=='LUIGI':
        extra=[I.address(b,'SmPosePtr'),I.address(b,'SmPosePtr')+1,I.address(b,'HpNativeDrawLo'),I.address(b,'HpNativeDrawHi')]
    saved={at:m[at]for at in list(range(3,13))+list(fields.values())+extra}
    # Existing whole-menu sprite clear leaves BGM's non-Y tail scratch alone.
    N.invoke(m,'MoveAllSpritesOffscreen')
    if name=='LUIGI':
        # Luigi is an authored dynamic guest; the generic Mario index is
        # intentionally ignored by its prepared slot0 pointer. Lend only
        # that pointer to its actual right-facing walk record.
        for at in(extra[0],extra[2]):m[at]=frame&255
        for at in(extra[1],extra[3]):m[at]=frame>>8
        index=I.address(b,'METASPRITE_SAMUS_BODY')
    else:index=frame
    m[fields['ObjectMetasprite']]=index;m[fields['CurrentOAMOffset']]=0
    result=N.invoke(m,'DrawMetasprite',a=0,x=index,y=0)
    for at,value in saved.items():m[at]=value
    return result


def one(raw,name,identity):
    with T.context(),patch.object(T.W,'ControllerBus',F.P.Bus64),patch.object(N,'Bus',F.P.Bus64),\
         patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),\
         patch.object(T.B.Profile,'normal_nmi',F.P.normal_nmi):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=raw),identity['slot'])
        for _ in range(identity['select_cycle']):T.Q.P.O.UI.key(m,32)
        assert T.Q.P.O.UI.menu_name(m)[0]==name
        F.P.normal_nmi(m);a=N.fork(m);b=N.fork(m)
        if name=='MARIO':
            frames=[I.address(m.bundle,'METASPRITE_SMALL_MARIO_WALKING_'+str(i))for i in(1,2,3)]
        elif name=='LUIGI':frames=[I.address(m.bundle,'XgLUIGI0_WALK'+str(i)+'Right')for i in(1,2,3)]
        else:frames=[I.address(m.bundle,'METASPRITE_MM_HAIR_WALK'+str(i))for i in(1,2,3)]
        rows=[]
        for frame in frames+frames[::-1]:
            before=T.peek(b,0,0x8000);private=tuple(map(bytes,b.ram[1:8]));queue=T.peek(b,0x4ae,0x503)
            maps=tuple(b.rawtags),b.low_bank,b.upper,tuple(b.chr_latches)
            z=render(b,frame,name)
            delta={i for i,(x,y)in enumerate(zip(before,T.peek(b,0,0x8000)))if x!=y}
            permitted=set(range(0x100,0x300))|set(range(0x15a,0x17b))
            assert delta<=permitted,('Walk renderer non-UI mutation',name,frame,sorted(delta-permitted))
            assert private==tuple(map(bytes,b.ram[1:8]))and queue==T.peek(b,0x4ae,0x503)
            assert maps==(tuple(b.rawtags),b.low_bank,b.upper,tuple(b.chr_latches)),('Walk mapper loan',name)
            assert T.peek(a,3,13)==T.peek(b,3,13)
            F.P.normal_nmi(a);F.P.normal_nmi(b)
            pixels=I.pixel_summary(b)
            rows.append(dict(frame=frame,cycles=z['CPU'],pixels=pixels['normalized_indexed_pixels_SHA256'],
                parts=pixels['visible_parts'],CHR_pages=pixels['physical_CHR_pages']))
        assert len({r['pixels']for r in rows})>=2,('Authored frames do not animate',name,rows)
        # The actual confirm/lives/stage path must erase the menu-only OAM.
        for state in(a,b):
            begin=T.Q.P.O.UI.key(state,16)
            N.invoke(state,'NativeRareGameMenuRoutineCore::ChkContinue',a=begin['A'],x=begin['X'],y=begin['Y'],p=begin['P'])
            N.invoke(state,'PauseRoutine',a=0)
        for step in range(300):
            for state in(a,b):T.B.main_step(state,0,I.Hot.Main.Calls())
            if all(tuple(N.get(state,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176)for state in(a,b)):break
        else:raise AssertionError(('Animated menu stage continuation bound',name))
        for _ in range(4):
            for state in(a,b):T.B.main_step(state,0,I.Hot.Main.Calls())
        assert tuple(map(bytes,a.ram[1:8]))==tuple(map(bytes,b.ram[1:8])),('All actor/music after Start',name)
        assert T.peek(a,0x200,0x300)==T.peek(b,0x200,0x300),('Actual stage sprite after animated menu',name)
        assert T.peek(a,0x4ae,0x503)==T.peek(b,0x4ae,0x503),('Text queue after animated menu',name)
        assert a.rawtags==b.rawtags and a.chr_latches==b.chr_latches and a.vram==b.vram
        return dict(passed=True,name=name,rows=rows,distinct_authored_images=len({r['pixels']for r in rows}),
            actual_menu_Select_confirm_lives_and_stage_updates=step+5,all_actor_music_WRAM1_7_exact=True,
            all_actual_stage_OAM_VRAM_queues_and_maps_exact=True,
            pending='This is a typed source call arena. A funded idle hook, real caller AXYP/stack/SMC read closure and reached-head IRQ/busyNMI proof are still required before native animation.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('names',nargs='*');a=p.parse_args()
    raw=I.ROM.read_bytes();inventory=json.loads(Path('build/shared-attribute-render-1214/receipt.json').read_bytes())['all_roster_palette_preview_pair_v2_1214']
    assert inventory['parent_SHA256']==H(raw)
    path=a.output/'receipt.json';aggregate=json.loads(path.read_bytes());q=aggregate.setdefault('Menu_walk_native_records_1214',dict(rows={}))
    q.update(parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    for name in a.names or('MARIO','LUIGI','MEGA MAN'):
        q['rows'][name]=one(raw,name,inventory['rows'][name]);path.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
        print('MENU_WALK_NATIVE_RECORDS',name,q['rows'][name]['distinct_authored_images'],flush=True)
