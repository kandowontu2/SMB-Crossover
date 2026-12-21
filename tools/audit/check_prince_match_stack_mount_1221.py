"""Reuse the frozen current-remount fixture against the match-X revision."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import argparse,json
import study_prince_match_stack_1221 as C
import music_source_pin_1221 as Input
import check_prince_y_cursor_mount_1221 as M


def run(a):
    target=a.output/'receipt.json';read=Input.read;fresh=M.N.fresh;models=[]
    def parent_read():
        raw,installed=read();return C.Parent.compose(raw),installed
    class Receipt:
        def read_text(self):return '{}'
        def write_text(self,value):
            result=json.loads(value)['mount_and_validator']
            result['reuse_wrapper_SHA256']=C.H(Path(__file__).read_bytes())
            outer=json.loads(target.read_text());outer['stack_revision']['mount_and_validator']=result
            target.write_text(json.dumps(outer,indent=2)+'\n')
    class Output:
        def __truediv__(self,name):assert name=='receipt.json';return Receipt()
    def keep(*args,**kwargs):
        model=fresh(*args,**kwargs);models.append(model);return model
    with patch.object(M,'C',C),patch.object(M.F,'C',C),patch.object(Input,'read',parent_read),\
        patch.object(M.N,'fresh',keep):
        M.run(SimpleNamespace(output=Output()))
        assert len(models)==2;rows=[];cpus=[]
        with M.T.context(),patch.object(M.N,'NesMPU',M.CPU),\
            patch.object(M.T.Q.P.O.UI.F,'NesMPU',M.CPU):
            for model in models:
                M.F.watch(model);cpu,row=M.F.Old.call(model,0xae00)
                assert cpu.p&1 and model.cursor_entries==0 and row['PPU_reads']==0
                rows.append(row);cpus.append(cpu)
        assert all(getattr(cpus[0],key)==getattr(cpus[1],key)for key in('a','x','y','p','sp'))
        raw,_=parent_read();image=C.compose(raw)
        M.Base.compare(*models,C.inspect(raw),C.inspect(image))
        outer=json.loads(target.read_text());outer['stack_revision']['warm']={
            'passed':True,'rows':rows,'zero_PPU_reads_and_decoder_entries':True,
            'exact_public_AXYP_SP_and_initialized_state':True,'source_SHA256':C.H(Path(__file__).read_bytes())}
        target.write_text(json.dumps(outer,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);run(p.parse_args())
