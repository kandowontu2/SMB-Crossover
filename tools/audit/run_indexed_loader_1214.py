"""Mount only the installed streams, then compare all 68 menu selections."""
import indexed_music_loader_1214 as I
import run_cv3_regression_1214 as R
import sys
S=I.S
NAMES=()
def build(raw,obj=None):
    assert S.H(raw)==I.PIN
    if obj is None:obj=I.assemble([])
    old=S.assemble(extend=I.A.extend)
    image=bytearray(raw)
    for key,start,size in [('HOOK',S.M.off(14,S.START),S.END-S.START),('EXT',S.EXT,512)]:
        src=old['images'][key]
        dst=obj['images'][key]
        assert raw[start:start+len(src)]==src and len(dst)<=size
        image[start:start+max(len(src),len(dst))]=dst.ljust(len(src),b'\0')
    for bank,pc,key,step in [(14,0xa140,'ArthurEntry',1),(66,0xa778,'Browser',5),(66,0xa81b,'Game',5)]:
        pos=S.M.off(bank,pc)+1
        assert raw[pos]+256*raw[pos+step]==old['symbols'][key]
        image[pos],image[pos+step]=obj['symbols'][key].to_bytes(2,'little')
    assert len(image)==len(raw)
    return bytes(image),obj['symbols']
if __name__=='__main__':
    R.OUT=I.OUT
    R.main(sys.modules[__name__],68,True)
