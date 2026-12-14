"""Share one WRAM4 decoder. Only split archives need a different byte reader."""
import json
import compose_arthur_music_1214 as A
import component_split_music_1214 as S

PIN='9b40ce9360bd06c427f22e6909ad607c2a4db06993d1e666ebffb0d3bdac5859'
OUT=S.ROOT/'build/shared-decode-1214'

def share(src):
    # Every non-Sunny load refreshes DC00-DDFF before dispatch. Patch only
    # the four JSR operands for split archives. Keep the hot loop unchanged.
    prefix,tail=src.split('\nOldDecode:')
    body,split=tail.split('\nDecode:')
    assert body.count('jsr $d9e1')==split.count('jsr Fetch')==4
    assert prefix.count('Extended:\n pha')==1
    stores=''
    for i in range(4):
        body=body.replace(' jsr $d9e1',f'ReadSite{i}:\n jsr Reader',1)
    body=body.replace('jsr Reader','jsr $d9e1')
    for off,part in [(1,'<'),(2,'>')]:
        stores+=f' lda #{part}Fetch\n'
        stores+=''.join(f' sta ReadSite{i}+{off}\n' for i in range(4))
    prefix=prefix.replace('Extended:\n pha\n','Extended:\n pha\n'+stores)
    return prefix+'\nDecode:\nOldDecode:'+body

def compare(image,transform=None):
    orig=S.assemble(extend=A.extend)
    new=S.assemble(extend=transform or (lambda src:share(A.extend(src))))
    assert len(new['images']['HOOK'])==len(orig['images']['HOOK'])
    for name in ('Game','Browser','ArthurEntry'):
        assert new['symbols'][name]==orig['symbols'][name]
    pos=S.M.off(14,S.START)
    hook=orig['images']['HOOK']
    assert image[pos:pos+len(hook)]==hook
    assert image[S.EXT:S.EXT+512]==orig['images']['EXT'].ljust(512,b'\0')
    def execute(obj):
        payload=obj['images']['EXT']
        data=bytearray(image)
        data[S.EXT:S.EXT+512]=payload.ljust(512,b'\0')
        m=S.D.Bus(bytes(data),image[S.CHR+743*1024:S.CHR+756*1024])
        list.__setitem__(m,slice(S.START,S.START+len(hook)),obj['images']['HOOK'])
        m.ram[4][0x1ff0:0x1ff4]=bytes([83,89,11,3])
        m.ram[5][:],m.ram[6][:]=S.originals(image)
        for target in (6,7,1,6,2,3,4,5,6,0):
            m.ppu_reads=0
            m.ppu_pages.clear()
            c=S.D.NesMPU(memory=m,pc=obj['symbols']['Route'])
            c.a=target
            c.sp=0xd7
            c.stPushWord(0x7aff)
            for _ in range(3000000):
                if c.pc==0x7b00:break
                assert m[c.pc],hex(c.pc)
                c.step()
            else:raise AssertionError(hex(c.pc))
            assert c.sp==0xd7 and m.low==0 and m.c==4
            assert m[0xdff0]==(S.TAGS+(90,71))[target]
            yield dict(target=target,pages=sorted(m.ppu_pages),reads=m.ppu_reads,
                       banks=[S.H(bytes(b)) for b in m.ram[:4]+m.ram[5:]],
                       resident=S.H(bytes(m.ram[4][:0x1c00]+m.ram[4][0x1e00:]))),c.processorCycles
    rows=[]
    for (a,t),(b,u) in zip(execute(orig),execute(new),strict=True):
        assert a==b,(a,b)
        print(a['target'],u-t,flush=True)
        rows.append(dict(a,cycle_delta=u-t))
    return dict(parent=S.H(image),old_size=len(orig['images']['EXT']),
                new_size=len(new['images']['EXT']),rows=rows)
if __name__=='__main__':
    image=S.ROM.read_bytes()
    assert S.H(image)==PIN
    report=compare(image)
    print(report['old_size'],report['new_size'])
    OUT.mkdir(exist_ok=True)
    (OUT/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
