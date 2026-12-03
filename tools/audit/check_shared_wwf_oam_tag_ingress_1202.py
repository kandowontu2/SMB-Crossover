"""Source/packet ingress review of the 165-byte WWF LateCore rewrite.

This does not replace the owning checker’s OAM-writer, callback or ISR proof.
In particular, an observed busy Main is not a universal normal-NMI exclusion.
"""
from hashlib import sha256
from pathlib import Path
import re

import compose_shared_wwf_oam_tag_skip_1202 as C
import check_shared_ff_side_transport_1202 as Tables

ROOT = Path(__file__).resolve().parents[2]
H = lambda b: sha256(b).hexdigest()


def qualify(raw, candidate=None):
    raw = bytes(raw)
    assert H(raw) == C.PARENT
    parts = C.packet(raw)
    assert tuple(H(p) for p in parts) == C.PACKET_HASHES
    image = C.compose(raw)
    if candidate is not None:
        assert bytes(candidate) == image
    assert C.inverse(image) == raw
    assert H(image) == '0e777c854e40877cbdc5098088dff4d90b94a67d13d7b0445281d1ddd6401d4a'
    source = (ROOT/'tools/reference/wwf_hogan_palette_v4.s').read_text()
    body = source.split('WfP1LateCore:\n',1)[1].split('.segment "WF_RUNTIME_A"',1)[0]
    body = body.replace(' jne LateDone',' beq Consume\n jmp LateDone\nConsume:')
    body = body.replace('Sprite_Data+2','$0202')
    body = re.sub(r'(?m)^(\w+):',r'\1:\n',body)
    fields = dict(WfP1Epoch=0xdeb4,WfP1RestoreAttributes=0xdecb,WfP1Visible=0xdeb7,
        Sprite_Data=0x200,WfP1Choice=0xdeb6,VRAM_Buffer1_Offset=0x4ae,
        WfP1Turn=0xdeb5,WfP1MakePacket=0xbbad,WfP1PublishPacket=0xbc06)
    for name,value in fields.items():
        body = re.sub(r'\b'+name+r'\b',f'${value:04x}',body)
    old,labels = C.Assembly.Asm.assemble(body,C.START)
    assert old == C.OLD == parts[1][0x1f20:0x1fc5]
    new,newlabels = C.program()
    assert labels['Consume'] == 0xdf2a and newlabels['Consume'] == 0xdf28
    assert labels['PaintOwn'] == newlabels['PaintOwn'] == 0xdfa0
    assert labels['ClearTag'] == newlabels['ClearTag'] == 0xdfac
    assert labels['LateDone'] == newlabels['LateDone'] == 0xdfc4
    assert old[7:10] == bytes.fromhex('4cc4df') and new[7] == 0x60
    # The entry RTS replaces only an invalid-epoch tail JMP+RTS. No caller
    # may enter the moved body; its internal branches are assembler-relocated.
    low,high = 0xdf28,0xdf91
    scans = []
    for number,chunk in enumerate(parts[:3]):
        near = []; words = []
        for i in range(len(chunk)-2):
            target = chunk[i+1] | chunk[i+2]<<8
            if low <= target < high and chunk[i] in (0x20,0x4c,0x6c):
                near.append(i)
            if low <= (chunk[i] | chunk[i+1]<<8) < high:
                words.append(i)
        assert not near and not words,(number,near,words)
        scans.append(dict(packet=number,near=[],literal_words=[]))
    public = raw[Tables.off(79,0xa000):Tables.off(79,0xa000)+8192]
    for row in range(144):
        index = public[0x1975+row]
        target = public[0x18e5+row] | public[0x1a05+index]<<8
        assert not low <= target < high
    get = lambda bank,pc,n: raw[Tables.off(bank,pc):Tables.off(bank,pc)+n]
    # Same-numeric native-E0 C-window loader calls/readers never view RAM2:
    # WF_ROM_C remains mapped while WfLoadRosterMeta maps only A to RAM2.
    assert get(96,0xbf26,3) == get(96,0xbf58,3) == bytes.fromhex('2062df')
    assert get(96,0xbf11,3) == bytes.fromhex('bd92df')
    loader = (ROOT/'tools/reference/wwf_roster_cold_v1.s').read_text()
    meta = loader.split('WfLoadRosterMeta:\n',1)[1].split('WfMetaSource:',1)[0]
    assert loader.split('WfLoadRosterMeta:',1)[0].endswith('.segment "WF_ROM_C"\n')
    assert 'sta CurrentBank\n sta $5115' in meta
    assert 'sta CurrentBankC' not in meta and '$5116' not in meta
    # Retained actual owning entry: SaveRuntime, full AuthC2, HostReadyA7,
    # JSR DF20, then RuntimeReturnOriginal. Its absolute call does not move.
    assert get(96,0xba34,18) == bytes.fromhex('2079a9900dad29ddc9a7d0062020df4c41b9')
    late = source.split('WfP1LateDispatch:\n',1)[1].split('InvalidLate:',1)[0]
    assert 'SaveRuntime\n jsr WfAuthC2' in late
    assert 'lda WfHostReady\n cmp #$a7\n bne InvalidLate\n jsr WfP1LateCore' in late
    # Current shared-tail factoring is a real source forwarding path, not a
    # contiguous three-immediate far-call macro. Keep its unchanged ancestry.
    assert get(62,0xb3e8,13) == bytes.fromhex('adf77f2012ae8d6a01a9e8d0e3')
    paths = ('tools/audit/check_shared_wwf_oam_tag_ingress_1202.py',
        'tools/audit/compose_shared_wwf_oam_tag_skip_1202.py',
        'tools/audit/check_shared_ff_side_transport_1202.py',
        'tools/audit/inspect_shared_header_pair_1130.py',
        'tools/reference/wwf_hogan_palette_v4.s',
        'tools/reference/wwf_roster_cold_v1.s',
        'tools/reference/wwf_first_hogan_owner_v2.s',
        'tools/reference/wwf_hogan_runtime_v13.s',
        'tools/audit/compose_ff_heartbeat_1130.py')
    return dict(passed=True,source_CPU_only=True,Mesen=False,output_files=0,
        parent_SHA256=H(raw),candidate_SHA256=H(image),original_source_rebuilt_bytes=165,
        old_source_SHA256=H(old),private_source_packets=scans,public144_interior_targets=[],
        preserved_internal_entry='RAM2:DF20; nativeE0:BA40 JSR after full AuthC2 and HostReadyA7',
        moved_body=[0xdf28,0xdf91],unchanged_downstream_labels=[0xdfa0,0xdfac,0xdfc4],
        invalid_epoch_tail='Original JMP DFC4/RTS becomes local RTS: same AXYP/SP, 2 bytes funded.',
        native_E0_C_loader_aliases='DF62/DF92 are same-native-C loader code/data, A maps RAM2.',
        normal_ready_NMI_exclusion_proved=False,
        bindings={p:H((ROOT/p).read_bytes()) for p in paths},
        scope='WWF source-owned packet/public entry graph and retained native owning gate. No arbitrary corrupt pointers or same-address-other-family admission. OAM writer closure and normal/busy NMI behavior belong to the owning checker; the single observed busy Main does not exclude normal-ready public ABI tests.')


qualify_ingress = qualify
