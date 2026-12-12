"""Share one music-owner check between the NMI and Audio Test."""
from functools import lru_cache
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json
import compose_parodius_music_1212 as Prior
from verify_native_relocation import NesMPU

H,ROOT,ROM,off,PARENT,one=Prior.H,Prior.ROOT,Prior.ROM,Prior.off,Prior.PARENT,Prior.one
NAMES,ROLES,Core,TRACKS=Prior.NAMES,Prior.ROLES,Prior.Core,Prior.TRACKS
BASE='0d43b6832817eab9f9a6321493b04eaa7312436a29ec077eac97767c95b6e973'
OUT=ROOT/'build/pa-fast-1212/receipt.json'


@lru_cache(None)
def program():
    p=Prior.program()
    a=p['sources']['a']
    # The menu already resolves every raw family and variant. Both callers
    # have compared the appropriate raw ID before entering this block.
    a=one(a,'''lda RgAudioCharacter
cmp SelectedCharacter
bne JNotOwner
jsr JType
bcc JNotOwner
cmp XgAudioCharacter
bne JNotOwner
jmp JPaVariantOwner''','''lda SelectedCharacter
cmp RgAudioCharacter
bne JNotOwner
jmp JOwnerFamily''')
    a=one(a,'lda SoundTestReserved\ncmp RgAudioCharacter\nbne JNotOwner\ncmp #13',
          'lda SoundTestReserved\ncmp RgAudioCharacter\nbne JNotOwner\nJOwnerFamily:\ncmp #13')
    # A successful CMP already sets carry. Only Parodius needs a selection
    # match. Move that comparison into the raw18 branch.
    a=one(a,'JMenuTag:\ncmp XgAudioCharacter\nbne JNotOwner\njmp JPaVariantOwner',
             'JMenuTag:\ncmp XgAudioCharacter\nbne JNotOwner\nrts')
    a=one(a,'cmp #4\nbcs JPaMenuReject\nlda #$f0',
             'cmp #4\nbcs JPaMenuReject\ncmp XgAudioSelection\nbne JPaMenuReject\nlda #$f0')
    start=a.index('JPaVariantOwner:')
    end=a.index('JPaMenuOther:',start)
    a=a[:start]+a[end:]
    # The role is known whenever a valid single area bit is queued. Avoid
    # borrowing the legacy decoder's parameter on a rejected multibit request.
    a=one(a,'cmp #$20\nbcs JPaFallback\ntax\ndex\nstx JParam\nand JParam\nbne JPaFallback',
          'cmp #$20\nbcs JPaFallback\nsec\nsbc #1\nand AreaMusicQueue\nbne JPaFallback')
    # No write or stack push for the common case.
    a=one(a,'cmp #18\nbne JPaReady\nlda VvVariant\ncmp XgAudioSelection\nbne JAcquire\nJPaReady:\njmp JReady',
          'cmp #18\nbne JReady\nlda VvVariant\ncmp XgAudioSelection\nbeq JReady')
    old=p['symbols']
    asm=Prior.Joint.Kirby.V1.assemble(Prior.Joint.declarations(old)+a,Prior.SLOTS)
    s=dict(old)
    s.update(asm['symbols'])
    for name in ('JEntry','JPre','JUniversal','JStatus','JPaPre'):
        assert s[name]==old[name]
    return dict(p,a=asm,symbols=s,sources=dict(p['sources'],a=a))


@lru_cache(None)
def overlay():
    p=program()
    out=[]
    for name,code in p['a']['images'].items():
        pc=Prior.SLOTS[name][0]
        old=Prior.program()['a']['images'][name]
        assert len(code)<=len(old),(name,len(code),len(old))
        if old!=code:
            out.append(dict(bank=102,PC=pc,role=name,offset=off(102,pc),before=bytes(old),
                            after=bytes(code)+b'\xea'*(len(old)-len(code))))
    return tuple(out)


def compose(raw):
    b=Prior.compose(raw)
    assert H(b)==BASE
    return Prior.apply(b,overlay())


def inverse(image):
    b=Prior.apply(image,overlay(),True)
    assert H(b)==BASE
    return Prior.inverse(b)


def parent():
    raw=ROM.read_bytes()
    return raw if H(raw)==PARENT else inverse(raw)


def checks(raw,image):
    p,q=Prior.program(),program()
    s=p['symbols']
    def fixture(b):
        m=bytearray(65536)
        i=off(102,0xa000)
        m[0xa000:0xc000]=b[i:i+8192]
        return NesMPU(memory=m)
    def run(c,pc):
        c.pc=pc;c.sp=0xea;c.p=0x24;c.a=53;c.x=31;c.y=22;c.processorCycles=0
        c.stPushWord(0x5aff)
        for _ in range(80):
            if c.pc==0x5b00:break
            assert c.memory[c.pc]
            c.step()
        assert c.pc==0x5b00 and c.sp==0xea and c.x==31 and c.y==22
        return c.p&1,c.processorCycles
    prev,new=fixture(raw),fixture(image)
    cases=0
    changes=Counter()
    for name in ('JIsOwner','JMenuOwner'):
        for hero in range(256):
            for tag in (0,6,0xf0,0xf2,0xf3,0xf4,0xf5,255):
                for alt in (0,1,2,3,4,8,255) if hero in (12,18,27) else (0,):
                    for match in (0,1,2,3) if hero==18 else (0,):
                        for state in ('ok','different','inactive','sfx','stopped'):
                            values=dict(SelectedCharacter=hero,SoundTestReserved=hero,
                            RgAudioCharacter=(hero+int(state=='different'))%256,XgAudioCharacter=tag,
                            DarkwingVariant=alt,VvVariant=alt,FmAlts=alt,XgAudioSelection=match,
                            OperMode=int(state!='inactive'),CrossoverMenuState=0 if state=='inactive' else 8,
                            SoundTestKind=int(state=='sfx'),SoundTestPlaying=int(state!='stopped'))
                            for k,v in values.items():prev.memory[s[k]]=new.memory[s[k]]=v
                            a,c=run(prev,s[name])
                            b,d=run(new,q['symbols'][name])
                            assert a==b,(name,hero,tag,alt,match,state,a,b)
                            if a and state=='ok':changes[name,hero,c-d]+=1
                            cases+=1
    return dict(checked=cases,matched=True,cycles_saved_per_valid_call=[dict(owner=name,hero=hero,saved=delta,tests=n)
            for (name,hero,delta),n in sorted(changes.items())])


if __name__=='__main__':
    raw=parent()
    image=compose(raw)
    assert inverse(image)==raw
    q=checks(Prior.compose(raw),image)
    q.update(passed=True,ROM_SHA256=H(image),compared=BASE,source_SHA256=H(Path(__file__).read_bytes()))
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print(q['ROM_SHA256'],q['checked'],q['cycles_saved_per_valid_call'][:7])
