from run_celeste_regression_1214 import C,R,controller
import sys
def main():
    raw=R.B.ROM.read_bytes()
    image,z=C.build(raw)
    data=bytearray(image)
    for b in map(int,sys.argv[1:]):
        a=16+b*8192
        data[a:a+8192]=raw[a:a+8192]
    image=bytes(data)
    target,script=R.B.SHARED/'candidate.nes',R.B.SHARED/'controller.lua'
    idle=script.read_bytes()
    assert target.read_bytes()==raw and idle.startswith(b'-- Shared Mesen queue idle.')
    names=[''.join(chr(v+48) if v<10 else chr(v+55) if v<36 else ' ' for v in r['name']).rstrip() for r in R.Menu.read_rows(raw)]
    t=controller(image,names,True)
    t=t.replace("for i,name in ipairs(heroes)do","for i=1,14 do local name=heroes[i]")
    t=t.replace("..' frame='..frame","..' frame='..frame..' pc='..string.format('%04x',emu.getState()['cpu.pc'])..' E='..(emu.convertAddress(0xe000).address//8192)..' A='..(emu.convertAddress(0xa000).address//8192)..' C='..(emu.convertAddress(0xc000).address//8192)")
    try:
        target.write_bytes(image)
        print(R.native(script,target,image,t)['results'][-1])
    finally:
        target.write_bytes(raw)
        script.write_bytes(idle)
if __name__=='__main__':main()
