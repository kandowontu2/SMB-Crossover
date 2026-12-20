"""Bind native A/C shadows and expose intermediate title A corruption.

The old35B bridge and a shadow-only repair are negative controls. Stop at the
actual pre-guard continuation, before later NMI mapping restores can hide it.
No ROM files, frontend edit, emulator or installation.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import study_jay_typed_nmi_bridge_1215 as Rejected
from check_tmnt_render_oa import location

C,Current,Transport=Rejected.C,Rejected.Current,Rejected.Transport
Q,R,T,N=Transport.Q,Transport.R,Transport.T,Transport.N
H=lambda b:sha256(b).hexdigest()


def binding(raw):
    bundle=T.W.Symbols.bundle()
    addresses={name:T.W.address(bundle,name)for name in('CurrentBank','CurrentBankC','ReloadCHRBank','OperMode','VRAM_Buffer_AddrCtrl','VRAM_AddrTable_Low','VRAM_AddrTable_High')}
    assert addresses['CurrentBank']==0x145 and addresses['CurrentBankC']==0x7da1 and addresses['ReloadCHRBank']==0x146
    assert raw[C.off(126,0x80c2):C.off(126,0x80c2)+7]==bytes.fromhex('8da17d8d165160')
    bank=raw[C.off(127,0xe000):C.off(127,0xe000)+8192]
    heads=[]
    for i in range(len(bank)-12):
        row=bank[i:i+12]
        if row[:4]==bytes.fromhex('ae7407e0')and row[5:8]==bytes.fromhex('d005a9')and row[9:]==bytes.fromhex('8d1551'):
            heads.append((0xe000+i,row[4],row[8],row.hex()))
    assert len(heads)==1,heads
    title_pc,title_ctrl,title_tag,pattern=heads[0]
    restore=bytes((0xad,addresses['CurrentBank']&255,addresses['CurrentBank']>>8,0x8d,0x15,0x51))
    restore_heads=[0xe000+i for i in range(8192-len(restore))if bank[i:i+len(restore)]==restore]
    assert restore_heads
    table_files={name:location(bundle,name)for name in('VRAM_AddrTable_Low','VRAM_AddrTable_High')}
    lo=raw[table_files['VRAM_AddrTable_Low']+title_ctrl]
    hi=raw[table_files['VRAM_AddrTable_High']+title_ctrl]
    assert hi&128
    return dict(symbols=addresses,table_file_offsets=table_files,SetC_80C2_hex='8da17d8d165160',native_A_restore_heads=restore_heads,
        title_override_PC=title_pc,title_control=title_ctrl,title_A_tag=title_tag,title_pointer=lo|hi<<8,
        title_prefix_hex=pattern,
        contract='Native title selection writes hardware5115 only; CurrentBank0145 stays the interrupted Main A shadow. C setter80C2 writes7DA1 and5116.')


def prefix(machine,raw,pre_pc):
    m=R.Fork.clone(machine);Q.swap(m,raw)
    c=R.CPU(memory=m,pc=0x5b00);c.sp=224;c.p=0x31
    N.put(m,NmiDisable=0);c.nmi();entry=None
    for _ in range(200000):
        tag,pc=T.point(c)
        if tag==0xf4 and pc==C.PRE and entry is None:
            entry=dict(hardware_A=m.rawtags[1],A_shadow=m[0x145],C_shadow=m[0x7da1],regs=T.regs(c),pointer=[m[0],m[1]],mode=m[0x771],ctrl=m[0x774])
        if tag==0xf4 and pc==pre_pc:
            assert entry is not None
            return dict(entry=entry,continuation=dict(hardware_A=m.rawtags[1],A_shadow=m[0x145],C_shadow=m[0x7da1],regs=T.regs(c),pointer=[m[0],m[1]]),
                exact_A_preserved=m.rawtags[1]==entry['hardware_A'])
        assert m[c.pc],('Prefix BRK',T.point(c));c.step()
    raise AssertionError('Prefix bound')


def title_return(base,old,shadow_only,old_program,bind):
    rows=[];normal=R.Probe.I.Hot.normal_nmi
    with T.context(),patch.object(T.W,'ControllerBus',R.Bus),patch.object(N,'Bus',R.Bus),patch.object(N,'NesMPU',R.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',R.CPU):
        m=R.full_menu(base,0)
        before=dict(mode=N.get(m,'OperMode'),menu=N.get(m,'CrossoverMenuState'),name=T.Q.P.O.UI.menu_name(m)[0])
        N.put(m,NmiDisable=255);public=T.Q.P.O.UI.key(m,64)
        after_B=dict(mode=N.get(m,'OperMode'),menu=N.get(m,'CrossoverMenuState'),mode_task=N.get(m,'OperMode_Task'))
        assert after_B['mode']==0 and after_B['menu']==0 and after_B['mode_task']==0
        def observe(machine):
            if machine[0x774]==bind['title_control']:
                a=prefix(machine,base,C.PRE)
                b=prefix(machine,old,old_program['symbols']['Pre'])
                d=prefix(machine,shadow_only,old_program['symbols']['Pre'])
                assert a['entry']['hardware_A']==bind['title_A_tag']
                assert a['entry']['pointer'][1]&128
                assert not b['exact_A_preserved'],'Old bridge must be visibly negative at continuation'
                assert not d['exact_A_preserved'],'Shadow-only repair must still be negative on actual Title override'
                rows.append(dict(reference=a,rejected_7DA1=b,shadow_only_0145=d))
            return normal(machine)
        with patch.object(T.B.Profile,'normal_nmi',observe):
            for frame in range(96):
                T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
                if rows and N.get(m,'OperMode_Task')==3:break
        assert rows,('No actual native TitleData',N.get(m,'OperMode_Task'),m[0x774])
    return dict(passed=True,before=before,actual_B_public=public,after_B=after_B,Main_steps=frame+1,title_NMI_cases=rows,
        scope='Actual initialized character-select B return, native title initialization/Main and TitleScreenData NMI. Negative controls stop at pre-guard continuation before the original packet can execute under the wrong A bank.')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);p.add_argument('--persist-docs',action='store_true');a=p.parse_args()
    raw=Current.pending.Inputs.S.T.ROM.read_bytes();base=Current.compose(raw);_,_,info=Current.reference()
    bind=binding(base);identity=Rejected.current_identity(base,info)
    program=Rejected.bridge(identity['pc'],0xb800);old=Rejected.compose(base,identity['pc'],0xb800)
    source=program['source'].replace('lda $7da1\npha','lda $0145\npha',1)
    repaired=C.assembler().assemble(source,{'PRE':(C.PRE,307)})
    assert len(repaired['images']['PRE'])==306
    data=repaired['images']['PRE'].ljust(307,b'\xea')+C.program()['header']+b'\xea'*2
    at=C.off(116,C.PRE);shadow_only=base[:at]+data+base[at+328:]
    q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,installable=False,
        parent_SHA256=H(raw),current_frame_SHA256=H(base),source_SHA256=H(Path(__file__).read_bytes()),
        binding=bind,rejected_bridge_source_SHA256=H(Path(Rejected.__file__).read_bytes()))
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())if path.exists()else{};outer['Jay_NMI_A_mapping_negative_1215']=q
    a.output.mkdir(parents=True,exist_ok=True)
    def save():path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save();print('JAY_A_SHADOW_BINDING',bind['symbols'],bind['title_control'],bind['title_A_tag'],flush=True)
    q['actual_return_to_title']=title_return(base,old,shadow_only,program,bind)
    q['passed']=True;save()
    if a.persist_docs:(C.ROOT/'docs/qa/jay-nmi-a-mapping-negative-1215.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('JAY_TITLE_A_NEGATIVE_PASS',flush=True)


if __name__=='__main__':main()
