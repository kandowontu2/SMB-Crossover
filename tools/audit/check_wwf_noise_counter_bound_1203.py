"""Bound the admitted WWF shared-noise continuation; no ROM or result writer.

This proves the driver invariant after completed initialization/owner acquisition.
It does not admit arbitrary counter corruption or a partially executed RAM reset.
"""
from hashlib import sha256
import json
from pathlib import Path
import profile_current_cpu_pages_1130 as P

ROOT=Path(__file__).resolve().parents[2]
H=lambda data:sha256(data).hexdigest()


def qualify(raw):
    raw=bytes(raw)
    bank=raw[16+29*8192:16+30*8192]
    at=lambda pc:pc&8191
    assert bank[at(0xa37e):at(0xa38e)]==bytes.fromhex('a9408ddc07addc074aa8a20fb98ea3d0')
    table=bank[at(0xa38e):at(0xa38e)+33]
    assert len(table)==33 and all(table)
    sfx=(ROOT/'build/generated/guest-audio/shared-sfx.inc').read_text()
    body=sfx[sfx.index('PlayBrickShatter:'):sfx.index('BowserFlameEnvData:')]
    assert body.count('sta Noise_SfxLenCounter')==2
    assert body.count('dec Noise_SfxLenCounter')==1
    assert body.count('lda #$20')==body.count('lda #$40')==1
    assert 'lda #$00\n        sta NoiseSoundBuffer' in body
    audio=(ROOT/'src/guest_audio.s').read_text()
    acquire=audio[audio.index('.proc GuestAudioBegin'):audio.index('.proc GuestAudioFinish')]
    assert 'cmp GuestAudioCharacter\n  beq Queues' in acquire
    assert 'lda #0\n  jsr MegaManRushLandCharacterReset' in acquire
    assert 'sta NoiseSoundBuffer' in acquire
    rush=(ROOT/'src/megaman_rush_land.s').read_text()
    leaf=rush.split('.proc MegaManRushLandCharacterReset',1)[1].split('.endproc',1)[0]
    assert [line.split(';')[0].strip().split()[0]for line in leaf.splitlines()
        if line.split(';')[0].strip()]==['sta','sta','sta','sta','rts']
    owner=(ROOT/'src/cv3_dmc_owner.inc').read_text()
    assert 'Done:pla\n plp\n rts' in owner
    complete=(ROOT/'src/cv3_dmc_complete.s').read_text()
    assert 'Owned:lda #0\n jsr Cv3DmcOwnerWrite\n plp\n rts' in complete
    game=(ROOT/'src/game.s').read_text()
    assert 'ldy #<WorldSelectNumber' in game and 'ldy #<SecondaryMsgCounter' in game
    symbols=P.W.Symbols.bundle()
    addresses={n:P.W.address(symbols,n)for n in
        ('WorldSelectNumber','SecondaryMsgCounter','Noise_SfxLenCounter','NoiseSoundBuffer')}
    assert addresses['Noise_SfxLenCounter']==0x7dc and addresses['NoiseSoundBuffer']==0x159
    assert all((addresses[n]&255)<0xdc for n in('WorldSelectNumber','SecondaryMsgCounter'))
    cases=0;bowser=0;indexes=set()
    # A continuation is admitted only while its low two buffer bits are active.
    # Inactive buffers may carry any stale counter byte from a different owner.
    for counter in range(256):
        for buffer in range(256):
            if buffer&3 and not 1<=counter<=64:
                continue
            for queue in range(256):
                c,b=counter,buffer
                if queue:
                    b=queue
                    if queue&1:c=32
                    elif queue&2:c=64
                if b&3:
                    assert 1<=c<=64
                    if not b&1:
                        y=c>>1
                        assert 0<=y<=32 and table[y]!=0
                        indexes.add(y);bowser+=1
                    c-=1
                    if c==0:b=0
                assert not b&3 or 1<=c<=64
                cases+=1
    assert indexes==set(range(33))
    inputs=('build/generated/guest-audio/shared-sfx.inc','src/guest_audio.s',
        'src/megaman_rush_land.s','src/cv3_dmc_owner.inc','src/cv3_dmc_complete.s',
        'src/game.s','src/reset.s',P.__file__,__file__)
    return dict(passed=True,source_CPU_only=True,Mesen=False,cases=cases,
        Bowser_reads=bowser,actual_9D_A38E_index_domain=[0,32],
        all33_immutable_values_nonzero=True,table_SHA256=H(table),
        bank9D_SHA256=H(bank),
        reset_addresses=addresses,
        gameplay_resets_do_not_clear_counter=True,
        invariant='At a shared-noise handler boundary, buffer&3 implies counter1..64. Any byte queue preserves this invariant; final DEC clears buffer before return.',
        owner_transition='GuestAudioBegin clears buffer before a new owner can continue. Stale inactive counter is unrestricted; a new low-bit cue resets it before use.',
        scope='Admitted selected29 completed-world Main/audio scope after initialization. Excludes arbitrary corrupt RAM and partial InitializeMemory interruptions. The 2j wind C0 counter is not asserted to fit this domain.',
        bindings={str(Path(p).resolve().relative_to(ROOT)).replace('\\','/'):H(Path(p).read_bytes())for p in inputs},
        outputs=0,ROM_copies=0)


if __name__=='__main__':
    raw=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    print(json.dumps(qualify(raw),separators=(',',':')),flush=True)
