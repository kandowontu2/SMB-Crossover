"""Actual initialized browser publications and bounded private delta queues."""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import component_bgm_delta_queue_1214 as Delta
import qualify_bgm_pictures_1214 as Picture
import qualify_bgm_browser_packets_1214 as Packets
import compose_menu_palette_budget_1214 as Budget

UI=Delta.Base
T,N=Picture.T,Picture.N


def models(raw):
    parent=UI.Shared.compose(UI.Names.compose(raw));before=UI.build(parent);after=Delta.build(parent)
    old,new=Budget.compose(before['image']),Budget.compose(after['image'])
    assert Budget.inverse(new)==after['image']
    assert Delta.inverse(Budget.inverse(new),after['journal'])==parent
    return parent,before,after,old,new


def commands(m):
    n=m[0x4ae];out={};x=0
    while x<n:
        hi,lo,length=m[0x4af+x:0x4b2+x];assert length<64
        out[hi<<8|lo]=bytes(m[0x4b2+x:0x4b2+x+length]);x+=length+3
    assert x==n and m[0x4af+n]==0
    return out


def context(m):
    addresses={*UI.EXTRAS}
    addresses.update(r['variant_pointer']for r in UI.Remote.semantic(m.bundle['raw'])[0]if r['variant_pointer'])
    return tuple((a,m[a])for a in sorted(addresses)),bytes(m[0x73c5:0x73d1]),tuple(map(bytes,m.ram[1:8])),tuple(m.rawtags)


def leaf(old,new,before,built):
    from verify_native_relocation import NesMPU
    old_at,new_at=before['symbols']['ContextCell'],built['symbols']['ContextCell']
    blocks=[bytes(raw[UI.off(99,pc):UI.off(99,pc)+length])for raw,pc,length in((old,old_at,17),(new,new_at,14))]
    assert blocks[0]==bytes.fromhex('488a290f0a0a09c1a88a2910f001c86860')
    assert blocks[1]==bytes.fromhex('488a0ac920291e2a09c0a8c86860')
    cases=0
    inputs={(a,x,0x30|flags)for a in range(256)for x in range(32)for flags in(0,1,64,65)}
    inputs.update((a,x,flags)for a in(0,1,127,128,255)for x in range(32)for flags in range(256))
    memory=[]
    for block in blocks:
        m=[0]*65536;m[0x4000:0x4000+len(block)]=block;memory.append(m)
    for a,x,p in inputs:
        results=[]
        for m in memory:
            c=NesMPU(memory=m,pc=0x4000);c.a,c.x,c.y,c.p,c.sp=a,x,93,p,224;c.stPushWord(0x7aff)
            for _ in range(30):
                if c.pc==0x7b00:break
                c.step()
            else:raise AssertionError('Context leaf bound')
            results.append((c.a,c.x,c.y,c.p,c.sp,bytes(m[0x1df:0x1e1])))
        assert results[0]==results[1],(a,x,p,results)
        assert results[1][2]==0xc1+4*(x&15)+(x>>4)
        cases+=1
    return dict(passed=True,cases=cases,all_A_X_and_CV=True,all_flag_bytes_across_A_NZ_classes=True,
        raw_AXYP_SP_live_stack_exact=True,old_bytes=blocks[0].hex(),new_bytes=blocks[1].hex())


