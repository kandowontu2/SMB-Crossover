"""Reusable, stdout-only lag-NMI mapper-gap matrix for the shared combined image.

This is supplemental to the frozen NMI proof. It never edits a ROM or writes
an output. The caller must use the workspace bounded runner.
"""
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import check_shared_nmi_admission_1130 as Checks
import compose_shared_naked_tail_1130 as Tail

E,N,W,B=Checks.E,Checks.N,Checks.W,Checks.B
ROSTER={
    'BASS':(9,0),'MINI MARIO':(0,8),'SAMUS ARAN':(2,0),'MEGA MAN':(1,0),
    'ROGUE DAWN':(2,1),'FF FIGHTER':(21,0),'HULK HOGAN':(28,0),
    'SMB2 MARIO':(24,0),
}
WRONG_C=(1,3,215)
WRONG_A=162
H=lambda data:sha256(data).hexdigest()


def mapper_gap_pairs(parent,image,*,seeds=None,names=None):
    """Return aggregate proof for 8 identities x 3 hardware-map gaps.

    parent is exact0b731 or its canonical funding-only6d9d image. image must
    equal Nmi.compose(Tail.compose(0b731)). A seed is an actual completed
    ordinary Start/Main model of that identity; seeds may map names to either
    a parent model or a (parent,candidate) pair. Missing names are started
    through the existing real menu/controller helper and settled on the floor.

    Each fixture forks the same baseline seed into both ROMs, deliberately
    writes only the model's hardware A/C mappings, preserves software owners,
    then invokes the complete genuine lag NMI. There are no position, actor,
    health, music-image, queue, register-result or terrain grants.
    """
    Funding=Checks.C.Funding
    if H(parent)==Funding.PARENT:
        base=parent
    else:
        base=Funding.inverse(parent)
        assert H(base)==Funding.PARENT
    assert image==Checks.C.compose(Tail.compose(base)),'Exact combined component image'
    assert Checks.C.inverse(image)==Tail.compose(base)
    names=tuple(ROSTER if names is None else names)
    assert len(names)==len(set(names))and all(name in ROSTER for name in names)
    source={}if seeds is None else seeds
    original=B.main_step
    def startup(model,pad,trace=None):
        return original(model,pad,trace or E.Cold())
    rows=[];requested={}
    with patch.object(B,'main_step',startup),patch.dict(E.R.ROSTER,ROSTER):
        for name in names:
            seed=source.get(name)
            if seed is not None and not hasattr(seed,'rawtags'):
                assert len(seed)==2 and hasattr(seed[0],'rawtags'),('Seed pair',name)
                seed=seed[0]
            if seed is None:
                seed=E.R.start(parent,W.Symbols.bundle(),name)
            assert hasattr(seed,'rawtags')and seed.bundle['raw']==parent,('Parent seed image',name)
            assert N.get(seed,'GameEngineSubroutine')==8,('Live seed',name)
            dummy=N.NesMPU(memory=seed,pc=0x5b00)
            before_shadow=(seed[0x145],seed[0x7da1])
            requested[name]=dict(A=before_shadow[0],C=before_shadow[1])
            for wrongC in WRONG_C:
                models=[E.Shared.clone(dummy,payload).memory for payload in(parent,image)]
                for model in models:
                    model.raw_page(2,wrongC)
                    model.raw_page(1,WRONG_A)
                    assert(model[0x145],model[0x7da1])==before_shadow
                    assert tuple(model.rawtags[1:3])==(WRONG_A,wrongC)
                # paired_nmi compares complete final AXYP/SP, all meaningful
                # native/SMC/SRAM/private RAM, OAM, CHR mappings and ordered PPU.
                # Its ordered4000..4017/5000..5015 stream includes APU, DMA
                # requests and joypad writes. It executes actual lag-NMI code.
                saved=Checks.paired_nmi(models,('lag mapper-store gap',name,wrongC),lag=True)
                assert all((model[0x145],model[0x7da1])==before_shadow for model in models)
                rows.append(dict(name=name,initial_hardware_A=WRONG_A,
                    initial_hardware_C=wrongC,software_A=before_shadow[0],
                    software_C=before_shadow[1],source_NMI_cycles_saved=saved))
    return dict(passed=True,source_CPU_only=True,Mesen=False,outputs=0,
        parent_SHA256=H(parent),candidate_SHA256=H(image),cases=len(rows),
        names=list(names),hardware_C_cases=list(WRONG_C),hardware_A=WRONG_A,
        software_owners_preserved=True,complete_genuine_lag_NMI=True,
        full_native_private_SMC_OAM_CHR_and_ordered_APU_DMA_joypad_PPU_equal=True,
        rows=rows,requested_software_maps=requested,
        bindings={str(path):H(path.read_bytes())for path in(
            Path(__file__),Path(Checks.__file__),Path(Checks.C.__file__),Path(Tail.__file__))})

