"""Separate EB child: fund paired copying with two private compactions."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json,time
import compose_music_literal_batch_1221 as Parent

Study,Pin=Parent.Frozen,Parent.Frozen.Pin
P=Study.S.Token.Reader.L.Profile
R,T=P.R,P.T
H=lambda b:sha256(b).hexdigest()
PARENT='eb201b4054cd091ac5a72ebd9c299730454b1b9c4dc263d6b89bb27a9f3287b5'
PARENT_SEAL='021035ea6337c866e33cf791713cbd2c24d00949200ab444cad25c5c4b63842d'
KEY='Music_pair_copy_funded_positive_1221'


def program():
    before=Parent.program()['after'];text=Parent.program()['source'];replace=Study.S.Token.Reader.L.replace
    text=replace(text,'NewTag:\n jmp Extended\nExtended:\n','NewTag:\nExtended:\n')
    text=replace(text,'Extended:\n pha\n stx $da26\n stx $da27\n tax\n lda StreamStart-6,x\n and #$7f\n',
        'Extended:\n pha\n stx $da26\n stx $da27\n tax\n lda StreamStart-6,x\nSelectorSave:\n pha\n and #$7f\n')
    text=replace(text,' jsr Decode\n pla\n pha\n tax\n lda StreamStart-6,x\n bpl Single\n',
        ' jsr Decode\nSelectorPop:\n pla\n bpl Single\n')
    text=replace(text,'Copy:\n lda ($02),y\n sta ($00),y\n iny\n dex\n bne Copy\n',
        'Copy:\n lda ($02),y\n sta ($00),y\n iny\n dex\n beq Advance\n lda ($02),y\n sta ($00),y\n iny\n dex\n bne Copy\n')
    after=Study.S.Token.Reader.L.W.Routes.S.M.assemble(text,{'HOOK':(0xa2ec,660),'EXT':(0xda2c,466),'AUX':(0xd767,25)})
    sizes={k:len(v)for k,v in after['images'].items()};assert sizes=={'HOOK':660,'EXT':466,'AUX':24},sizes
    assert before['images']['HOOK']==after['images']['HOOK']and before['images']['AUX']==after['images']['AUX']
    for n in('Browser','Game','LoadIfNeeded','ArthurEntry','Arthur','RestoreSunny','Original','GbEntry','GbOld','Dispatch'):
        assert before['symbols'][n]==after['symbols'][n],n
    at,_,old=Parent.program()['record'];new=(after['images']['EXT']+after['images']['AUX'].ljust(25,b'\0')[::-1]).ljust(512,b'\0')
    return dict(before=before,after=after,source=text,sizes=sizes,record=(at,old,new))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();start=time.monotonic()
    normalized,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    inverse_inputs=[]
    for _ in range(10):
        if H(raw)==PARENT:break
        for name in Pin.JOURNALS:
            journalpath=Pin.ROOT/'docs/qa'/name
            if not journalpath.exists():continue
            journal=json.loads(journalpath.read_bytes())
            if journal.get('qualified')and journal.get('image_SHA256')==H(raw):
                inverse_inputs.append(dict(path=journalpath.relative_to(Pin.ROOT).as_posix(),SHA256=H(journalpath.read_bytes())))
                raw=Pin.reverse(raw,journal);break
        else:raise AssertionError('No exact qualified inverse to EB')
    assert H(raw)==PARENT
    sealpath=Pin.ROOT/'docs/qa/music-literal-batch-qualification-1221.json';assert H(sealpath.read_bytes())==PARENT_SEAL
    sources=json.loads(sealpath.read_bytes())['source_seal']['sources'];assert len(sources)==28
    def frozen():
        for n,digest in sources.items():assert H((Pin.ROOT/n).read_bytes())==digest,n
    frozen();p=program();at,old,new=p['record'];assert raw[at:at+512]==old
    image=raw[:at]+new+raw[at+512:];assert image[:at]==raw[:at]and image[at+512:]==raw[at+512:]
    run=Study.F.runner();active={};traces=[];base=R.CPU
    class CPU(base):
        def __init__(self,*args,**kwargs):
            super().__init__(*args,**kwargs);self.selector=None;self.taint=None
        def step(self):
            m=self.memory;z=p['after']['symbols'];observe=active.get('new')and not active.get('warm')and active.get('target',0)>=6
            pc=self.pc;op,mode=self.disassemble[m[pc]];start_taint=False;finish_selector=False
            if observe and pc==z['SelectorSave']:
                assert self.selector is None and m[0x101+self.sp]==active['target']
                self.selector=dict(target=active['target'],value=self.a,SP_before=self.sp,minimum_SP=self.sp,checked_heads=0)
            if self.selector is not None:
                row=self.selector;row['minimum_SP']=min(row['minimum_SP'],self.sp);row['checked_heads']+=1
                assert not(m.ppuctrl&128)and self.p&4
                if pc==z['SelectorPop']:
                    assert self.sp==row['SP_before']-1 and m[0x101+self.sp]==row['value']
                    row['SP_at_pop']=self.sp;finish_selector=True
            t=self.taint
            if t is not None:
                t['heads']+=1;assert not(m.ppuctrl&128)and self.p&4
                if mode in('abx','zpx','inx'):assert not t['X'],('Tainted indexed X',pc,op,mode)
                if op in('STX','CPX','DEX','INX','TXS'):assert not t['X'],('Tainted X consumer',pc,op)
                if op in('BEQ','BNE','BMI','BPL'):assert not t['NZ'],('Tainted branch',pc,op)
                if op=='TXA':t['A']=t['X'];t['NZ']=t['A'];t['preserve_TXA']+=int(t['X'])
                elif op=='TAX':t['X']=t['A'];t['NZ']=t['A']
                elif op=='PHA':
                    if t['A']:t['stack'].add(self.sp)
                    else:t['stack'].discard(self.sp)
                elif op=='PLA':
                    slot=(self.sp+1)&255;t['A']=slot in t['stack'];t['stack'].discard(slot);t['NZ']=t['A']
                elif op=='JSR':
                    t['stack'].discard(self.sp);t['stack'].discard((self.sp-1)&255)
                elif op=='RTS':assert not(t['stack']&{(self.sp+1)&255,(self.sp+2)&255})
                elif op=='LDX':t['X']=False;t['NZ']=False
                elif op in('LDA','TYA','TSX'):
                    assert op!='TSX';t['A']=False;t['NZ']=False
                elif op in('LDY','INY','DEY','INC','DEC','CPY','CPX','DEX','INX'):t['NZ']=False
                elif op in('AND','ORA','EOR','ADC','SBC','CMP','BIT','ASL','LSR','ROL','ROR','STA','TAY'):
                    assert not t['A'],('Tainted A consumer',pc,op)
                    if op not in('STA','TAY'):t['NZ']=False
                elif op in('PHP','PLP'):assert not t['NZ']and not t['stack']
            result=super().step()
            if finish_selector:
                row=self.selector;assert self.sp==row['SP_before']and self.a==row['value']
                self.selector=None;self.taint=dict(target=row['target'],selector=row,X=True,A=False,NZ=False,stack=set(),heads=0,preserve_TXA=0)
            elif t is not None and not(t['X']or t['A']or t['NZ']or t['stack']):
                assert op=='TAX',('Unexpected raw-X lifetime end',pc,op)
                t['first_nonpreserving_kill_PC']=pc;t['stack']=[];traces.append(t);self.taint=None
            return result
    rows=[];q=dict(passed=False,positive_only=True,source_qualified=False,source_only=True,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),installed_input_SHA256=installed,inverse_inputs=inverse_inputs,
        normalized_input_SHA256=H(normalized),source_SHA256=H(Path(__file__).read_bytes()),
        observed_Pin_SHA256=H(Path(Pin.__file__).read_bytes()),parent_seal_SHA256=PARENT_SEAL,parent_sealed_sources=sources,
        source_record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex()),sizes=p['sizes'],rows=rows,
        failed_histories=[dict(stage='first_launch_before_inverse_binding',error='Exact input guard refused newer installed e55aeec9 before compilation or comparison')])
    def save():
        path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer[KEY]=q;temporary=path.with_suffix('.tmp')
        temporary.write_text(json.dumps(outer,separators=(',',':'))+'\n');temporary.replace(path)
        (Pin.ROOT/'docs/qa/music-pair-copy-funded-positive-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save()
    try:
        with T.context(),patch.object(R,'CPU',CPU):
            for target in range(16):
                for warm in(False,True):
                    active.update(new=False,target=target,warm=warm);left,parent=run(raw,p['before'],target,warm,True)
                    active.update(new=True,target=target,warm=warm);right,child=run(image,p['after'],target,warm,True)
                    assert left==right,('Pair public state',target,warm,[k for k in left if left[k]!=right[k]])
                    rows.append(dict(target=target,warm=warm,parent=parent,child=child,saved_cycles=parent['cycles']-child['cycles']))
                    save();print('FUNDED_PAIR',target,warm,rows[-1]['saved_cycles'],flush=True)
        assert len(traces)==10 and {t['target']for t in traces}==set(range(6,16)),traces
        assert all(r['saved_cycles']>0 for r in rows if not r['warm']and r['target'])
        frozen();q.update(passed=True,cases=32,selector_stack_and_dead_X_traces=traces,
            public_AXYP_SP_all8RAM_maps_PPU_CHR_orderedIO_readcount_exact=True,every_emitted_EXT_byte_validated=True,
            budget='EXT465−redundantJMP3−selector_compaction4+pairedCopy8=466; AUX24+pad1 and HOOK660 literal; source512 only; no new allocation.',
            trace_scope='Actual ten extended cold loads: saved raw selector survives first Decode, temp popped at same outerSP, NMIoff/I1 throughout. X taint may only pass through TXA/PHA/PLA/TAX preservation; no indexed/store/compare/branch consumer before untainted token/target TAX. Dead stack writes projected only by existing verified live-frame contract.',
            pending='Positive only; finite paired-copy/rawP/page/overlap/256-count/stack selectors, typed caller and failure/retry, reached ISR retirement, complete source seal and native gates pending.',seconds=round(time.monotonic()-start,3))
        save();print('FUNDED_PAIR_COMPLETE',q['candidate_SHA256'],q['seconds'],flush=True)
    except BaseException as error:
        q['failed_histories'].append(dict(error=repr(error),completed_cases=len(rows)));save();raise


if __name__=='__main__':main()
