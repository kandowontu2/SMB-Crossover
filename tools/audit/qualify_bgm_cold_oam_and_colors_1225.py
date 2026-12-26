"""Finite source ABI/public loaders for separate scoped BGM repairs."""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json,time,traceback
from verify_native_relocation import NesMPU
import study_bgm_cold_oam_mode0_1225 as O
import study_bgm_celeste_colors_scoped_1225 as C
import qualify_music_c108_pair_speed_1225 as Old
import qualify_options_cursor_and_bgm_flags_1225 as Options

ROOT,H=O.ROOT,O.H
KEY='BGM_Mode0_OAM_and_scoped_colors_source_1225'


def current():
    actual=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes()
    if H(actual)==O.PIN:return actual,dict(actual_installed_SHA256=H(actual),source_basis_SHA256=O.PIN,local_inverse=False)
    import compose_menu_audio_repairs_1225 as Delivered
    raw=Delivered.inverse(actual);assert H(raw)==O.PIN
    return raw,dict(actual_installed_SHA256=H(actual),source_basis_SHA256=H(raw),local_inverse=True,
        exact_inverse_module_SHA256=H(Path(Delivered.__file__).read_bytes()),layout_SHA256=H(Delivered.LAYOUT.read_bytes()))


def colors(raw,image):
    old,new=Options.UnitBus(raw,81),Options.UnitBus(image,81);digest=Counter();cases=0
    for mode in (0,1,2,255):
        for active in range(256):
            for bits in range(64):
                flags=0x30|(bits&15)|((bits&0x30)<<2)
                for entry in (0xbd10,0xbb9a):
                    expected=0 if entry==0xbd10 and mode==0 else active
                    values={0x771:mode,0x5ffd:expected}
                    a,left=Options.until_call(old,entry,values,flags,{0x15a})
                    b,right=Options.until_call(new,entry,dict(values,**{})|{0x5ffd:active},flags,{0x15a})
                    assert left['regs']==right['regs'],('Exact Colors/Ensure handoff',entry,mode,active,flags,left['regs'],right['regs'])
                    for at in (0x16a,0x16c,0x16d,0x5ffd):assert old[at]==new[at]
                    target=old[0x16c]+256*old[0x16d];assert target==(0xb0a0 if expected==0 else 0xb018)
                    # The own nested JSR resume PC is the one intentional
                    # stack relation; both continuations execute identical
                    # LDA1/STAActive/JMPSync or JMPAreaColors sequences.
                    digest[entry,mode,expected==0,target]+=1;cases+=1
    return dict(passed=True,cases=cases,all256_Active_values=True,all64_physical_flags=True,modes=[0,1,2,255],
        exact_AXYP_SP_PC_at_native_FarCall=True,exact_Safecall_argument_target_and_active=True,
        own_internal_return_PC_relation='OldColdEnsure BBAEJSR resumesBBB1; existingEnter BBE6JSR resumesBBE9. Both8B suffixes arebyte-identical LDA1/STA5FFD/JMPBBCB. Colors old EnsureJSRBD10 resumesBD13 JMPBF35; thunkJSRBBAC resumesBBAF JMPBF35. WarmBBB9,SyncBBCB and every public entry remainliteral.',
        branch_classes=[dict(entry=e,mode=m,cold=k,target=t,cases=n)for(e,m,k,t),n in sorted(digest.items())],
        scope='Component leaf fixtures through actualFarCall entry only; no fabricated fullgamecaller. Exact callbacks/ordinaryMain and native histories remain separate.')


class Bus(Old.R.Bus):
    def __init__(self,*a,**kw):
        self.record=False;self.calls=[];self.IO=[];self.reads=[];self.head=None;self.dmas=[];super().__init__(*a,**kw)
    def __getitem__(self,a):
        v=super().__getitem__(a)
        if self.record and isinstance(a,int)and a in (0x4016,0x4017):self.reads.append((self.head,a,v))
        return v
    def __setitem__(self,a,v):
        if self.record and isinstance(a,int)and 0x2000<=a<0x6000:
            self.IO.append((self.head,a,v&255))
            if a==0x4014:self.dmas.append(bytes(self[0x200:0x300]).hex())
        return super().__setitem__(a,v)


