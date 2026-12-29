"""Test a single P2 fire grant at the pipe lip, through reentry and P1 Start."""
import coop_survivor_pipe as pipe
from coop_survivor_pipe import CHR, PAGES, H, assemble

def grant():
    base=pipe.build()
    assert H(base)==pipe.CHILD
    image=bytearray(base)
    def offset(a):
        return CHR+PAGES[(a-0xa000)//1024]*1024+a%1024
    pos=base.index(assemble('jsr $9d71',0),offset(pipe.ENTRY),offset(0xabff))
    image[pos:pos+3]=assemble('jsr $b507',pos&65535)
    pos=offset(0xb507)
    image[pos:pos+8]=assemble('lda #$02\nsta $5daa\njmp $9d71',0xb507)
    return bytes(image)

def route(text,kind,damage=False):
    text=pipe.shortcut(text,kind)
    text=text.replace(' local wait=phase', ''' if phase==4 and u<2800 then action=u>=2730 and u<2760 end
 local wait=phase''').replace('b=phase==4','b=(phase==4 and (u<2680 or (u>=2700 and u<2710) or u>=2720)) or (phase==6 and (n==qm.next+34 or n==qm.next+39))').replace('qm.next+45','qm.next+52')
    if damage:
        text=text.replace('u>=2730 and u<2760','u>=2690 and u<2750').replace('(phase==4 and (u<2680 or (u>=2700 and u<2710) or u>=2720))','phase==4')
    return text.replace(' if n%15==0',"""
 if phase==6 and n==qm.next+30 then emu.setInput({start=true},0,0) end
 if n%15==0 or phase==6 or qm.lastForm~=r(0x5daa)""").replace('vy,r(0x6dc)})','vy,r(0x6dc),r(0x75b),r(0x79b),r(0x5da8),r(0x5dac),r(0x5dad)})\n  qm.lastForm=r(0x5daa)')

def native(damage=False):
    pipe.native(builder=grant,route=lambda t,k:route(t,k,damage),receipt='coop-survivor-power.json' if damage else 'coop-survivor-fire.json',
        description='Zero starting reserves. Grant fire form once on P2 Down pipe admission. Press P1 Start 30 updates after 1-2 reentry.')

def qualify():
    from coop_expanded_gate import read,QA,TARGET
    import json
    assert H(TARGET.read_bytes())==pipe.CHILD
    digest=H(pipe.pole.fixture(grant(),'continue'))
    summary={}
    for mode in ('power','fire'):
        result=read('survivor-'+mode)
        assert result['candidate_SHA256']==digest and result['passed']
        assert set(result['rows'])==set(result['trace'])=={'MARIO','LUIGI'}
        for name,row in result['rows'].items():
            r=row['receipt']
            assert r['passed'] and r['controller_only'] and not r['script_RAM_writes']
            assert r['ROM_SHA256']==digest
            trace=result['trace'][name]
            states=[next(v for v in trace if v[9]==p) for p in range(1,7)]
            assert [v[1] for v in states]==[3,6,2,6,4,6]
            assert all(v[2:4]==[255,0] for v in states)
            assert all(v[11]==2 for v in states[:4])
            assert all(v[14]==0 and v[3]==0 for v in trace)
            hurt=[v for v in trace if v[16]==64]
            expected=1 if mode=='power' else 2
            assert all(v[11]==expected for v in states[4:])
            assert len(hurt)==2-expected
            if hurt:
                assert states[3][0]<hurt[0][0]<states[4][0] and hurt[0][11]==1
            back=next(v for v in trace if v[2]==2)
            assert back[0]==states[-1][0]+31 and back[1]==8 and back[15]>0
            after=[v for v in trace if v[0]>=back[0]]
            assert all(v[11]==expected and v[1]==8 and v[2]==2 for v in after)
            both=any(v[17] and v[18] for v in after)
            assert both==(mode=='fire')
            if mode=='power':assert all(v[17:]==[0,0] for v in after)
            summary[name+' '+mode]=dict(pipe=states[0][0],surface=states[3][0],
                damage=[v[0] for v in hurt],pole=states[4][0],reentry=states[5][0],
                rejoin=back[0],P2_tier=expected,two_live_shots=both)
    proof=dict(private_SHA256=pipe.CHILD,fixture_SHA256=digest,routes=summary,
        scope='Two controller orders, with and without contact damage. Single test-only P2 fire grant at the fourth pipe. P1 returns small. Checks projectile state, not rendered pixels or natural item acquisition.')
    (QA/'coop-survivor-power-gate.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(summary)
