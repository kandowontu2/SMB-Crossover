"""Correct actor5/theme1 identity and original encoded scratch semantics.

The earlier clock audit and its actor0/theme6 assumption stay frozen.
Static assembly/current-byte binding only; no CPU or native execution.
"""
from pathlib import Path
from hashlib import sha256
from unittest.mock import patch
import argparse,json
import audit_hogan_music_clock_1225 as Prior

ROOT=Prior.ROOT;H=lambda b:sha256(b).hexdigest()
KEY='Music_Hogan_current_identity_and_latch_1225'
FROZEN_SOURCE='46a2a385433bcd477400f4208a3d1f344ffb93c4c635a432f0cb714003c2a0a4'
FROZEN_PROOF='2dc1e1860b05bf16ee3757af791649eba74e93ec582bdca443e19b5c26256cb3'


def run(output):
    assert H(Path(Prior.__file__).read_bytes())==FROZEN_SOURCE
    W=Prior.W;raw=(Path.home()/'Downloads/SMB-Crossover-Latest-WIP-MMC5.nes').read_bytes();assert H(raw)==Prior.Plan.PIN
    path=output/'receipt.json';d=json.loads(path.read_bytes());compact=lambda v:json.dumps(v,separators=(',',':')).encode()
    old=d[Prior.KEY];assert H(compact(old))==FROZEN_PROOF and old['Hogan_ground_theme']==6
    frozen={k:H(compact(v))for k,v in d.items()if k!=KEY}
    names=W.NAMES;themes=W.THEMES
    assert names==('TED DIBIASE','BAM BAM BIGELOW','HONKY TONK MAN','RANDY SAVAGE','ANDRE THE GIANT','HULK HOGAN')
    assert tuple(themes)==(6,7,4,2,5,1)
    actor=names.index('HULK HOGAN');theme=themes[actor];assert actor==5 and theme==1
    bundle=W.First.Extent.Imported.P.W.Symbols.bundle();addr=W.First.Extent.Imported.P.W.address
    definitions={n:addr(bundle,n)for n in W.First.SYMS};definitions['OriginalThemes']=W.TABLE
    defs='\n'.join(f'{n}=${v:04x}'for n,v in definitions.items())
    obj=W.First.Extent.Imported.Asm.assemble(defs+'\n'+W.SOURCE,dict(W.First.SLOTS,ENTRY=(0xbfb1,71)))
    a1=raw[W.DATA:W.DATA+8192]
    for name,code in obj['images'].items():
        pc=0xa077 if name=='PICK' else 0xbfb1;assert a1[pc-0xa000:pc-0xa000+len(code)]==code
    table=a1[W.TABLE-0xa000:W.TABLE-0xa000+6];assert table==bytes(themes)
    z=obj['symbols'];rows=obj['instructions']
    read_actor=[r for r in rows if r['op']=='LDX'and r.get('operand')==0xc02b];assert len(read_actor)==1
    read_theme=[r for r in rows if r['op']=='LDA'and r['mode']=='abx'and r.get('operand')==W.TABLE];assert len(read_theme)==1
    compare=[r for r in rows if r['op']=='CMP'and r.get('operand')==0xbfa7];assert len(compare)==1
    init_flag=[r for r in rows if r['op']=='LDA'and r.get('operand')==0xbfaa];assert len(init_flag)==1
    original=W.Packet.source_program();oz=original['symbols'];code=original['image'];ops=original['instructions']
    assert oz['WfAudioScratch']==0xbfa7
    # Original InitTrack transformation is current immutable code; only the
    # reviewed ENTRY/PICK/table edits occupy its otherwise separate slots.
    first,last=oz['WfAudio_E249'],oz['WfAudio_E297']
    assert a1[first-0xa000:last-0xa000]==code[first-0xa000:last-0xa000]
    part=[r for r in ops if first<=r['pc']<last]
    def at(n):return oz['WfAudio_'+n]
    assert [(r['op'],r['mode'],r.get('operand'))for r in part if at('E263')<=r['pc']<=at('E267')]==[
        ('TYA','imp',None),('ASL','acc',None),('ASL','acc',None),('ASL','acc',None),('STA','abs',0xbfa8)]
    assert [(r['op'],r['mode'],r.get('operand'))for r in part if at('E288')<=r['pc']<=at('E28C')]==[
        ('LDY','abs',0xbfa8),('INY','imp',None),('INY','imp',None),('STY','abs',0xbfa8)]
    assert any(r['pc']==at('E292')and r['op']=='CPX'and r['operand']==16 for r in part)
    assert any(r['pc']==at('E252')and r['op']=='STA'and r['operand']==0xbfaa for r in part)
    q=dict(schema='hogan-current-identity-and-latch-1225/v1',passed=True,static_only=True,CPU_executions=0,Mesen=False,ROM_files=0,installed=False,
        source_SHA256=H(Path(__file__).read_bytes()),current_ROM_SHA256=H(raw),
        superseded_claim=dict(key=Prior.KEY,subtree_SHA256=FROZEN_PROOF,source_SHA256=FROZEN_SOURCE,wrong_field='Hogan_ground_theme=6 assumed actor0; actualHogan isactor5. Earlier source/key remainliteral.'),
        source_order_binding=dict(names=list(names),themes=list(themes),Hogan_actor=actor,Hogan_theme=theme,
            order_source=str(Path(W.First.Audit.__file__).relative_to(ROOT)),order_source_SHA256=H(Path(W.First.Audit.__file__).read_bytes())),
        actual_compiled_selector=dict(actor_read=read_actor[0],theme_read=read_theme[0],latch_compare=compare[0],
            table_CPU_half_open=[W.TABLE,W.TABLE+6],table_file_half_open=[W.DATA+W.TABLE-0xa000,W.DATA+W.TABLE-0xa000+6],table_hex=table.hex(),
            actor5_read_address=0xa7b1,actor5_literal=1,current_PICK32_SHA256=H(obj['images']['PICK']),current_ENTRY71_SHA256=H(obj['images']['ENTRY'])),
        correct_memory_mapping=dict(code='WRAM1 A000..<C000 during native entry/queue read; physicalWorkRam offset8192+(CPU&1FFF).',
            raw_theme_latch=dict(CPU=0xbfa7,physical_WRAM=1,physical_offset=8192+0x1fa7),
            encoded_request=dict(CPU=0xbfa8,physical_WRAM=1,physical_offset=8192+0x1fa8),
            tempo_initialized=dict(CPU=0xbfaa,physical_WRAM=1,physical_offset=8192+0x1faa),
            actor=dict(CPU=0xc02b,physical_WRAM=2,physical_offset=2*8192+0x2b),channels=dict(CPU=[0xc500,0xc5c0],physical_WRAM=2)),
        initialization_predicate=dict(read=init_flag[0],source='LDA BFAA / BNE WfReady. BFAA is the original driver tempo byte set by InitTrack, used as a nonzero ready predicate, not a boolean. Native value3 is valid nonzero.',
            original_tempo_store_PC=at('E252')),
        encoded_BFA8=dict(formula='InitTrack inputr -> threeASL ->8r, then4channel iterations eachadd2 andstoreY, final8r+8. Decode (BFA8>>3)-1 foradmittedthemes. BFA8 is not a rawtheme latch after InitTrack.',
            initial_encoding_half_open=[at('E263'),at('E269')],per_channel_increment_half_open=[at('E288'),at('E28E')],
            channel_loop_bound=16,channel_X_step=4,native16_decodes_to_theme=1,InitTrack_code_half_open=[first,last],InitTrack_SHA256=H(a1[first-0xa000:last-0xa000])),
        supplied_native_input=dict(provenance='Root retained failed native observer; no source state manufactured or nativevalueignored.',
            latch_bytes=[1,16,2,3,115,132,0,16,164,4],actor=5,active_music_channel_bytes=[144,144,144,144],queue=1,
            interpretation='Raw latch1, encodedrequest16→theme1, tempo3→initialized, actor5→tabletheme1. Request1 takesgroundselector withoutincrementingactorindex. CMP1==latch1 definesZ1; nonzeromusicchannels selecttick andsuppressInitTrack.'),
        root_native_assertion='Require actor==5, request==1, BFA7==1, BFA8==16, BFAA!=0 andactivechannels atcue; no newInitTrackafterTask11. Retainentry/tickordinal/init history/all4absoluteNMIpackets/images/stageframe equality. This corrects expectedidentity, not anignore or loosened mappingcheck.',
        remaining='Root owns corrected native rerun/retention. No nativepass is claimed here; failed theme6 assertion and physicalinput remainliteral.')
    with patch.object(Prior.Store,'KEY',KEY):Prior.Store.save(path,q)
    after=json.loads(path.read_bytes());assert {k:H(compact(v))for k,v in after.items()if k!=KEY}==frozen
    assert H(Path(Prior.__file__).read_bytes())==FROZEN_SOURCE
    print('HOGAN_IDENTITY_LATCH',H(compact(q)),q['source_SHA256'],flush=True)


if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--output',required=True,type=Path);run(a.parse_args().output)