def execute(raw,obj,tag,warm,mode):
    m=Bus(dict(Old.T.W.Symbols.bundle(),raw=raw));z=obj['symbols']
    m[0x5115]=0x8e;m[0x145]=0x8e;m[0x5116]=4;m[0x7da1]=4;m[0x5113]=0
    m[0x779]=0xa8;m[0x77a]=30;m[0x146]=0;m[0x771]=mode;m[0x7307]=8
    m.ram[4][0x1ff0]=m[z['Tags']+tag]if warm else 255
    for i,v in enumerate(Old.V.ZP):m[i]=v
    for i in range(256):m[0x200+i]=(i*37+11)&255
    c=NesMPU(memory=m,pc=z['LoadIfNeeded']);c.a,c.x,c.y,c.p,c.sp=tag,57,103,0x75,0xf0;c.stPushWord(0x5aff)
    m.record=True;minimum=c.sp
    for steps in range(5000000):
        if(c.pc,c.sp)==(0x5b00,0xf0):break
        m.head=((m.rawtags[(c.pc-0x8000)//8192]&127)if c.pc>=0x8000 else -1,c.pc)
        assert m[c.pc],('BRK',tag,warm,mode,m.head);c.step();minimum=min(minimum,c.sp)
    else:raise AssertionError(('Loader bound',tag,warm,mode,c.pc))
    m.record=False
    native=bytes(m[i]for i in range(0x8000))
    return dict(regs=Options.regs(c),native=native,RAM=tuple(map(bytes,m.ram)),maps=tuple(m.rawtags),low=m.low_bank,
        CHR=tuple(m.chr_latches),ppu=(m.ppuctrl,m.ppu_addr,m.toggle,m.buffer,m.upper,m.lastset),IO=m.IO,reads=m.reads,dmas=m.dmas,
        cycles=c.processorCycles,minimum_SP=minimum,SMC=native[0x15a:0x17b].hex())


def loaders(raw,image,p,save):
    rows=[];z=p['obj']['symbols']
    dma_sites={r['pc']for r in p['obj']['instructions']if r['op']=='STA'and r.get('operand')in(0x2003,0x4014)and r['segment']=='LOAD'}
    assert len(dma_sites)==2
    for mode in(0,1):
        for tag in range(16):
            for warm in(False,True):
                a=execute(raw,p['parent']['obj'],tag,warm,mode);b=execute(image,p['obj'],tag,warm,mode)
                assert a['regs']==b['regs']and a['RAM']==b['RAM']and a['maps']==b['maps']and a['low']==b['low']and a['CHR']==b['CHR']and a['ppu']==b['ppu']
                assert not a['reads']and not b['reads'],'No additional controller polls'
                expected_DMA=not warm and mode==0
                assert len(b['dmas'])==int(expected_DMA)and not a['dmas']
                if expected_DMA:assert b['dmas'][0]==b['native'][0x200:0x300].hex()
                io=[];added=[]
                for point,at,value in b['IO']:
                    if point[0]==14 and point[1]in dma_sites:
                        added.append((at,value));continue
                    io.append((at,value))
                assert added==([(0x2003,0),(0x4014,2)]if expected_DMA else[])
                assert [(at,v)for pt,at,v in a['IO']]==io,('Only exact newOAMIO',mode,tag,warm)
                diff=[i for i,(x,y)in enumerate(zip(a['native'],b['native']))if x!=y and not 0x2000<=i<0x6000]
                smc=[i for i in diff if 0x15a<=i<0x17b]
                assert all(0x17b<=i<0x1ef or i in smc for i in diff),('Unexpected public native difference',tag,warm,mode,[hex(i)for i in diff])
                assert not warm or not smc
                rows.append(dict(mode=mode,tag=tag,warm=warm,passed=True,cycles=[a['cycles'],b['cycles']],new_DMA=expected_DMA,
                    minimum_SP=[a['minimum_SP'],b['minimum_SP']],SMC_differences=smc,SMC=[a['SMC'],b['SMC']],
                    exact_AXYP_SP_return_all8WRAM_CHR_PPU_maps_live_native=True,extra_IO=added))
                if len(rows)%8==0:save(rows);print('BGM_LOADERS',len(rows),flush=True)
    return dict(passed=True,cases=len(rows),rows=rows,
        scope='Detached actualLoad component, all16tags cold/warm inMode0/1; exact output/public state except explicitly retained fiveFRC operands and discardedstack. Full typed actual-caller first-use is independently reviewed; nativeDMA/raster/OAM correctness separate.')


def run(a):
    begin=time.monotonic();raw,binding=current();p=O.program(raw);oam=O.apply(raw,p['records']);col=C.compose(raw)
    image=O.apply(col,p['records']);assert C.Base.apply(oam,C.records(raw))==image
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer.get(KEY,dict(passed=False,stages={}))
    q.update(source_SHA256=H(Path(__file__).read_bytes()),OAM_source_SHA256=H(Path(O.__file__).read_bytes()),Colors_source_SHA256=H(Path(C.__file__).read_bytes()),
        source_only=True,Mesen=False,ROM_files=0,installed=False,input_binding=binding,parent_SHA256=H(raw),OAM_candidate_SHA256=H(oam),Colors_candidate_SHA256=H(col),combined_candidate_SHA256=H(image))
    def save(rows=None):
        if rows is not None:q['loader_progress']=rows
        with patch.object(O.B.Prior.Store,'KEY',KEY):O.B.Prior.Store.save(path,q)
    try:
        if a.stage in('colors','all'):q['stages']['colors']=colors(raw,col);save();print('BGM_COLORS_FINITE',q['stages']['colors']['cases'],flush=True)
        if a.stage in('loaders','all'):q['stages']['loaders']=loaders(raw,oam,p,save);q.pop('loader_progress',None);save()
        q['passed']=set(q['stages'])=={'colors','loaders'}and all(v['passed']for v in q['stages'].values())
        q['seconds']=round(time.monotonic()-begin,3);q.pop('failure',None);q.pop('traceback',None);save()
    except BaseException as e:q.update(passed=False,failure=repr(e),traceback=traceback.format_exc()[-6000:]);save();raise
    print('BGM_SOURCE_REPAIRS',q['passed'],q['OAM_candidate_SHA256'],q['Colors_candidate_SHA256'],q['combined_candidate_SHA256'],q['seconds'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);a.add_argument('--stage',choices=('colors','loaders','all'),default='all');run(a.parse_args())
