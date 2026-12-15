"""Force Thomas's existing late A1 palette through native black-UI setup.

An18B same-size call-site replacement consumes no new space. The native
setup calls the same owning colors service and the following DEC repays its
sole screen-task increment. Update the existing full-payload cookie to5.
"""
from pathlib import Path
from hashlib import sha256
import argparse,json
import compose_lives_ready_1215 as Ready

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()
START,SIZE,COOKIE=1048592+426*1024,6144,702649
SITE=1485818
OLD=bytes.fromhex('8d6a01a9558d6c01a9b78d6d01a9d5205a01')
NEW=bytes.fromhex('a9c78d6c01a9b28d6d01a983205a01ce3f07')


def inputs():
    folder=ROOT/'build/thomas-current-lifts-1102-v2/sideoutputs'
    kernels=list(folder.glob('*-kernel.bin'));states=list(folder.glob('*-state.bin'))
    assert len(kernels)==len(states)==1
    kernel,state=kernels[0].read_bytes(),states[0].read_bytes();assert len(kernel)==len(state)==8192
    return kernel[SIZE:],state,dict(kernel_tail_source=str(kernels[0].relative_to(ROOT)),kernel_tail_SHA256=H(kernel[SIZE:]),
        state_source=str(states[0].relative_to(ROOT)),state_SHA256=H(state))


def digest(kernel,version,tail,state):return bytes((167,10,64,version))+sha256(kernel+tail+state).digest()[:12]


def ownership(raw):
    raw=bytes(raw);tail,state,binding=inputs();kernel=raw[START:START+SIZE];site=SITE-START;actual=kernel[site:site+18]
    assert len(OLD)==len(NEW)==18 and actual in(OLD,NEW)
    version=4 if actual==OLD else 5
    assert raw[COOKIE:COOKIE+16]==digest(kernel,version,tail,state),('Current complete Thomas payload/cookie',version)
    assert raw[START+SIZE:START+8192]==state[4096:6144]
    assert kernel.count(actual)==1
    # Bind the full current A1 gate and original completion restores around
    # this precise source-authored status call. No name/table relocation.
    assert kernel[site-7:site]==bytes.fromhex('c01ed0258cae04')
    assert kernel[site+18:site+21][0]==0x4c
    source=ROOT/'tools/reference/thomas_cache_host_1031_v6.s';text=source.read_text()
    assert 'cmp #1\n bne StatusDone\n cpy #30\n bne StatusDone\n sty VRAM_Buffer1_Offset\n Far ThColors,jsr'in text
    return dict(passed=True,source=str(source.relative_to(ROOT)),source_SHA256=H(source.read_bytes()),
        existing_kernel_CHR=[426,432],site_file_offset=SITE,site_kernel_CPU=0xa000+site,bytes=18,
        kernel_SHA256=H(kernel),cookie_file_offset=COOKIE,cookie=raw[COOKIE:COOKIE+16].hex(),cookie_version=version,
        original_A1_gate_X_message_and_Y30=True,owning_status_wrapper_preserves_AXYP=True,
        original_unused_A_argument_store_removed=True,decoded_length_and_all_other_kernel_bytes_unchanged=True,**binding)


def transform(raw,reverse=False):
    raw=bytes(raw);ownership(raw);tail,state,_=inputs();before,after=(NEW,OLD)if reverse else(OLD,NEW)
    if raw[SITE:SITE+18]==after:return raw
    assert raw[SITE:SITE+18]==before
    out=bytearray(raw);out[SITE:SITE+18]=after
    out[COOKIE:COOKIE+16]=digest(bytes(out[START:START+SIZE]),4 if reverse else 5,tail,state)
    changed={i for i,(a,b)in enumerate(zip(raw,out))if a!=b}
    assert changed<=set(range(SITE,SITE+18))|set(range(COOKIE,COOKIE+16))
    return bytes(out)


def compose(raw):return transform(raw)
def inverse(raw,expected_parent=None):
    result=transform(raw,True)
    if expected_parent is not None:assert H(result)==expected_parent
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=Ready.Parent.P.ROM.read_bytes();image=compose(raw)
    assert inverse(image,H(raw))==raw and compose(image)==image and inverse(raw)==raw
    q=dict(passed=True,source_only=True,source_qualified=False,native_qualified=False,Mesen=False,ROM_files=0,
        source_SHA256=H(Path(__file__).read_bytes()),parent_SHA256=H(raw),candidate_SHA256=H(image),binding=ownership(raw),
        new_cookie=ownership(image)['cookie'],changed_source_site=[SITE,OLD.hex(),NEW.hex()],
        changed_bytes=sum(a!=b for a,b in zip(raw,image)),new_code_bytes=0,new_RAM=0,new_CHR=0,
        scope='Normal authenticated Thomas lateA1/Y30. Queue size is unchanged; universal background becomes0F, P0 remains27,30,0F. Ordinary constructors, movement, ability/music callbacks, assets and all other roles remain exact. Actual caller/NMI/stage proof is pending.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Thomas_late_lives_palette_component_1215']=q
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n');print('THOMAS_LATE_PALETTE_COMPONENT',H(image),flush=True)


if __name__=='__main__':main()
