"""All cached browser packets plus actual pure Count/raw-ID consumers.

--emit-only prints one compact receipt without writing the shared aggregate,
so this read-only result producer may accompany the separate picture pass.
"""
from pathlib import Path
from unittest.mock import patch
import argparse,json
import component_bgm_pictures_1214 as UI
import check_music_menu_packed_1213 as OldProof

T,N=UI.Names.Fixture.T,UI.Names.Fixture.N
CPU=OldProof.CPU


def pure(raw,image,models):
    s=OldProof.Previous.symbols();counts=rawcases=pointers=0
    raw_target=None
    for i,model in enumerate(models):
        for kind in(0,1):
            pair=[]
            for data in(raw,image):
                m=CPU.fresh(data,s,i,kind,0);c=CPU.invoke(m,s,'SoundTestInput::Count');pair.append((m,c))
            CPU.equal_cpu(*[pair[0][0],pair[1][0],pair[0][1],pair[1][1]])
            assert pair[0][1].x==(14 if not kind else len(model['common']+model['native']));counts+=1
        at=UI.off(99,0xa1f2);assert image[at]==0x20;raw_target=int.from_bytes(image[at+1:at+3],'little')
        for bits in range(64):
            flags=0x30|(bits&15)|((bits&0x30)<<2);m=CPU.fresh(image,s,i,0,0)
            m[0x1fe]=255;m[0x1ff]=0x7e;c=CPU.MPU(memory=m,pc=raw_target);c.sp=0xfd;c.x=i;c.y=109;c.a=83;c.p=flags
            for _ in range(8):
                if c.pc==0x7f00:break
                c.step()
            assert(c.a,c.x,c.y,c.sp)==(model['raw_id'],i,109,255)
            expected=(flags&~0x82)|(model['raw_id']&128)|(2 if model['raw_id']==0 else 0)
            assert c.p==expected,(i,bits,c.p,expected);rawcases+=1
        for j,cue in enumerate(model['common']+model['native']):
            m=CPU.fresh(image,s,i,1,j);CPU.invoke(m,s,'SoundTestEffectPointer');pc=m[3]|m[4]<<8
            assert(m[pc]&15,m[pc+1])==cue[:2];pointers+=1
    return dict(passed=True,Count_pairs=counts,raw_ID_leaf_cases=rawcases,all64_flag_combinations=True,cue_pointer_cases=pointers,raw_XY_CV_exact=True)


def cached(image,built,models,music):
    seen=set();calls=0
    class AuditCPU(UI.Names.Fixture.CurrentAuditCPU):
        def step(self):
            m=self.memory
            if getattr(m,'packet_watch',False):
                if m.rawtags[1]==0xe3 and self.pc==built['symbols']['Picture']:raise AssertionError('Cached text path rebuilt picture')
                if self.pc==0xa444 and m.rawtags[1]==0xe3 and m[5]==16 and m[6]==0x20 and m[7]==0xc8:
                    assert(m.rawtags[2]&127)in built['metadata']['remote_banks'];seen.add(m.rawtags[2]&127)
            return super().step()
    with T.context(),patch.object(T.W,'ControllerBus',UI.Names.Fixture.P.Bus64),patch.object(N,'Bus',UI.Names.Fixture.P.Bus64),patch.object(N,'NesMPU',AuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',AuditCPU),patch.object(T.B.Profile,'normal_nmi',UI.Names.Fixture.P.normal_nmi):
        m=T.Q.P.O.UI.seed(dict(T.W.Symbols.bundle(),raw=image),0)
        N.put(m,CrossoverMenuState=8,SoundTestCommand=0,NmiDisable=255,FamilyMainCommit=1)
        for row,model in enumerate(models):
            for kind in(0,1):
                cues=model['common']+model['native'];count=len(cues)if kind else 14
                for index in range(count):
                    for playing in(0,1):
                        N.put(m,SoundTestHero=row,SoundTestKind=kind,SoundTestIndex=index,SoundTestPlaying=playing,VRAM_Buffer1_Offset=0,R5=0xa5)
                        m[0x2ff]=row;m.packet_watch=True
                        oam=bytes(m[0x200:0x300]);chrmeta=bytes(m[0x146:0x152])+bytes(m[0x73e0:0x73ef]);maps=tuple(m.rawtags)
                        N.invoke(m,'SoundTestQueue');m.packet_watch=False
                        assert tuple(m.rawtags)==maps and bytes(m[0x200:0x300])==oam
                        assert bytes(m[0x146:0x152])+bytes(m[0x73e0:0x73ef])==chrmeta
                        assert m[0x4ae]==50 and m[0x4af+50]==0
                        commands={};at=0
                        while at<50:
                            hi,lo,n=m[0x4af+at:0x4b2+at];commands[hi<<8|lo]=bytes(m[0x4b2+at:0x4b2+at+n]);at+=n+3
                        name=UI.Names.glyphs(UI.Remote.SHARED[row]).ljust(16,b'\x24')if not kind and row in UI.Remote.SHARED else UI.Remote.name16(image,row)
                        assert commands[0x20c8]==name
                        assert commands[0x2287]==(cues[index][2]if kind else music[1][index])[:18]
                        status=('SFX'if kind else'BGM')+(' ON 'if playing else' OFF')
                        assert commands[0x222c]==UI.Names.glyphs(status)and N.get(m,'R5')==0xa5
                        calls+=1
    assert seen==set(built['metadata']['remote_banks'])
    return dict(passed=True,actual_complete_Queue_cases=calls,all_declared_remote_banks=sorted(seen),C_data_window_restored_for_all_copies=True,
        cache_hit_OAM_CHR_metadata_maps_exact=True,all_full_cue_letters_retained=True,queue_bytes_including_terminator=51)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path);ap.add_argument('--emit-only',action='store_true');ap.add_argument('--budget',action='store_true');a=ap.parse_args()
    raw=UI.Prior.ROM.read_bytes();parent=UI.Shared.compose(UI.Names.compose(raw));built=UI.build(parent);image=built['image'];budget_source=None
    if a.budget:
        import compose_menu_palette_budget_1214 as Budget
        image=Budget.compose(image);budget_source=UI.H(Path(Budget.__file__).read_bytes())
    models,music=UI.Remote.semantic(image)
    result=dict(passed=True,source_only=True,Mesen=False,ROM_files=0,parent_SHA256=UI.H(raw),candidate_SHA256=UI.H(image),
        source_SHA256=UI.H(Path(__file__).read_bytes()),composer_source_SHA256=UI.H(Path(UI.__file__).read_bytes()),palette_budget_source_SHA256=budget_source,
        pure=pure(raw,image,models),cached=cached(image,built,models,music))
    if not a.emit_only:
        assert a.output is not None;path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['BGM_UI_all_packets_1214']=result
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('BGM_ALL_PACKETS '+json.dumps(result,separators=(',',':')),flush=True)


if __name__=='__main__':main()
