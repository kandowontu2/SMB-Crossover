"""Focused funded-entry, ownership and transition gates; no ROM/emulator.

Accumulates into the Chip host's one aggregate after its lifecycle stage.
The old codec/Parodius receipts retain their original execution scopes.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import traceback
from unittest.mock import patch

import check_shared_chip_host_1211 as Host

C,T,ROOT=Host.C,Host.T,Host.ROOT


def static(raw,image):
    qualified=ROOT/'docs/qa/music-current-qualified-1211.json'
    assert C.H(qualified.read_bytes())=='3c9c43e7d3f2b820752906ac086e47e6f666a0df02d526960356d729ebf15e1a'
    authority=json.loads(qualified.read_bytes())
    assert authority['passed'] and authority['candidate_SHA256']==C.PARENT
    bindings=dict(authority['bindings'])
    for name,digest in bindings.items():
        p=Path(name);p=p if p.is_absolute() else ROOT/p
        assert C.H(p.read_bytes())==digest,('Changed current source authority',name)
    space=ROOT/'docs/qa/chip-music-shared-space-1204.json'
    q=json.loads(space.read_bytes())
    assert C.H(space.read_bytes())==C.Old.Current.Music.PROOF_SHA
    reservations=[(r['bank'],r['PC'],r['PC']+len(r['after'])) for r in C.plan()
                  if r['role'].startswith(('Chip entry','Chip host'))]
    for _,a,z in reservations:assert a<z
    # Every relocated source stream has a concrete registered boundary.
    for record in q['layout']['all66_proposed_records']:
        a,z=record['file_half_open']
        for row in C.plan():
            if row['role'].startswith(('Chip entry','Chip host')):
                assert z<=row['offset'] or row['offset']+len(row['after'])<=a
    # All decoder instructions/tables retain exact bytes, except the first
    # family call and the three already-retired tails. No E9/representation
    # adjustment or decoder layout reflow is imported.
    changed=set()
    for row in C.plan():changed.update(range(row['offset'],row['offset']+len(row['after'])))
    assert all(a==b or i in changed for i,(a,b) in enumerate(zip(raw,image)))
    for a,z in ((0xc000,0xc854),(0xcbc4,0xcbdf)):
        assert raw[C.off(38,a):C.off(38,z)]==image[C.off(38,a):C.off(38,z)]
    assert raw[C.off(38,0xcbe2):C.off(38,0xc000)+8192]==image[C.off(38,0xcbe2):C.off(38,0xc000)+8192]
    assert raw[C.off(115,0xa195):C.off(115,0xa000)+8192]==image[C.off(115,0xa195):C.off(115,0xa000)+8192]
    s=C.program()['symbols'];b=T.W.Symbols.bundle()
    assert {n:T.W.address(b,n) for n in ('XgLzHistory','XgLzPosition','XgLzCopy','XgLzDistance')}=={
        'XgLzHistory':0x7400,'XgLzPosition':0xe3,'XgLzCopy':0xe5,'XgLzDistance':0xe7}
    ownerpath=ROOT/'docs/qa/parodius-owner-tag-source-1204.json'
    owner=json.loads(ownerpath.read_bytes());assert owner['passed']
    oldtags=owner['native_domain']['stages']['direct_values_readers']['old_tag_superset']
    assert 0xf1 not in oldtags and 0xf1!=0xf0
    # The older proof establishes the native full-byte tag domain and RAM0
    # alias closure. The delivered Parodius implementation adds only F0;
    # current music compaction preserves owner code/representation.
    tagdomain=sorted(set(oldtags+[0xf0]))
    code=C.program()['source']
    assert 'lda XgAudioCharacter\n cmp #$f1\n bne Ch24Acquire\n lda RgAudioCharacter\n cmp #14' in code
    assert code.index('sta XgAudioCharacter')<code.index('Ch24Clear:')<code.index('Ch24Ready:')
    assert 'sta $7400,x\n inx\n cpx #$aa' in code
    assert 'lda $e3,x\n pha\n lda $74a4,x\n sta $e3,x' in code
    assert 'lda $e3,x\n sta $74a4,x\n pla\n sta $e3,x' in code
    # Source consumers serialize history: ordinary expanded/Parodius/Mac/
    # Mike/Gradius drivers are selected instead of this new first-call route.
    # Roster-native drivers use separate RgAudioRam; their changed secondary
    # tag forces fresh acquisition. Old stale F1 alone never authorizes it.
    for name in ('src/expanded_audio.s','src/gradius_audio.s','src/mac_native_music.s',
                 'src/mike_native_music.s','src/roster_audio.s','src/characters.s',
                 'src/guest_audio.s','src/sound_test.s','src/roster.s'):
        bindings[name]=C.H((ROOT/name).read_bytes())
    for p in (qualified,space,ownerpath,Path(C.__file__),Path(C.Old.__file__),Path(Host.__file__),Path(__file__)):
        bindings[p.relative_to(ROOT).as_posix()]=C.H(p.read_bytes())
    return dict(passed=True,source_API_ownership_lemma=True,bindings=bindings,
        inherited_old_valid_tag_domain=tagdomain,new_exclusive_tag=0xf1,
        work_half_open=[0x7400,0x74a4],private_pointer_image_half_open=[0x74a4,0x74aa],
        borrowed_ZP_half_open=[0xe3,0xe9],history_existing_allocation_half_open=[0x7400,0x7c00],
        owner_field=0x6f37,secondary_owner_field=s['RgAudioCharacter'],secondary_owner=14,
        RAM0_aliases=[0x6f37,0x8f37,0xaf37,0xcf37],no_new_RAM=True,
        initialized_owner_change_restarts_before_history_read=True,
        known_owners={'compressed':'0..14','Parodius':'F0','Chip':'F1','Mike':'FB','Mac':'FC','Gradius':'FE'},
        entry_lifetime='First C38 family call alone redirects selected14 and discards its one inner JSR return, matching existing Mike tail-return convention. Remaining two family calls are not reached by Chip. Non14 reaches retained CMP16; Mike uses retained BD79 after the new relay.',
        history_lifetime='Audio-consumer-exclusive initialized domain. Exactly one selected engine writes history per AudioUpdate; every foreign history writer changes full tag before state use. Native roster writers change Rg owner; reacquisition checks both tags. Cold/SoundTest reset FF prevents stale-state adoption.',
        concurrency='Inherited nonnested AudioUpdate admission; IRQ uses no audio history/ZP/owner. Root owns concrete changed-cut vectors. No nested NMI-overrun or forged raw-bank/pointer contract.',
        scope='Exact current music bridge plus source-funded host, registered valid source music/roster/mapper APIs. Prior stream/ISR/native evidence is bound, not relabelled as this candidate execution.')


def finite(raw,image):
    hist=Counter();cases=0; mike=0
    for status in range(256):
        for selected in range(43):
            if selected==14:continue
            pair=[]
            for code in (raw,image):
                m=T.FlatBus(code)
                for bank,pc in ((38,0xc000),(115,0xa000)):
                    list.__setitem__(m,slice(pc,pc+8192),code[C.off(bank,pc):C.off(bank,pc)+8192])
                m.rawtags[1]=0xf3;m.rawtags[2]=0xa6
                m[0x6002]=selected;m[0x5fe9]=selected&1
                c=T.Strict.Strict(memory=m,pc=0xc854)
                c.a,c.x,c.y,c.p,c.sp=0x59,37,91,status,224
                if selected==16:
                    c.stPushWord(0x5aff);stop=(0xbd7b,222)
                else:stop=(0xc857,224)
                T.execute(c,stop,bound=100)
                pair.append(c)
            a,z=pair
            assert T.regs(a)==T.regs(z),('Funded family exact AXYP/SP/PC',status,selected,T.regs(a),T.regs(z))
            assert T.peek(a.memory,0,0x8000)==T.peek(z.memory,0,0x8000)
            hist[z.processorCycles-a.processorCycles]+=1;cases+=1;mike+=selected==16
    assert cases==42*256 and hist=={10:41*256,22:256}
    return dict(passed=True,cases=cases,all256P=True,selected_values='0..42 except new Chip14',
        all_native_RAM_AXYP_SP_and_complete_live_stack_exact=True,
        paired_Mike_after_its_retained_two_PLAs=mike,additional_cycle_histogram=dict(hist))


def transitions(image):
    r=Host.Recorder();Host.CPU.recorder=r
    m=T.Q.P.start(image,'CHIP');rows=[]
    for label,selected,variant in (('Bill',3,0),('Link',4,0),('Simon',5,0),('Pit',6,0),
          ('Kirby',13,0),('Mac',15,0),('Mike',16,0),('Gradius',18,0),('Parodius',18,3)):
        # SoundTestAudioTick temporarily publishes the selected audio family.
        # These are declared soundtrack APIs, not played character changes.
        T.N.put(m,SelectedCharacter=selected,VvVariant=variant,AreaMusicQueue=1,EventMusicQueue=0)
        T.normal_nmi(m);foreign=Host.snapshot(m,r)
        acquired=r.acquires
        T.N.put(m,SelectedCharacter=14,AreaMusicQueue=1,EventMusicQueue=0)
        T.normal_nmi(m)
        assert r.acquires==acquired+1 and r.starts[-1]==2
        assert T.N.get(m,'XgAudioCharacter')==0xf1 and T.N.get(m,'RgAudioCharacter')==14
        assert m.rawtags[3]==0xff,('Foreign E owner released for Chip',label,m.rawtags)
        rows.append(dict(from_owner=label,foreign=foreign,Chip=Host.snapshot(m,r)))
    return dict(passed=True,declared_audio_consumer_selected_family_APIs=True,
        real_normal_NMI_all33_SMC_AXYP_SP_preservation=True,rows=rows,source=r.result())


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,default=Host.OUT)
    args=ap.parse_args();q=json.loads(args.output.read_bytes())
    assert q['passed'] and set(q['stages'])=={'CHIP','DALE'} and all(q['stages'][n]['phases'] for n in q['stages'])
    # Only the post-run literal candidate digest was added to the composer;
    # all executed bytes are independently reconstructed and still exact.
    q['composer_candidate_pin_added_after_lifecycle_execution']=C.H(Path(C.__file__).read_bytes())
    raw=C.Old.parent();image=C.compose(raw);assert C.H(image)==q['construction']['candidate_SHA256']
    q['passed']=False
    def save():args.output.write_text(json.dumps(q,separators=(',',':'))+'\n')
    try:
        q['ownership']=static(raw,image);save();print('CHIP_OWNERSHIP_PASS',flush=True)
        q['funded_entry']=finite(raw,image);save();print('CHIP_FUNDED_ENTRY '+json.dumps(q['funded_entry']),flush=True)
        with T.context(),patch.object(T.N,'NesMPU',Host.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',Host.CPU),\
             patch.object(T.B.Profile,'normal_nmi',T.normal_nmi):
            q['owner_transitions']=transitions(image)
        q['source_host_qualified']=True;q['passed']=True
        q['remaining']=['Root changed-cut IRQ vectors and native Mesen qualification/delivery.']
    except Exception as error:
        q['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        if Host.CPU.recorder:q['failure']['recent']=list(Host.CPU.recorder.recent)
        save();raise
    save();print('CHIP_HOST_GATES_DONE '+C.H(args.output.read_bytes()),flush=True)


if __name__=='__main__':main()
