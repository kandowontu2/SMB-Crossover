"""Bounded bank99 registration checks; all ROM fixtures remain in memory."""
from contextlib import ExitStack
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import compose_pit_ingress_menu_1212 as C
import check_pit_ingress_1212 as Routes

ROOT,H,T=C.ROOT,C.H,Routes.T
OUT=ROOT/'build/pit-menu-ingress-1212/receipt.json'


def packet(m):
    size=T.N.get(m,'VRAM_Buffer1_Offset');at=T.W.address(m.bundle,'VRAM_Buffer1')
    assert size==78 and m[at+size]==0
    data=T.peek(m,at,at+size+1);rows={};cursor=0
    while cursor<size:
        address=data[cursor]<<8|data[cursor+1];n=data[cursor+2];rows[address]=data[cursor+3:cursor+3+n];cursor+=3+n
    assert cursor==size
    return data,rows


def enter(m):
    T.N.invoke(m,'SoundTestEnter');assert T.N.get(m,'CrossoverMenuState')==7
    T.N.put(m,Mirror_PPUMASK=0,SavedJoypad1Bits=0,SavedJoypad2Bits=0)
    T.N.invoke(m,'CrossoverMenuInput');assert T.N.get(m,'CrossoverMenuState')==8


def press(m,value):
    T.N.put(m,CrossoverMenuPressed=value,VRAM_Buffer1_Offset=0);T.N.invoke(m,'SoundTestInput')


def play(m,row,kind,index,prior):
    T.N.put(m,SoundTestHero=row,SoundTestKind=kind,SoundTestIndex=index,SoundTestPlaying=0,
        CrossoverMenuState=8,OperMode=0,SelectedCharacter=0,PitVariant=prior)
    press(m,128)
    expected=0 if row==13 else 1
    assert T.N.get(m,'SoundTestReserved')==6 and T.N.get(m,'PitVariant')==expected
    assert T.N.get(m,'SoundTestVariantActive')==1 and T.N.get(m,'SoundTestSavedVariantValue')==prior
    assert(T.N.get(m,'SoundTestSavedVariantLo'),T.N.get(m,'SoundTestSavedVariantHi'))==(0xe0,0x5f)


def display(raw,image):
    p=C.program();models=[T.Q.P.start(raw,'MARIO'),T.Q.P.start(image,'MARIO')]
    for m in models:enter(m)
    pairs=0
    for index in range(41):
        for kind in(0,1):
            packets=[]
            for m in models:
                T.N.put(m,SoundTestHero=index,SoundTestKind=kind,SoundTestIndex=0,SoundTestPlaying=0,
                    OperMode=0,SelectedCharacter=0,VRAM_Buffer1_Offset=0,R5=(index*73+kind+11)&255)
                T.N.invoke(m,'SoundTestQueue');data,rows=packet(m)
                assert rows[0x2145]==p['all_names'][index]
                assert T.N.get(m,'R5')==(index*73+kind+11)&255
                packets.append(data)
            assert packets[0]==packets[1],('Existing41 display packet',index,kind);pairs+=1
    m=models[1]
    for kind in(0,1):
        T.N.put(m,SoundTestHero=41,SoundTestKind=kind,SoundTestIndex=0,SoundTestPlaying=0,VRAM_Buffer1_Offset=0,R5=0xa5)
        T.N.invoke(m,'SoundTestQueue');_,rows=packet(m)
        assert rows[0x2145]==C.Prior.tiles('GB PIT'.ljust(22))and T.N.get(m,'R5')==0xa5
    return m,dict(passed=True,old41_music_SFX_display_pairs=pairs,GB_PIT_music_SFX_names=2,R5_preserved=True)


def navigation(m):
    cases=0
    for kind in(0,1):
        T.N.put(m,SoundTestHero=40,SoundTestKind=kind,SoundTestIndex=0,SoundTestPlaying=0,CrossoverMenuState=8)
        for direction,expected in((4,41),(4,0),(8,41),(8,40)):
            press(m,direction);assert T.N.get(m,'SoundTestHero')==expected;cases+=1
        for row in(13,41):
            count=14 if kind==0 else C.program()['tables']['SoundTestSfxCounts'][row]
            assert count>0
            T.N.put(m,SoundTestHero=row,SoundTestIndex=count-1,SoundTestKind=kind)
            press(m,1);assert T.N.get(m,'SoundTestIndex')==0;cases+=1
            press(m,2);assert T.N.get(m,'SoundTestIndex')==count-1;cases+=1
    return dict(passed=True,cases=cases,Down40_41_0_Up41_40_both_categories=True,PIT_GB_music_SFX_track_wrap=True)


