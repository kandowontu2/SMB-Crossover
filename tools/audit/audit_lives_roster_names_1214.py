"""Prepare the current101-name/lives publisher inventory, without ROM mutation.

The canonical display spellings come from actual compiled Select-cycle VRAM
commands, not the shorter legacy status strings. This is source preparation;
it does not certify a rendered lives screen or change gameplay.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from py65.devices.mpu6502 import MPU
from unittest.mock import patch

import run_global_opening_lag_1129 as Current
from check_tmnt_render_oa import address,location

H=lambda value:sha256(value).hexdigest()
ROOT=Path(__file__).resolve().parents[2]
ROM=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
SOURCES=(
    'src/screen_render.s','src/characters.s','src/character_select.s',
    'src/full_roster_menu.s','src/x5_menu_ui.s','src/roll_dispatch.s',
    'src/new_roster_dispatch.s','src/protoman_cold.s','src/roll_core.s',
    'src/celeste_mario_host.s','src/smb2_roster_hud_v5.s',
)
PUBLIC=(
    'WriteGameText','CrossoverPatchStatusName','DrawPlayer_Intermediate',
    'DisplayIntermediate','QueueSelection','QueueSelectName',
    'DrawSelectionPreview','X5PortraitRender','RlNameDispatch',
    'RlPortraitDispatch','NrStatusName','FmQueueName','ProtoStatusName',
    'CmHostStatusName','CmHostPortraitRender','MenuPreviewBudget',
    'PnHudTextCancel','GameText','TopStatusBarLine','WorldLivesDisplay',
    'CharacterNamesPrefix','CharacterNames',
)
SIZES=dict(imp=1,acc=1,imm=2,zpg=2,zpx=2,zpy=2,inx=2,iny=2,rel=2,abs=3,abx=3,aby=3,ind=3)


def review(raw):
    producer=Current.Cadence.Previous
    roster=producer.roster(raw)
    assert len(roster)==101
    b=producer.Authority.scoped_load(producer.Authority.AUTHORITY)
    b=dict(b,raw=raw)
    rows=[]
    for name,row in sorted(roster.items(),key=lambda item:(item[1]['slot'],item[1]['cycle'])):
        assert name==row['name'] and len(name)<=16
        rows.append(dict(name=name,raw=row['raw'],slot=row['slot'],select_cycle=row['cycle'],
            variants=row['variants'],identity_checks=row['checks'],name_tiles=len(name),
            fits_existing_HUD7=len(name)<=7,fits_current_name_to_WORLD_gap15=len(name)<=15,
            menu_command_tiles=16,canonical_source='Actual compiled menu VRAM at2328'))
    symbols={}
    for name in PUBLIC:
        if name not in b['syms']:
            symbols[name]=dict(linked_symbol_available=False);continue
        pc=address(b,name)
        if 'seg'not in b['syms'][name]:
            symbols[name]=dict(PC=pc,linked_symbol_available=True);continue
        at=location(b,name)
        symbols[name]=dict(PC=pc,file_offset=at,physical_PRG=(at-16)//8192,
            current_head16=raw[at:at+16].hex(),linked_symbol_available=True)
        if raw[at]==0x4c:
            target=int.from_bytes(raw[at+1:at+3],'little')
            if target>>13==pc>>13:
                cursor=target;decoded=[];bank=(at-16)//8192
                for _ in range(36):
                    pos=16+bank*8192+(cursor&8191);op=raw[pos];mn,mode=MPU.disassemble[op];n=SIZES[mode]
                    value=int.from_bytes(raw[pos+1:pos+n],'little')if n>1 else None
                    decoded.append(dict(PC=cursor,bytes=raw[pos:pos+n].hex(),mnemonic=mn,mode=mode,operand=value))
                    cursor+=n
                    if mn in('RTS','RTI','JMP','BRK','???'):break
                symbols[name]['actual_initial_direct_JMP']=dict(target=target,physical_PRG=bank,instructions=decoded)
    source_bindings={name:H((ROOT/name).read_bytes())for name in SOURCES}
    return dict(prepared=True,ROM_SHA256=H(raw),source_only=True,Mesen=False,ROM_files=0,
        gameplay_mutations=0,source_SHA256=H(Path(__file__).read_bytes()),
        roster_entries=len(rows),canonical_name_source='Actual current compiled menu/Select cycles. No external spelling changes invented.',
        rows=rows,longest_name_tiles=max(row['name_tiles']for row in rows),
        longest_names=[row['name']for row in rows if row['name_tiles']==max(r['name_tiles']for r in rows)],
        exceed_HUD7=[row['name']for row in rows if not row['fits_existing_HUD7']],
        exceed_current_HUD15=[row['name']for row in rows if not row['fits_current_name_to_WORLD_gap15']],
        publishers=symbols,
        layout=dict(menu_name_PPU=0x2328,menu_name_tiles=16,
            current_top_name_PPU=0x2043,current_top_name_tiles=7,
            current_top_text_command_bytes=40,current_top_text_including_terminator=41,
            proposed_appended_full_name_command_bytes=19,
            proposed_top_text_including_terminator=60,
            native_WORLD_PPU=0x2052,current_name_start_column=3,
            contiguous_name_capacity_before_WORLD=15,
            full16_name_option=dict(PPU=0x2042,start_column=2,end_column=17,pixels=128),
            root_spaced17_name_option=dict(PPU=0x2041,start_column=1,name_tiles=16,
                explicit_trailing_space_column=17,payload_tiles=17,total_command_bytes=20,
                top_text_including_terminator=61,layout_decision_pending=True),
            lives_body_native_initial_X=96,lives_body_native_initial_Y=88,
            lives_body_position_convention='Native sprite origin before each owner portrait translation; not the final OAM bounding box.'),
        source_call_chains=dict(
            lives='DisplayIntermediate -> MoveAllSpritesOffscreen -> DrawPlayer_Intermediate -> X5PortraitRender -> WriteGameText(A1)',
            top_name='WriteGameText(A0) -> CrossoverPatchStatusName. Current direct-JMP redirects are recorded from installed bytes; legacy source continues through RlNameDispatch/owner status-name chain.',
            selection='QueueSelection -> QueueSelectName; selection preview separately enters DrawPlayer_Intermediate/X5PortraitRender',
            lifetime='Owner portrait publication and top text publication are separate producers; preserving one does not establish the other.'),
        constraints=[
            'Existing owner status-name handlers commonly return immediately for A!=0; lives text usesA1.',
            'Existing7-tile labels abbreviate many menu names and cannot satisfy exact complete-name consistency.',
            'A16-tile full name at2042 fits before existing WORLD at2052; actual owner HUD/health overlays and text packet budgets still need qualification.',
            'Do not infer cold portrait readiness from a canonical menu name or a nonzero OAM count.',
            'Menu identity mapping must remain valid for gameplay, alternates, death/retry, transitions and two-player owner switches before reusing it as a global name source.',
            'Canonical name publication must suppress or override all owner name writes after the final text producer; merely calling it before legacy owner handlers is insufficient.',
            'Current66-byte CrossoverPatchStatusName envelope has reused non-EA tail logic; it is not a free48-byte padding lease.',
        ],source_bindings=source_bindings,
        funding_preparation=dict(granted=False,
            preferred_data='Reuse actual compiled16-tile QueueSelectName/FmQueueName canonical strings; no duplicate101-row name table.',
            inspect_legacy_prefix='CharacterNamesPrefix49bytes belongs to non-expanded status-text source; require current byte/read closure before any reuse.',
            possible_retirement='ProtoStatusName private abbreviated code/data may fund a global producer only after all existing consumers are rerouted and its private table read closure is proved.',
            occupied_envelope='CrossoverPatchStatusName66-byte body is already shared with current native guards. Preserve it unless exact owners are deliberately relocated.'),
        next_validation='After root boot fix: capture each genuine lives-screen OAM/CHR/palette and top-name publication; compare exact101 menu/HUD/lives names and per-owner sprite pixels/bounds. No native result is claimed here.')


def text_probes(raw,inventory):
    import qualify_empty_actor_music_m0_1214 as Fixture
    F=Fixture;T,N=F.T,F.N
    producer=Current.Cadence.Previous
    b=dict(producer.Authority.scoped_load(producer.Authority.AUTHORITY),raw=raw)
    prefix=inventory['publishers']['CharacterNamesPrefix']['PC']
    class TextBus(F.P.Bus64):
        def __init__(self,*args,**kwargs):self.prefix_watch=False;self.prefix_reads=[];super().__init__(*args,**kwargs)
        def __getitem__(self,at):
            if self.prefix_watch and isinstance(at,int)and 0x8000<=at<=0xffff:
                tag=self.rawtags[(at-0x8000)//8192]
                if tag==0x83 and prefix&8191<=at&8191<(prefix&8191)+49:self.prefix_reads.append(at)
            return super().__getitem__(at)
    def glyphs(values):return ''.join(str(v)if v<10 else chr(v+55)if v<36 else' 'if v==36 else f'<{v:02X}>'for v in values)
    rows=[]
    with T.context(),patch.object(T.W,'ControllerBus',TextBus),patch.object(N,'NesMPU',F.CurrentAuditCPU),patch.object(T.Q.P.O.UI.F,'NesMPU',F.CurrentAuditCPU),patch.object(producer.Census.I.UI.N,'Bus',TextBus),patch.object(producer.Census.I.UI.F,'NesMPU',F.CurrentAuditCPU):
        for row in inventory['rows']:
            m=producer.Census.I.UI.seed(b,row['slot'])
            assert isinstance(m,TextBus)
            for _ in range(row['select_cycle']):producer.Census.I.UI.key(m,32)
            assert N.get(m,'SelectedCharacter')==row['raw']
            for check in row['identity_checks']:assert m[check['address']]==check['value']
            N.put(m,OperMode=1,NumberOfPlayers=0,CurrentPlayer=0,FamilyMainCommit=1,
                NmiDisable=255,VRAM_Buffer1_Offset=0,WorldNumber=0,LevelNumber=0,NumberofLives=2)
            m.prefix_watch=True
            N.invoke(m,'WriteGameText',a=0)
            m.prefix_watch=False
            at=address(b,'VRAM_Buffer1');packet=bytes(m[at:at+85]);cursor=0;name=None;cells=None
            while cursor+3<len(packet)and packet[cursor]:
                hi,lo,control=packet[cursor:cursor+3];count=control&63
                if(hi,lo)==(0x20,0x43):
                    assert not control&64
                    cells=list(packet[cursor+3:cursor+3+count]);name=glyphs(cells).rstrip()
                cursor+=3+(1 if control&64 else count)
            assert name is not None,(row['name'],'Native top-name packet absent',packet.hex())
            rows.append(dict(name=row['name'],actual_native_A0_name=name,
                actual_native_A0_glyphs=cells,invalid_name_glyphs=[value for value in cells if value>36],
                exact_canonical_match=name==row['name'],legacy_prefix_reads=len(m.prefix_reads),
                text_command_bytes=cursor,fixture='Actual menu-selected owner, direct nativeWriteGameTextA0, oneplayer. This is not a lives/gameplay render.'))
    return dict(passed=True,source_only=True,cases=len(rows),rows=rows,
        exact_canonical_matches=sum(row['exact_canonical_match']for row in rows),
        invalid_name_glyph_rows=[row['name']for row in rows if row['invalid_name_glyphs']],
        legacy_prefix_total_reads=sum(row['legacy_prefix_reads']for row in rows),
        funding_granted=False,scope='Finite current nativeA0 status producer in menu-selected owner contexts; no all-warm/header/lives/name-consumer closure or lease grant.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--probe-native-text',action='store_true')
    args=parser.parse_args();raw=ROM.read_bytes();q=review(raw)
    if args.probe_native_text:q['native_A0_text_probes']=text_probes(raw,q)
    target=args.output/'receipt.json';aggregate=json.loads(target.read_bytes())
    aggregate['lives_roster_names_source_inventory_1214']=q
    target.write_text(json.dumps(aggregate,separators=(',',':'))+'\n')
    print('LIVES_NAME_INVENTORY '+json.dumps(dict(prepared=q['prepared'],entries=q['roster_entries'],
        longest_tiles=q['longest_name_tiles'],longest=q['longest_names'],HUD7_overflow=len(q['exceed_HUD7']),
        HUD15_overflow=q['exceed_current_HUD15'],publisher_count=len(q['publishers'])),separators=(',',':')),flush=True)


if __name__=='__main__':main()