def cached(image,built):
    models,music=UI.Remote.semantic(image);calls=0
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):
            if getattr(self.memory,'delta_cached_watch',False):
                assert not(self.memory.rawtags[1]==0xe3 and self.pc in(built['symbols']['Picture'],built['symbols']['GroupHero'],built['symbols']['RemoteHeroLine'])),'Cached text rebuilt image/name'
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m=Picture.initialized_menu(image,0)
        N.put(m,CrossoverMenuState=8,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1)
        for row,model in enumerate(models):
            for kind in(0,1):
                cues=model['common']+model['native']
                for index in range(len(cues)if kind else 14):
                    for playing in(0,1):
                        N.put(m,SoundTestHero=row,SoundTestKind=kind,SoundTestIndex=index,SoundTestPlaying=playing,VRAM_Buffer1_Offset=0,R5=0xa5)
                        m[0x2ff]=2*row+kind;m[Delta.PENDING]=0;m.delta_cached_watch=True
                        oam=bytes(m[0x200:0x300]);chrmeta=bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef]);maps=tuple(m.rawtags)
                        N.invoke(m,'SoundTestQueue');m.delta_cached_watch=False
                        assert bytes(m[0x200:0x300])==oam and bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef])==chrmeta and tuple(m.rawtags)==maps
                        packet=commands(m);assert m[0x4ae]==31 and set(packet)=={0x2287,0x222c}
                        assert packet[0x2287]==(cues[index][2]if kind else music[1][index])[:18]
                        assert packet[0x222c]==UI.Names.glyphs(('SFX'if kind else'BGM')+(' ON 'if playing else' OFF'))
                        assert N.get(m,'R5')==0xa5 and not m[Delta.PENDING]&128
                        calls+=1
    return dict(passed=True,actual_complete_Queue_cases=calls,all_full_cue_letters_retained=True,
        OAM_CHR_metadata_maps_R5_exact=True,imports_E_independent=True,queue_bytes=31)