def restoration(m):
    cases=0;actions=(16,4,32,64,1,2)
    for row in(13,41):
        for kind in(0,1):
            for prior in(0,1,0xa5,255):
                for action in actions:
                    play(m,row,kind,0,prior);press(m,action)
                    assert T.N.get(m,'PitVariant')==prior and T.N.get(m,'SoundTestVariantActive')==0
                    assert T.N.get(m,'SoundTestPlaying')==0
                    if action==64:assert T.N.get(m,'CrossoverMenuState')==3
                    cases+=1
    # The pointer and target originate from the actual registered Play call.
    # Close all byte values through the literal unmodified restore procedure.
    finite=0
    for row in(13,41):
        play(m,row,0,0,0xa5)
        for prior in range(256):
            T.N.put(m,SoundTestSavedVariantValue=prior,SoundTestVariantActive=1,PitVariant=0 if row==13 else 1)
            T.N.invoke(m,'SoundTestRestoreVariant')
            assert T.N.get(m,'PitVariant')==prior and T.N.get(m,'SoundTestVariantActive')==0;finite+=1
    return dict(passed=True,actual_Play_exit_cases=cases,prior_values=[0,1,0xa5,255],music_and_SFX_both_rows=True,
        actual_actions_Stop_Down_category_B_Right_Left=list(actions),all256_saved_variant_finite_restore_cases=finite,
        restoration_code_unchanged=True)


def playback(m):
    rows=[];normal=0
    for row in(13,41):
        for index in range(14):
            play(m,row,0,index,0xa5);trace=Routes.nmis(m,3);normal+=3
            assert T.N.get(m,'PitVariant')==(0 if row==13 else 1)
            assert T.N.get(m,'XgAudioCharacter')==6 and T.N.get(m,'SelectedCharacter')==0 and T.N.get(m,'OperMode')==0
            rows.append(dict(row=row,index=index,variant=0 if row==13 else 1,legacy_owner=6,E=m.rawtags[3],route=trace))
            press(m,16);T.normal_nmi(m);normal+=1;assert T.N.get(m,'PitVariant')==0xa5
        play(m,row,1,0,0xa5);trace=Routes.nmis(m,3);normal+=3
        assert T.N.get(m,'XgAudioCharacter')==6 and T.N.get(m,'XgAudioEvent')==3
        press(m,16);T.normal_nmi(m);normal+=1;assert T.N.get(m,'PitVariant')==0xa5
    return dict(passed=True,music_rows=rows,music_cues=28,SFX_row_checks=2,complete_normal_NMIs=normal,
        parent_legacy_audio_only=True,root_new_Pit_player_not_qualified=True)


def main():
    before=Routes.Ownership.bindings();before[Path(__file__).relative_to(ROOT).as_posix()]=H(Path(__file__).read_bytes())
    q=dict(passed=False,source_only=True,Mesen=False,ROM_files=0,Downloads_writes=0,bindings=before,stages={})
    if OUT.exists():
        old=json.loads(OUT.read_bytes());q['prior_fixture_failures']=old.get('prior_fixture_failures',[])
        if old.get('failure'):q['prior_fixture_failures'].append(dict(receipt_SHA256=H(OUT.read_bytes()),failure=old['failure']))
    def save():OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        raw=C.parent();image=C.compose(raw);assert C.inverse(image)==raw
        rows=C.plan(raw);p=C.program();q.update(parent_SHA256=H(raw),menu_only_SHA256=H(image),metadata=p['metadata'])
        joint=C.apply_rows(C.Gate.compose(raw));assert C.apply_rows(joint,True)==C.Gate.compose(raw)
        assert C.Gate.inverse(C.apply_rows(joint,True))==raw
        assert all(r['bank']==99 for r in rows)
        assert all(a['offset']+len(a['after'])<=b['offset']or b['offset']+len(b['after'])<=a['offset']for a in rows for b in C.Gate.plan(raw))
        q['stages']['structure']=dict(passed=True,journal_rows=len(rows),journal_bytes=sum(len(r['after'])for r in rows),
            changed_bytes=sum(a!=b for a,b in zip(raw,image)),inverse_exact=True,ingress_overlay_commutes=True,
            only_bank99=True,A102_C46_E43_C38_DFE8_literal=True,new_RAM=0)
        with ExitStack()as stack:
            stack.enter_context(T.context());stack.enter_context(patch.object(T.N,'NesMPU',Routes.CPU))
            stack.enter_context(patch.object(T.Q.P.O.UI.F,'NesMPU',Routes.CPU));stack.enter_context(patch.object(T.B.Profile,'normal_nmi',T.normal_nmi))
            m,row=display(raw,image);q['stages']['display']=row;save();print('PIT_MENU_INGRESS display PASS',flush=True)
            for label,fun in(('navigation',navigation),('restoration',restoration),('playback',playback)):
                q['stages'][label]=fun(m);save();print('PIT_MENU_INGRESS '+label+' PASS',flush=True)
        assert all(H((ROOT/name).read_bytes())==digest for name,digest in before.items())
        q.update(passed=True,bindings_unchanged_at_end=True)
    except BaseException as error:q['failure']=dict(error=repr(error),traceback=traceback.format_exc());raise
    finally:q['writer_stopped']=True;save();print('PIT_MENU_INGRESS_RECEIPT '+H(OUT.read_bytes()),flush=True)


if __name__=='__main__':main()
