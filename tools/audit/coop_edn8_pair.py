"""Check and pair the supplied N8 Pro mapper with the private co-op build."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import tempfile
from coop_expanded_gate import TARGET
from coop_expansion import PAGES

ROOT=Path.home()/'Documents'/'smb-planet'
SRC=ROOT/'build/exact/mmc5'
SUPPLIED=ROOT/'dist/Planet Mario MMC5 ANS Test 6'
RBF=SUPPLIED/'MMC5 exram CHR fix.rbf'
PIN='afc2453385247a8189109c409f3c78a88eff493ea7f840a79b50b340bf5fb943'
RECEIPT=Path('docs/qa/coop-edn8-bus.json')
H=lambda b:sha256(b).hexdigest()


def rtl():
    meta=json.loads((SRC/'build.json').read_text())
    assert meta['profile']=='mmc5'
    assert H(RBF.read_bytes())==meta['rbf_sha256']==PIN
    assert RBF.read_bytes()==(SRC/'005/output_files/top.rbf').read_bytes()
    for k,v in meta['sources'].items():assert H((SRC/k).read_bytes())==v,k
    assert H((SRC/'quartus.log').read_bytes())==meta['log_sha256']
    # Reuse the supplied simulation, adding the C window to its RAM
    # matrix and testing the precise UPPER/BG and sprite writes at reset.
    test=(SRC/'native-test/test.sv').read_text()
    before="wr(16'h5115,i);"
    assert test.count(before)==1
    test=test.replace(before,before+" wr(16'h5116,i);")
    test=test.replace('for(j=0;j<3;j=j+1) begin','for(j=0;j<4;j=j+1) begin',1)
    key="    for(i=0;i<128;i=i+1) begin"
    assert test.count(key)==1
    # Use the actual cartridge-facing RAM signals for every relocated byte.
    # The external SRAM is not emulated here. Internal ExRAM is read back.
    test=test.replace(key,"""
    wr(16'h5104,2);
    wr(16'h5102,2);wr(16'h5103,1);
    for(i=0;i<33;i=i+1) wr(16'h5d9c+i,i+64);
    for(j=0;j<3;j=j+1) begin
      wr(16'h5115,j==1?12:1);
      for(i=0;i<61;i=i+1) begin
        bus.cpu.addr=16'hbb89+i;bus.cpu.rw=j==1;#50;
        if(!result.srm.ce || result.prg.ce ||
           result.srm.addr[16:0]!==((j==1?12:1)*8192+16'h1b89+i))
          $fatal(1,"Quick address %d %d",j,i);
        if(j!=1 && (!result.srm.we || result.srm.oe)) $fatal(1,"Quick write %d",i);
        bus.cpu.rw=1;#50;
        if(!result.srm.oe || result.srm.we) $fatal(1,"Quick read %d",i);
      end
      for(i=0;i<33;i=i+1) begin
        bus.cpu.addr=16'h5d9c+i;bus.cpu.m2=1;#200;
        if(result.srm.ce || !result.map_cpu_oe || result.map_cpu_do!==i+64)
          $fatal(1,"ExRAM partner byte %d %d",j,i);
        bus.cpu.m2=0;#100;
      end
    end
    $display("PASS Quick RAM1 61 addresses, 33 P2 ExRAM bytes through RAM1/12/1");
"""+key)
    ppu=[]
    for page in PAGES:
        ppu.append(f"""
    wr(UPPER,{page>>8});
    wr(16'h5127,{page&255});
    wr(16'h512b,{page&255});
    for(i=0;i<1024;i=i+1) begin
        bus.ppu.addr=14'h1c00+i;#30;
        if(result.chr.addr[19:0]!==({page}*1024+i)) $fatal(1,"packet {page} offset %d",i);
    end
""")
    key="wr(16'h5101,3);"
    assert test.count(key)==1
    test=test.replace(key,key+"wr(16'h2000,32);wr(16'h2001,0);"+''.join(ppu)+
        '    $display("PASS co-op packet 6144 bytes, 16 RAM banks across 4 windows");')
    # The live sprite test keeps the original eight slots, then checks
    # every slot-7 bank as the co-op drawer would latch it for P2.
    key='    release dut.line_ctr;'
    assert test.count(key)==1
    test=test.replace(key,"""
    for(b=0;b<1024;b=b+1) begin
      wr(UPPER,b>>8);wr(16'h5127,b & 255);wr(UPPER,0);
      for(i=0;i<1024;i=i+1) begin
        bus.ppu.addr=14'h1c00+i;#3;
        if(result.chr.addr[19:0]!==b*1024+i) $fatal(1,"partner page %d byte %d",b,i);
      end
    end
    $display("PASS P2 pages=1024 bytes=1048576");
    wr(UPPER,0);wr(16'h5127,38);
"""+key)
    out=Path('build/coop-edn8-bus')
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        bench=Path(tmp)/'test.sv'
        exe=Path(tmp)/'test.vvp'
        bench.write_text(test)
        subprocess.run(['iverilog','-g2012','-s','bench','-o',exe,SRC/'rtl-test/buses.sv',
                    SRC/'005/map_005.sv',SRC/'005/snd_mmc5.sv',bench],check=True)
        result=subprocess.run(['vvp',exe],capture_output=True,text=True,timeout=120)
        print(result.stdout,result.stderr[-360:])
        assert result.returncode==0 and result.stdout.count('PASS')==5
    report=dict(passed=True,mapper_SHA256=PIN,source_count=len(meta['sources']),
        upstream=meta['upstream'],bench_SHA256=H(test.encode()),pages=list(PAGES),
        license_SHA256=H((SUPPLIED/'LICENSE.txt').read_bytes()),
        scope='RTL simulation against the sources matching the supplied mapper. 128 KiB SRM configured. Physical loader, board timing and real cartridge unverified.',
        observations=result.stdout.splitlines())
    RECEIPT.write_text(json.dumps(report,indent=2)+'\n')


def pair():
    data=json.loads(RECEIPT.read_text())
    image=TARGET.read_bytes()
    valid=json.loads(Path('docs/qa/coop-expanded-gate.json').read_text())
    accepted={valid['candidate_SHA256']}
    child=Path('docs/qa/coop-fleet-gate.json')
    if child.exists():
        from coop_fleet_gate import CHILD
        gate=json.loads(child.read_text())
        assert gate['parent_SHA256']==valid['candidate_SHA256']
        assert gate['candidate_SHA256']==CHILD and gate['mapper_SHA256']==PIN
        accepted.add(CHILD)
        quick=Path('docs/qa/coop-quick-gate.json')
        if quick.exists():
            from coop_quick_isolation import CHILD as QUICK
            repair=json.loads(quick.read_text())
            assert repair['parent_SHA256']==CHILD and repair['candidate_SHA256']==QUICK
            assert repair['mapper_SHA256']==PIN and repair['native']['doubles']['verified']==55
            accepted.add(QUICK)
    assert H(image) in accepted and image[10]==11
    assert data['passed'] and data['mapper_SHA256']==H(RBF.read_bytes())==PIN
    assert TARGET.parent.resolve()==Path.cwd()/'build/coop-physics'
    files={TARGET.with_suffix('.rbf'):RBF.read_bytes(),
           TARGET.with_name('LICENSE.txt'):(SUPPLIED/'LICENSE.txt').read_bytes()}
    assert H(files[TARGET.with_name('LICENSE.txt')])==data['license_SHA256']
    for dest,buf in files.items():
        assert not dest.is_symlink() and (not dest.exists() or dest.read_bytes()==buf)
    for dest,buf in files.items():
        if not dest.exists():dest.write_bytes(buf)
        assert dest.read_bytes()==buf
        print(dest,H(buf))


if __name__=='__main__':
    rtl()
