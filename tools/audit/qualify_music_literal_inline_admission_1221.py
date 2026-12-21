"""Fresh physical-RAM header refusal/retry on both literal-inline images."""
import inspect,time,argparse
from pathlib import Path
import qualify_music_literal_inline_context_1221 as Context

S=Context.Study.S
R,T=S.Token.Reader.L.Profile.R,S.Token.Reader.L.Profile.T


def runner():
    text=inspect.getsource(S.run)
    changes=(
        ('def run(raw,obj,target,warm,new):','def run(raw,obj,target,warm,new,model=None):'),
        ('m=R.Bus(dict(T.W.Symbols.bundle(),raw=raw));','m=model if model is not None else R.Bus(dict(T.W.Symbols.bundle(),raw=raw));'),
        ('for i in range(4)]\n        if new:','for i in(0,2,3)]\n        if new:'),
        ("assert readers==[z['Fetch']]*4","assert readers==[z['Fetch']]*3"))
    for before,after in changes:assert text.count(before)==1,before;text=text.replace(before,after)
    scope=dict(vars(S));exec(compile(text,__file__+'::fresh-literal-inline-admission','exec'),scope)
    return scope['run'],Context.H(text.encode())


def run(output):
    raw,image,p,binding=Context.inputs();start=time.monotonic();rows=[]
    Context.save(output,binding,'admission',dict(passed=False),__file__);execute,observer=runner()
    with T.context():
        for target in(1,2,6,10,11,15):
            for address in(0xdff1,0xdff2):
                denied=[];retry=[]
                for code,obj in ((raw,p['before']),(image,p['after'])):
                    m=R.Bus(dict(T.W.Symbols.bundle(),raw=code));m.ram[4][address&8191]=0
                    a,_=execute(code,obj,target,True,True,m);assert a['PPU_reads']==0
                    m.ram[4][0x1ff1]=0x59;m.ram[4][0x1ff2]=11;m.ram[4][0x1ff0]=0
                    b,_=execute(code,obj,target,False,True,m);denied.append(a);retry.append(b)
                assert denied[0]==denied[1] and retry[0]==retry[1],(target,address)
                rows.append(dict(target=target,bad_header_address=address,physical_RAM_bank=4,
                    refusal_noPPUreads=True,complete_retry_exact=True))
                Context.save(output,binding,'admission',dict(passed=False,rows=rows),__file__)
                print('LITERAL_INLINE_ADMISSION_CASE',target,hex(address),flush=True)
    assert len(rows)==12;Context.finish(raw,binding)
    Context.save(output,binding,'admission',dict(passed=True,rows=rows,instantiated_runner_SHA256=observer,
        both_images_use_shared_Fetch_mode=True,full_public_state_equal=True,seconds=round(time.monotonic()-start,3)),__file__)
    print('LITERAL_INLINE_ADMISSION',len(rows),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
