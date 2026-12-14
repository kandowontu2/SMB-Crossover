"""Install only the byte-identical qualified eight-score candidate."""
from music_eight_1214 import *
from nightly_patch_guard_v1 import check

BASE=ROOT/'chr/characters'
CHR=1048592


def inverse(image,q):
    assert S.H(image)==q['installed']
    data=bytearray(image)
    for p,name,start in q['art']:
        a=CHR+1024*p
        data[a:a+1024]=(BASE/name).read_bytes()[start:start+1024]
    for start,n in q['zero']:
        data[start:start+n]=bytes(n)
    for start,value in q['undo']:
        data[start:start+len(value)//2]=bytes.fromhex(value)
    assert S.H(data)==q['parent']
    return bytes(data)


def journal(raw,image):
    files=[(p.name,p.read_bytes()) for p in sorted(BASE.glob('*.chr'))]
    q=dict(installed=S.H(image),parent=S.H(raw),art=[],zero=[],undo=[])
    diff=[]
    for p in range(1024):
        a=CHR+1024*p
        old=raw[a:a+1024]
        new=image[a:a+1024]
        if old==new:continue
        changed=[j for j in range(1024) if old[j]!=new[j]]
        if not any(old[j] for j in changed):
            for j in changed:
                if q['zero'] and sum(q['zero'][-1])==a+j:
                    q['zero'][-1][1]+=1
                else:q['zero'].append([a+j,1])
            continue
        for name,content in files:
            pos=content.find(old)
            if pos>=0:
                q['art'].append([p,name,pos])
                break
        else:
            assert p==493
            diff.extend(a+j for j in changed)
    diff=sorted(diff+[i for i in range(CHR) if raw[i]!=image[i]])
    a=b=diff[0]
    for i in diff[1:]:
        if i>b+4:
            q['undo'].append([a,raw[a:b+1].hex()])
            a=i
        b=i
    q['undo'].append([a,raw[a:b+1].hex()])
    assert inverse(image,q)==raw
    return q


def install():
    raw=S.ROM.read_bytes()
    image=ROM.read_bytes()
    proof=json.loads(PROOF.read_bytes())
    assert S.H(raw)==proof.get('previous_install',proof['parent']) and S.H(image)==proof['image']
    assert set(proof['menu'])==set(NAMES) and all(len(v)==14 for v in proof['menu'].values())
    assert set(proof['play'])==set(NAMES+CONTROLS)
    journal_name='jay' if S.H(raw).startswith('c8376609') else 'music-eight'
    if S.H(raw).startswith('106acc53'):
        journal_name='bassline'
    parent=raw if S.H(raw)==proof['parent'] else inverse(raw,json.loads((ROOT/f'docs/qa/{journal_name}-delivery-1214.json').read_bytes()))
    assert S.H(parent)==proof['parent']
    receipt=journal(parent,image)
    receipt['before']=check(S.ROM)
    target,script=T.B.SHARED/'candidate.nes',T.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert idle.startswith(b'-- Shared Mesen queue idle.') and target.read_bytes()==raw
    assert S.ROM.read_bytes()==raw
    try:
        S.ROM.write_bytes(image)
        target.write_bytes(image)
        receipt['after']=check(S.ROM)
        assert receipt['after']['ROM_sha256']==proof['image']
        roster=T.Q.R.PREV.roster(image)
        installed={}
        with patch.object(T.Q,'WATCH',WATCH):
            for name in ('JAY MCCRAY','MR GIMMICK','SONIC'):
                scene=T.Q.controller(image,roster[name],0x25)
                result=T.native(script,S.ROM,image,scene)['qm']
                assert result==proof['play'][name],(name,result)
                installed[name]=result
        assert S.ROM.read_bytes()==target.read_bytes()==image
        receipt.update(passed=True,openings=installed,scope='Installed paths, three real 1-1 openings. Full cue and control coverage recorded separately.')
        (OUT/'delivery.json').write_text(json.dumps(receipt,separators=(',',':'))+'\n')
        print('Installed',proof['image'],flush=True)
    except BaseException:
        S.ROM.write_bytes(raw)
        target.write_bytes(raw)
        raise
    finally:
        script.write_bytes(idle)


if __name__=='__main__':install()
