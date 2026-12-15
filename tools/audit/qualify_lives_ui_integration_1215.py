"""Coherent private lives/menu source integration; one aggregate, no emulator."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,time,itertools
import compose_lives_ui_checkpoint_1215 as Full
import qualify_lives_ready_1215 as Life
import qualify_menu_nmi_header_1215 as HeaderQ
import qualify_bgm_queue_fence_1214 as FenceQ

T,N,R=Life.T,Life.N,HeaderQ.R
H=lambda b:sha256(b).hexdigest()
off=Full.Ready.off

def static(raw,parent,image):
    assert Full.inverse(image)==raw
    parts=(('Ready',lambda b:Full.Ready.compose(b,grant=True)),('Thomas',Full.Thomas.compose),
        ('Prince',Full.Prince.compose),('JaySteve',Full.JaySteve.compose),('Header',lambda b:Full.Header.compose(b,grant=True)))
    footprints={};outputs={}
    for name,apply in parts:
        b=apply(parent);assert apply(b)==b
        footprints[name]={i for i,(x,y)in enumerate(zip(parent,b))if x!=y};outputs[name]=b
    for(a,fa),(b,fb)in itertools.combinations(parts,2):
        assert not footprints[a]&footprints[b],('Owned byte overlap',a,b)
        assert fa(fb(parent))==fb(fa(parent)),('Local composition dependency',a,b)
    assert {i for i,(x,y)in enumerate(zip(parent,image))if x!=y}==set().union(*footprints.values())
    before=R.Probe.I.Current.Cadence.Previous.roster(parent);after=R.Probe.I.Current.Cadence.Previous.roster(image)
    assert before==after and len(after)==101
    Names=Full.Ready.Names
    name_spans=((3,Names.PREFIX,49),(3,Names.ENTRY,3),(66,Names.WORKER+100,147),(111,Names.AUX,158),(111,0xbf98,34))
    for bank,pc,size in name_spans:assert parent[off(bank,pc):off(bank,pc)+size]==image[off(bank,pc):off(bank,pc)+size]
    assert image[off(66,Names.WORKER):off(66,Names.WORKER)+16]==Full.Ready.Funding.CODE
    return dict(passed=True,exact_whole_inverse_to_base=True,all10_local_pairs_commute=True,owned_changed_byte_counts={n:len(v)for n,v in footprints.items()},
        selectors101=after,canonical_selector_publisher_aux_shared_spans_literal=[list(v)for v in name_spans],
        canonical_leaf16_matches_qualified_ready_funding=True,
        unchanged_qualification_reused='Ready finalizer binds32704 leaf cases,101 actual text callers/1010 contexts and101 menus; live canonical main, auxiliary, selector and all101 tuples are byte-exact here. No full cold replay needed for those unchanged producers.')

def budget(m):
    m.validators=[]
    return R.measure(m)

def bgm(parent,image,save,indices):
    rows={};Q=FenceQ.Q;UI=Q.UI;base=Life.I.ROM.read_bytes()
    semantic=UI.Huff.Five.semantic(base)[0];roster=R.Probe.I.Current.Cadence.Previous.roster(base)
    def arena(data,index):
        text=Q.Picture.Audit.text(semantic[index]['name']);name=Q.Picture.Audit.ALIAS.get(text,text)
        identity=roster[name];m=Q.Picture.initialized_menu(data,identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(m,32)
        R.Probe.I.Hot.normal_nmi(m)
        N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,
            SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
        m[0x2ff]=255;N.invoke(m,'SoundTestQueue');return m,name
    with T.context(),patch.object(T.W,'ControllerBus',R.Bus),patch.object(N,'Bus',R.Bus),\
         patch.object(N,'NesMPU',R.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',R.CPU),\
         patch.object(T.B.Profile,'normal_nmi',R.Probe.I.Hot.normal_nmi):
        for index in indices:
            phases=[]
            for data,label in((parent,'UI373'),(image,'combined')):
                m,name=arena(data,index)
                for kind in(0,1):
                    if kind:
                        N.put(m,SoundTestKind=1,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
                        m[0x4af]=0;m[0x2ff]=255;N.invoke(m,'SoundTestQueue')
                    first=m[0x4ae];blob=T.peek(m,0x4af,0x4af+first+1);pending=m[0x2fb]
                    assert first<=31 and pending&128
                    N.put(m,SavedJoypad1Bits=0,SavedJoypad2Bits=0,CrossoverMenuButtons=0,CrossoverMenuPressed=0)
                    N.invoke(m,'CrossoverMenuInput')
                    assert m[0x4ae]==first and T.peek(m,0x4af,0x4af+first+1)==blob and m[0x2fb]==pending,'Fence prevents same-frame merge'
                    requested=m[0x146];hero=budget(m)
                    assert m[0x4ae]==m[0x4af]==0
                    N.put(m,NmiDisable=255,FamilyMainCommit=1);N.invoke(m,'CrossoverMenuInput')
                    assert m[0x4ae]==31 and not m[0x2fb]&128 and not m[0x146]
                    details=budget(m)
                    phases.append(dict(image=label,kind=kind,name=name,hero_reload=requested,hero_bytes=first,
                        hero_mask=hero['mask_enable_worst_with_DMA'],details_mask=details['mask_enable_worst_with_DMA'],
                        hero_queue=hero['queue'],details_queue=details['queue']))
            for kind in(0,1):
                old,new=[p for p in phases if p['kind']==kind]
                assert old['hero_queue']==new['hero_queue']and old['details_queue']==new['details_queue']
            rows[str(index)]=dict(passed=True,phases=phases);save(rows)
            print('COMBINED_BGM_BUDGET',index,max(v['hero_mask']for v in phases if v['image']=='combined'),max(v['details_mask']for v in phases if v['image']=='combined'),flush=True)
    return rows

def ram_projection(a,b,parent,image,name):
    expected={}
    if name=='PRINCE PERSIA':
        old,new=Full.Prince.inspect(parent)['cookie'],Full.Prince.inspect(image)['cookie']
        for bank in(2,3):
            for j,(x,y)in enumerate(zip(old,new)):expected[bank,0x1fe0+j]=(x,y)
    if name in('JAY MCCRAY','STEVE HERMANN'):
        old,new=Full.JaySteve.inspect(parent),Full.JaySteve.inspect(image)
        for bank in(1,2,3):
            for j,(x,y)in enumerate(zip(old['cookie'],new['cookie'])):expected[bank,0x1fe0+j]=(x,y)
        for j,(x,y)in enumerate(zip(old['cookie'],new['cookie'])):expected[1,0x1b9d+j]=(x,y)
        for i,(x,y)in enumerate(zip(old['carrier'][:1024],new['carrier'][:1024])):
            if x!=y:expected[1,0x1800+i]=(x,y)
        for i in(0x1ad1,0x1ad2):expected[1,i]=None
    actual=[]
    for bank in range(1,8):
        for i,(x,y)in enumerate(zip(a.ram[bank],b.ram[bank])):
            if x==y:continue
            assert(bank,i)in expected and(expected[bank,i]is None or expected[bank,i]==(x,y)),('Unexpected actor/music state',name,bank,hex(i),x,y)
            actual.append((bank,i,x,y))
    return actual

def one(parent,image,name):
    start=time.monotonic();old,a=Life.capture(parent,name);new,b=Life.capture(image,name)
    assert a.ready_A1==b.ready_A1 and a.ready_return==b.ready_return,('A1/public DisplayIntermediate contract',name)
    assert old['pixels']['normalized_indexed_pixels_SHA256']==new['pixels']['normalized_indexed_pixels_SHA256'],('Lives shape',name)
    if name=='THOMAS':
        assert new['pixels']['pixel_bounds']['top']==old['pixels']['pixel_bounds']['top']+8
        assert new['pixels']['pixel_bounds']['bottom_inclusive']==old['pixels']['pixel_bounds']['bottom_inclusive']+8
    else:assert old['pixels']['pixel_bounds']==new['pixels']['pixel_bounds']
    diffs=[at for at,(x,y)in enumerate(zip(a.vram,b.vram))if x!=y]
    assert set(diffs)<=({0x3f12}if name=='DONKEY KONG'else set()),('Lives text/palette',name,diffs[:24])
    if name=='DONKEY KONG':assert list(b.vram[0x3f11:0x3f14])==[0x30,0x36,6]
    assert a.rawtags==b.rawtags and a.chr_latches==b.chr_latches
    residue=ram_projection(a,b,parent,image,name)
    with T.context(),patch.object(N,'NesMPU',Life.F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Life.F.CurrentAuditCPU),\
         patch.object(T.B.Profile,'normal_nmi',Life.F.P.normal_nmi):
        for updates in range(300):
            for m in(a,b):T.B.main_step(m,0,Life.I.Hot.Main.Calls())
            if all(tuple(N.get(m,k)for k in('OperMode','OperMode_Task','GameEngineSubroutine','Player_Y_Position'))==(1,3,8,176)for m in(a,b)):break
        else:raise AssertionError(('Natural first stage bound',name))
        for ordinal in range(4):
            for m in(a,b):T.B.main_step(m,0,Life.I.Hot.Main.Calls())
            residue=ram_projection(a,b,parent,image,name)
            assert a.vram==b.vram and a.chr_latches==b.chr_latches and a.rawtags==b.rawtags,('Stage full text/palette/CHR/maps',name,ordinal)
            visible=lambda m:[T.peek(m,at,at+4)for at in range(0x200,0x300,4)if m[at]<239]
            assert visible(a)==visible(b),('Stage visible OAM',name,ordinal)
    return dict(passed=True,seconds=round(time.monotonic()-start,3),natural_updates_to_stage=updates+1,first_stage_Main_updates=4,
        exact_A1_public_return_and_name_text=True,lives_bounds=[old['pixels']['pixel_bounds'],new['pixels']['pixel_bounds']],
        intentional_DK_lives_shade=name=='DONKEY KONG',intentional_Thomas_lives_Y8=name=='THOMAS',
        stage_VRAM_palette_visibleOAM_CHR_maps_and_actor_music_exact_except_qualified_cold_residue=True,
        scoped_cookie_retired_kernel_differences=residue)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--bgm',action='store_true');ap.add_argument('--rows',nargs='*',type=int);ap.add_argument('names',nargs='*');args=ap.parse_args()
    raw=Life.I.ROM.read_bytes();parent=Full.UI.compose(raw);image=Full.compose(raw)
    path=args.output/'receipt.json';outer=json.loads(path.read_bytes());key='Lives_UI_integration_BGM_budget_1215'if args.bgm else'Lives_UI_integration_stage_1215'
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=H(parent),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),wrapper_SHA256=H(Path(Full.__file__).read_bytes()),rows={})
    oldq=outer.get(key,{})
    if all(oldq.get(k)==q[k]for k in('parent_SHA256','candidate_SHA256','source_SHA256','wrapper_SHA256')):q['rows']=oldq.get('rows',{})
    outer[key]=q
    def save(rows):q['rows']=rows;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    q['static']=static(raw,parent,image);save(q['rows']);print('LIVES_UI_STATIC_PASS',H(parent),H(image),flush=True)
    if args.bgm:q['rows']=bgm(parent,image,save,args.rows or range(75))
    else:
        for name in args.names or('MARIO',):
            q['rows'][name]=one(parent,image,name);save(q['rows']);print('LIVES_UI_STAGE',name,q['rows'][name]['seconds'],flush=True)
    q['passed']=True;save(q['rows']);print('LIVES_UI_INTEGRATION_PASS',key,H(image),flush=True)

if __name__=='__main__':main()
