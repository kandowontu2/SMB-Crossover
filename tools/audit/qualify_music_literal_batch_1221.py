"""Batch finite joins/tail getter, mask/first-use closure and runtime32."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,inspect,json,time
import compose_music_literal_batch_1221 as C
import qualify_music_literal_inline_1221 as Previous
import qualify_music_shared_fetch_1221 as Fetch

Study,Pin=C.Frozen,C.Frozen.Pin
R,T=Previous.R,Previous.T
H=lambda b:sha256(b).hexdigest()
KEY='Music_literal_batch_qualification_1221'
EXPECTED_CASES=112064


def closure():
    p=C.program();z=p['after']['symbols'];ins=p['after']['instructions']
    fast=[r for r in ins if z['LiteralFast']<=r['pc']<z['LiteralSlow']]
    assert[(r['op'],r['mode'],r.get('operand'))for r in fast]==[('LDA','abs',0x2007),('STA','iny',0),('INY','imp',None),('DEX','imp',None),('BPL','rel',z['LiteralFast']),('BMI','rel',z['Advance'])]
    advance=[r for r in ins if z['Advance']<=r['pc']][:3]
    assert[(r['op'],r['mode'],r.get('operand'))for r in advance]==[('TYA','imp',None),('CLC','imp',None),('ADC','zpg',0)]
    source=p['source'];assert 'LoadIfNeeded:\n php\n sei\n'in source
    assert 'Cold:\n lda $0779\n and #$7b\n sta $2000\n'in source
    assert source.count(' jsr LoadIfNeeded\n')==2 and ' tya\n jsr Route\n'in source
    assert p['before']['images']['HOOK']==p['after']['images']['HOOK']
    return dict(passed=True,fast_no_counter_reader=True,fast_no_callback=True,C_V_first_read_killed=True,
        full_raw_flags_after_Advance=True,public_ABI_no_relaxation=True,HOOK_Browser_Game_Load_mask_path_literal=True,
        proof='Only fast LDA2007/STA00Y/INY/DEX/BPL/BMI before Advance; branches consume N from DEX, never C/V. Advance TYA does not readC/V, CLC definesC0, ADC00 reads thatC0 and definesbothC/V before BCCoranylaterconsumer. DA26 predebit unobserved untiljoin: no counterread/callback in whitelist and hardwareNMIoff+IRQI1 checked for all32 actual private spans. Browser/Game retain exact PHP/SEI/hardwareNMIclear/Route wrapper; no new direct publicentry.')


def finite_literal(raw,image,save):
    text=inspect.getsource(Previous.finite_literal)
    changes=[
        ("if new:m.data_pcs.add(z['ReadSite1']+8)","m.data_pcs.add(z['LiteralFast']if new else z['ReadSite1']+8)"),
        ("ready=z['LiteralReady']if new else z['ReadSite1']+3","ready={z['LiteralFast']+3,z['LiteralSlow']+3}if new else{z['LiteralReady']}"),
        ("if c.pc==z['Advance']:break","if c.pc==z['Next']:break"),
        ("if c.pc==ready:","if c.pc in ready:"),
        ("states.append((c.a,c.x,c.y,c.p,c.sp))","states.append((c.a,c.x,c.y,c.p&~0x41,c.sp))"),
    ]
    for old,new in changes:assert text.count(old)==1,old;text=text.replace(old,new)
    needle='    assert cases==EXPECTED_CASES,(cases,groups)'
    assert text.count(needle)==1
    extra='''    for count in range(1,129):
        for status in(0x30,0x31,0x74,0xfd):
            for lo in(count-1,count,count+1):
                for hi in(0,1):
                    for mode in('native','implicit','linked'):
                        compare('allcount_threshold',count,status,lo,hi,0,248,mode,0,128)
'''
    text=text.replace(needle,extra+needle)
    scope=dict(vars(Previous));scope.update(C=C,EXPECTED_CASES=EXPECTED_CASES)
    exec(compile(text,'<batch-finite-raw-join>','exec'),scope);row=scope['finite_literal'](raw,image,save)
    row['exact']='Full unmaskedAXYP/SP at Next after Advance TYA/CLC/ADC00, entirecounter/index/links/ZP/output/IO/readcount and liveframe exact. Per-ready-byte compare A/X/Y/SP and everyP bit except intentionally deadC/V; no public flags mask. All128counts/all256initialP includingD; NESADC ignoresD but retainsD flag. Count−1/count/count+1 thresholds, low/high/zero/cold/page/Y/destination domains.'
    row.update(private_ready_dead_C_V_only=True,full_raw_join_AXYP_SP=True,counter_exact_at_join=True,
        NES_ADC_ignores_D=True,first_use_closure=closure())
    def progress(value):save(dict(passed=False,literal=row,raw_fetch=value))
    source=inspect.getsource(Fetch.finite)
    # Both sides now have the shared getter and must install the same actual
    # native/extended callback. The historical pre-shared side had no SMC slot.
    old='        if new:\n            target=';assert source.count(old)==1
    source=source.replace(old,'        if True:\n            target=')
    old="pc=z['Fetch']if new or mode=='extended'else 0xd9e1";assert source.count(old)==1
    source=source.replace(old,"pc=z['Fetch']")
    scope=dict(vars(Fetch));scope['C']=C;exec(compile(source,'<batch-tail-raw-getter>','exec'),scope)
    rawfetch=scope['finite'](raw,image,progress)
    assert rawfetch['passed']and rawfetch['cases']==589824
    row['raw_fetch']=rawfetch;row['tail_callback_raw_ABI']=True;row['tail_callback_live_frame']=True
    return row


def recipe(raw,image,save):
    r=C.record(raw);at=r['offset'];assert C.inverse(image)==raw and C.compose(image)==image and C.inverse(raw)==raw
    assert raw[:at]==image[:at]and raw[at+512:]==image[at+512:]
    for original,fn in((raw,C.compose),(image,C.inverse)):
        for i in range(512):
            bad=bytearray(original);bad[at+i]^=1
            try:fn(bad)
            except AssertionError:pass
            else:raise AssertionError(('Foreignpacket',i))
    return dict(passed=True,source_record=r,foreign_packet_rejections=1024,exact_inverse=True,outside512_literal=True,
        HOOK660_literal=True,AUX25_literal=True,EXT465_padded466=True,full_bootstrap_readbacks_literal=True,
        first_use_closure=closure())


def runtime(raw,image,save):
    p=C.program();run=Study.F.runner();rows=[];base=R.CPU;active={};heads=set();fast=set()
    class CPU(base):
        def step(self):
            m=self.memory;obj=active.get('obj');z=obj['symbols']if obj else{}
            if active.get('new')and not active.get('warm')and active.get('target')and m.rawtags[2]==4 and 0xda2c<=self.pc<0xdbfe:
                assert not(m.ppuctrl&128)and self.p&4
                heads.add((active['target'],self.pc,self.sp,m.low_bank))
                if z['LiteralFast']<=self.pc<z['LiteralSlow']:fast.add((active['target'],self.pc,self.sp,m.low_bank))
            return super().step()
    with T.context(),patch.object(R,'CPU',CPU):
        for target in range(16):
            for warm in(False,True):
                active.update(obj=p['before'],new=False,warm=warm,target=target);a,left=run(raw,p['before'],target,warm,True)
                active.update(obj=p['after'],new=True,warm=warm,target=target);b,right=run(image,p['after'],target,warm,True)
                assert a==b,('Runtime32public',target,warm,[k for k in a if a[k]!=b[k]])
                rows.append(dict(target=target,warm=warm,parent=left,child=right,saved_cycles=left['cycles']-right['cycles']))
                save(dict(passed=False,rows=rows));print('BATCH_RUNTIME',target,warm,rows[-1]['saved_cycles'],flush=True)
    assert all(any(t==target for(t,_,_,_)in fast)for target in range(1,16))
    return dict(passed=True,cases=32,rows=rows,public_AXYP_SP_exact=True,all8RAM_maps_PPU_CHR_IO_readcount_exact=True,
        every_emitted_EXT_byte_verified=True,logical_Index_Meta_Lower_callback_exact=True,
        all_private_heads_hardware_NMI_off_I1=True,all_fast_heads_hardware_NMI_off_I1=True,
        private_head_contexts=len(heads),fast_head_contexts=len(fast),first_use_closure=closure())


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stage',choices=('finite_literal','recipe','runtime'),required=True);a=ap.parse_args()
    _,installed=Pin.read();raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==installed
    image=C.compose(raw);path=a.output/'receipt.json';start=time.monotonic();bindings=dict(parent_SHA256=H(raw),candidate_SHA256=H(image),composer_SHA256=H(Path(C.__file__).read_bytes()),qualifier_SHA256=H(Path(__file__).read_bytes()))
    def save(row):
        outer=json.loads(path.read_bytes());q=outer.get(KEY,{})
        if any(q.get(k)!=v for k,v in bindings.items()):q=dict(stages={})
        q.update(bindings,qualified=False,source_only=True,Mesen=False,ROM_files=0);q['stages'][a.stage]=row;outer[KEY]=q
        path.write_text(json.dumps(outer,separators=(',',':'))+'\n');(Pin.ROOT/'docs/qa/music-literal-batch-qualification-1221.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
    save(dict(passed=False));row=globals()[a.stage](raw,image,save);row['seconds']=round(time.monotonic()-start,3);save(row)
    print('BATCH_GATE',a.stage,row['passed'],row['seconds'],flush=True)


if __name__=='__main__':main()