def one(raw,old,new,index):
    name=Picture.Audit.ALIAS.get(Picture.Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']),Picture.Audit.text(UI.Huff.Five.semantic(raw)[0][index]['name']))
    identity=Picture.Audit.Portrait.Current.Cadence.Previous.roster(raw)[name]
    class CPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):
            m=self.memory
            if getattr(m,'delta_nmi_watch',False)and bytes(m[self.pc:self.pc+3])==bytes.fromhex('8d0120'):
                m.delta_masks.append(dict(PC=self.pc,value=self.a,cycles_before=self.processorCycles))
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        seed=Picture.initialized_menu(raw,identity['slot'])
        for _ in range(identity['cycle']):T.Q.P.O.UI.key(seed,32)
        UI.Names.Fixture.P.normal_nmi(seed)
        expected=Picture.Audit.Portrait.pixel_summary(seed)
        pair=[];sizes=[];timings=[];audio=[]
        for image,changed in((old,False),(new,True)):
            m=Picture.ISR.clone(seed);m.bundle=dict(m.bundle,raw=image)
            for w,tag in enumerate(tuple(m.rawtags)):m.raw_page(w,tag)
            N.put(m,CrossoverMenuState=8,SoundTestHero=index,SoundTestKind=0,SoundTestIndex=0,SoundTestPlaying=0,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1,VRAM_Buffer1_Offset=0)
            m[0x2ff]=255;before=context(m)
            N.invoke(m,'SoundTestQueue');assert context(m)==before
            first=commands(m);size=m[0x4ae]
            assert first[0x20c8]==UI.Remote.name16(image,index)if index not in UI.Remote.SHARED else first[0x20c8]==UI.Names.glyphs(UI.Remote.SHARED[index]).ljust(16,b'\x24')
            if changed:assert 0x2287 not in first and 0x222c not in first and m[Delta.PENDING]==255
            mark=len(m.writes);m.delta_nmi_watch=True;m.delta_masks=[];UI.Names.Fixture.P.normal_nmi(m);m.delta_nmi_watch=False
            first_audio=tuple((a,v)for a,v in m.writes[mark:]if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015)
            first_masks=list(m.delta_masks)
            # This is the actual no-button public menu update, not a direct
            # synthetic call into the deferred text helper.
            N.put(m,NmiDisable=255,FamilyMainCommit=1)
            oam=bytes(m[0x200:0x2c0]);chrmeta=bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef]);maps=tuple(m.rawtags)
            T.Q.P.O.UI.key(m,0)
            if changed:
                second=commands(m);assert set(second)=={0x2287,0x222c}
                assert second[0x2287]==UI.Remote.music(image)[1][0][:18]
                assert second[0x222c]==UI.Names.glyphs('BGM OFF')
                assert m[0x4ae]==31 and not m[Delta.PENDING]&128
                assert bytes(m[0x200:0x2c0])==oam and bytes(m[0x146:0x153])+bytes(m[0x73e0:0x73ef])==chrmeta and tuple(m.rawtags)==maps
            mark=len(m.writes);m.delta_nmi_watch=True;m.delta_masks=[];UI.Names.Fixture.P.normal_nmi(m);m.delta_nmi_watch=False
            second_audio=tuple((a,v)for a,v in m.writes[mark:]if 0x4000<=a<=0x4017 or 0x5000<=a<=0x5015)
            pair.append(m);sizes.append(size);timings.append(dict(first=first_masks,second=list(m.delta_masks)));audio.append((first_audio,second_audio))
        a,b=pair
        assert a.vram==b.vram,(name,'Complete final VRAM/palette')
        assert a.chr_latches==b.chr_latches and a.rawtags==b.rawtags and a.upper==b.upper
        assert tuple(map(bytes,a.ram))==tuple(map(bytes,b.ram)),(name,'All8 WRAM')
        assert bytes(a[0x200:0x2c0])==bytes(b[0x200:0x2c0]),(name,'All visible-capable OAM parts')
        ranges=((0x0b,0x100),(0x145,0x17b),(0x300,0x4ae),(0x504,0x2000),(0x5c00,0x8000))
        differences=[i for start,end in ranges for i in range(start,end)if list.__getitem__(a,i)!=list.__getitem__(b,i)]
        assert not differences,(name,'All unrelated persistent native state',differences[:24])
        assert audio[0]==audio[1],(name,'Both actual normal-NMI ordered hardware APU/MMC5 requests')
        for m in pair:
            assert all(m[0x200+4*i]==0xf8 for i in range(48,64))
        actual=Picture.Audit.Portrait.pixel_summary(b)
        assert actual['normalized_indexed_pixels_SHA256']==expected['normalized_indexed_pixels_SHA256']
        used={p['attributes']&3 for p in actual['parts']}
        assert all(actual['sprite_palette'][4*p+1:4*p+4]==expected['sprite_palette'][4*p+1:4*p+4]for p in used)
    return dict(passed=True,row=index,name=name,first_queue_sizes=sizes,next_idle_queue=31,palette_name_picture_atomic=True,
        complete_final_PPU_palette_CHR_visible_OAM_8WRAM_maps_exact=True,canonical_pixels_used_colors_exact=True,
        unrelated_persistent_native_state_exact=True,both_normal_NMI_ordered_APU_MMC5_requests_exact=True,
        publication_mask_cycles_without_DMA=timings)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--layout',action='store_true');ap.add_argument('--pure',action='store_true');ap.add_argument('--state',action='store_true');ap.add_argument('rows',nargs='*',type=int);a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();parent,before,built,old,image=models(raw)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());key='BGM_UI_delta_1214';q=outer.get(key,{})
    if q.get('candidate_SHA256')!=UI.H(image):q=dict(rows={})
    q.update(parent_SHA256=UI.H(raw),prerequisite_parent_SHA256=UI.H(parent),candidate_SHA256=UI.H(image),browser_without_Budget_SHA256=UI.H(built['image']),
        source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(Delta.__file__).read_bytes()),base_composer_source_SHA256=UI.H(Path(UI.__file__).read_bytes()),
        palette_budget_source_SHA256=UI.H(Path(Budget.__file__).read_bytes()),metadata=built['metadata'],journal=built['journal'],symbols=built['symbols'],source=built['source'],
        source_only=True,Mesen=False,ROM_files=0,source_qualified=False)
    outer[key]=q
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save()
    if a.layout:
        q['exact_inverse']=True;save();print('DELTA_LAYOUT',UI.H(image),built['metadata']['code_bytes']);return
    if a.pure:
        symbols=Packets.OldProof.Previous.symbols();symbols['SoundTestInput::Count']=0xb500
        with patch.object(Packets.OldProof.Previous,'symbols',lambda:symbols):q['pure']=Packets.pure(raw,image,UI.Remote.read_rows(image))
        q['context_leaf']=leaf(old,image,before,built);q['cached_packets']=cached(image,built)
        save();print('DELTA_PURE',json.dumps(q['pure'],separators=(',',':')));return
    for row in a.rows or range(75):
        if str(row)in q['rows']and(not a.state or q['rows'][str(row)].get('unrelated_persistent_native_state_exact')):continue
        q['rows'][str(row)]=one(raw,old,image,row);save();print('DELTA_ROW',row,q['rows'][str(row)]['first_queue_sizes'],flush=True)
    q['all75_picture_two_phase_passed']=len(q['rows'])==75;save()


if __name__=='__main__':main()
