"""Actual reverse-menu schedules and unmarked gameplay NMI deadline controls."""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import qualify_menu_nmi_header_1215 as Q

C,R,T,N=Q.C,Q.R,Q.T,Q.N
H=lambda b:sha256(b).hexdigest()

def returns(raw,image,baseline,save):
    original=T.Q.P.O.UI.key
    def away_reverse(m,value):
        public=original(m,value)
        if value in(1,2,4,8):
            R.Probe.I.Hot.normal_nmi(m);N.put(m,NmiDisable=255)
            public=original(m,{1:2,2:1,4:8,8:4}[value])
        return public
    with patch.object(T.Q.P.O.UI,'key',away_reverse),patch.object(R,'INPUTS',R.INPUTS[:4]):
        return Q.matrix(raw,image,baseline,save)

def foreign(raw,image,save):
    rows={};normal=R.Probe.I.Hot.normal_nmi
    with T.context(),patch.object(T.W,'ControllerBus',R.Bus),patch.object(N,'Bus',R.Bus),\
         patch.object(N,'NesMPU',R.CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',R.CPU),\
         patch.object(T.B.Profile,'normal_nmi',normal):
        for name in('MARIO','SAMUS ARAN','SUNNY','VIC VIPER','OCTOPUS','TWINBEE','PENTAROU'):
            m=T.Q.P.start(raw,name);cases=[]
            for phase in('idle','rotation','capture')if name in('OCTOPUS','TWINBEE','PENTAROU')else('idle','rotation'):
                if phase=='capture':N.put(m,PnBombCapturePending=1,VvHudDirty=1)
                if phase!='idle':
                    N.put(m,FrameCounter=0,ColorRotateOffset=0,AreaType=1)
                    N.invoke(m,'ColorRotation')
                def observe(machine):
                    a,b=R.Fork.clone(machine),R.Fork.clone(machine);Q.swap(b,image)
                    prior=a[0x146];old,new=R.measure(a),R.measure(b);Q.Compare.compare(a,b)
                    cases.append(dict(phase=phase,reload=prior,old=old['mask_enable_worst_with_DMA'],new=new['mask_enable_worst_with_DMA'],
                        delta=new['mask_enable_worst_with_DMA']-old['mask_enable_worst_with_DMA'],commands=len(old['commands']),queue=old['queue']))
                    return normal(machine)
                with patch.object(T.B.Profile,'normal_nmi',observe):T.B.main_step(m,0,R.Probe.I.Hot.Main.Calls())
            rows[name]=cases;save(rows);print('HEADER_FOREIGN',name,[(r['phase'],r['old'],r['new'])for r in cases],flush=True)
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);ap.add_argument('--returns',action='store_true');a=ap.parse_args()
    base=R.Probe.I.ROM.read_bytes();raw=R.Layer.compose(base);image=C.compose(raw,grant=True)
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes())
    key='menu_NMI_header_return404_1215'if a.returns else'menu_NMI_header_foreign_deadlines_1215'
    q=dict(source_only=True,Mesen=False,ROM_files=0,passed=False,parent_SHA256=H(raw),candidate_SHA256=H(image),
        source_SHA256=H(Path(__file__).read_bytes()),composer_SHA256=H(Path(C.__file__).read_bytes()),fixture_source_SHA256=H(Path(Q.__file__).read_bytes()),rows={})
    outer[key]=q
    def save(rows):q['rows']=rows;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    save({})
    if a.returns:
        q['rows']=returns(raw,image,outer['all101_menu_NMI_return_budget_1214'],save)
        q['input_cases']=sum(len(v['inputs'])for v in q['rows'].values());assert q['input_cases']==404
        q['scope']='All101 actual authored initial identities, actualDpadaway→normalNMI→reverseinput→normalNMI, four directions each. No fake DKJr alternate retention: original resolver decides return identity. Full parent ledger budget/queue binding and final output/state equality.'
    else:
        q['rows']=foreign(raw,image,save)
        q['scope']='Actual selected menu/Start and constructor/ScreenTasks to stage8, then one actualMain with real normalNMI. Capture cases set the genuine Bell-request flag in the initialized Parodius actor and execute Main/NMI; explicit component trigger, not a naturally controller-earned Bell claim.'
    q['passed']=True;save(q['rows']);print('HEADER_LIFECYCLE_PASS',key,H(image),flush=True)

if __name__=='__main__':main()
