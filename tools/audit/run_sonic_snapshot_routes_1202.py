"""Root-only Sonic/ Super Sonic smoke and full1-1→1-2 native routes.

The frozen1122 gameplay bodies and assertions are reused unchanged. Current
symbols and the authenticated84cf/d737 packet supply all hook/RAM bindings;
no historical ROM proposal or dependency reconstruction is invoked. Native
execution reuses/restores Root's existing two-file slot and writes no captures.
--check-only compiles both routes for both images/forms without native access.
"""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
from unittest.mock import patch

import compose_shared_sonic_snapshot_activation_1202 as C
import compose_sonic_original_contact_1122 as Contact
import check_shared_callback_joint_1130 as J
import run_shared_source_candidate_1202 as Generic
import run_sonic_original_full11_1122 as Full

W, Smoke = J.W, Full.Smoke
R, ROM, SHARED = Full.R, Full.ROM, Full.SHARED
FORMS = Full.FORMS
ROUTES = ('smoke', 'full')
H = lambda data: sha256(data).hexdigest()


@lru_cache(maxsize=2)
def body(route):
    assert route in ROUTES
    assert H(Path(Smoke.__file__).read_bytes()) == Full.SMOKE_RUNNER_SHA
    assert H(Smoke.LUA.read_bytes()) == Full.SMOKE_LUA_SHA
    return Full.body() if route == 'full' else Smoke.LUA.read_text(encoding='utf-8')


def required_fields(text):
    fields = set(re.findall(r"\br\(\s*['\"]([A-Za-z0-9_]+)['\"]", text))
    for lo, hi in re.findall(r"\bpos\(\s*['\"]([A-Za-z0-9_]+)['\"],\s*['\"]([A-Za-z0-9_]+)['\"]", text):
        fields.update((lo, hi))
    return fields


def loaded(raw, pc, size):
    if 0xa000 <= pc and pc+size <= 0xc000:
        return C.kernel(raw)[pc-0xa000:pc-0xa000+size]
    for start, page in ((0xd000,328),(0xd400,333),(0xd800,334)):
        if start <= pc and pc+size <= start+1024:
            return C.page(raw,page)[pc-start:pc-start+size]
    raise AssertionError(('Outside authenticated packet', hex(pc), size))


@lru_cache(maxsize=2)
def packet_contract(raw):
    digest = H(C.payload(raw)); assert digest in C.PACKET_HASHES
    variant = C.PACKET_HASHES.index(digest)
    C.guard(raw, reverse=bool(variant))
    meta = C.page(raw,328)
    assert meta[0x100] == 0x4c and meta[0x121:0x124] == bytes.fromhex('4c7cd3')
    main = int.from_bytes(meta[0x101:0x103], 'little')
    ctor = int.from_bytes(meta[0x03a:0x03c], 'little')
    assert (main,ctor) == (0xbd7a,0xbebb)
    assert loaded(raw,0xbdb8,6) == bytes.fromhex('20bbbead1ac1')
    assert loaded(raw,0xbbb0,3) == bytes.fromhex('adb4c0')
    assert loaded(raw,0xbfd2,14) == bytes.fromhex('2086952c30c010034cccd14cbed1')
    assert loaded(raw,0xd2e9,12) == bytes.fromhex('a50fc908f0034c86954cd2bf')
    assert loaded(raw,0xd0ec,16) == bytes.fromhex('8d6a01a93a8d6c01a9af8d6d01a9884c5a01')[:16]
    contact = Contact.program()['images']['BODY'].ljust(132,b'\xff')
    assert loaded(raw,0xd37c,132) == contact, 'Current original spin-contact implementation'
    _, roll = Full.Wall.program()
    resume = Full.Air.recovery(roll)
    assert loaded(raw,Full.Slow.RESUME_PC,len(resume)) == resume
    # The spin leaf deliberately enters StnE, after inventory/Piranha setup.
    # Its ID allowlist0/1/6 excludes the skipped Piranha special case.
    b = dict(W.Symbols.bundle(),raw=raw)
    names = ('StnE','ChkToStunEnemies','SetupFloateyNumber','Enemy_State',
             'Enemy_ID','Square1SoundQueue')
    values = {name:W.address(b,name) for name in names}
    assert values['StnE'] == 0x9b04
    source = (R/'src/collision.s').read_text(encoding='utf-8')
    start, end = source.index('StnE:'), source.index('ExHCF:')
    tail = source[start:end]+'ExHCF: rts\n'
    definitions = '\n'.join(f'{n} = ${v:04x}' for n,v in values.items() if n != 'StnE')
    definitions += '\nHammerBro = 5\nGoomba = 6\nSfx_EnemySmack = 8\n'
    assembly_tail = re.sub(r'%([01]+)',lambda m:'$'+format(int(m[1],2),'x'),tail)
    assembled = Contact.Motion.assemble(definitions+'\n.segment "TAIL"\n'+assembly_tail,
                                       {'TAIL':(values['StnE'],64)})['images']['TAIL']
    at = W.location(b,'StnE')
    assert raw[at:at+len(assembled)] == assembled
    assert bytes.fromhex('20049b') in contact and bytes.fromhex('20f59a') not in contact
    return dict(packet_SHA256=digest,cookie=C.COOKIES[variant].hex(),main=main,ctor=ctor,
        spin=dict(private_PC=0xd37c,native_PC=values['StnE'],native_bytes=len(assembled),
                  native_source_tail_SHA256=H(tail.encode()),
                  semantics='Original ChkToStunEnemies/state20/popup/EnemySmack tail; intentional StnE entry, ID0/1/6 only'),
        original_Restore_SaveSMC=True,original_roll_resume_source=True)


@lru_cache(maxsize=8)
def bindings(raw, form, route='full'):
    assert form in FORMS and route in ROUTES
    contract = packet_contract(raw)
    b = dict(W.Symbols.bundle(),raw=raw)
    source = body(route)
    fields = required_fields(source)
    ram = {name:W.address(b,name) for name in sorted(fields)}
    assert all(0 <= at < 65536 for at in ram.values())
    hooks = {}
    def native(name, symbol, size=32):
        pc, at = W.address(b,symbol), W.location(b,symbol)
        tag = ((at-16)//8192)|128
        assert at == 16+(tag&127)*8192+(pc&8191)
        hooks[name] = dict(pc=pc,tag=tag,offset=at-16,hex=raw[at:at+size].hex(),
            bank_SHA256=H(raw[16+(tag&127)*8192:16+((tag&127)+1)*8192]))
    def private(name,pc,tag,size=32):
        code=loaded(raw,pc,size); assert len(code)==size
        hooks[name]=dict(pc=pc,tag=tag,offset=tag*8192+(pc&8191),hex=code.hex())
    native('GameLoop','GameLoop')
    assert (hooks['GameLoop']['tag'],hooks['GameLoop']['pc']) == (0xfe,0x82d9)
    private('SonicHostMain',contract['main'],3)
    private('SonicHostConstruct',contract['ctor'],3)
    private('OriginalFrame',0xbbb0,3)
    if route=='full':
        native('FlagpoleCollision','FlagpoleCollision')
        native('KillPlayer','KillPlayer')
        native('NativeSpinDefeat','StnE',contract['spin']['native_bytes'])
        private('MetaFeet',0xbfd2,3,14)
        private('SceneFeet',0xd2e9,2,12)
        private('MetaDeath',0xd0ec,2,16)
        private('ResumeRunning',Full.Slow.RESUME_PC,2,16)
        private('SpinContact',0xd37c,2,132)
    name, select = ('SONIC',3) if form=='sonic' else ('SUPER SONIC',4)
    row = Generic.Current.Cadence.Previous.roster(raw)[name]
    assert (row['slot'],row['cycle'],row['raw']) == (25,select,43)
    return dict(form=form,name=name,select=select,CHR=C.CHR,ram=ram,hooks=hooks,
        sha=H(raw),cookie=contract['cookie'],run_kind=route,
        fatal={'KillPlayer':True,'MetaDeath':True} if route=='full' else {},
        current_packet_contract=contract)


def controller(raw, form='sonic', route='full'):
    return 'local SONIC_CONFIG='+Smoke.value(bindings(raw,form,route))+'\n'+body(route)


def validate(raw,image):
    from check_ff_stdout_controller_source_1110 import LuaRuntime,DLL,DLL_SHA
    assert H(DLL.read_bytes())==DLL_SHA
    runtime=LuaRuntime(); records=[]
    for code in dict.fromkeys((raw,image)):
        for route in ROUTES:
            source=body(route)
            executable='\n'.join(line.split('--',1)[0] for line in source.splitlines())
            assert not re.search(r'\bio\s*[.:]|\bemu\s*[.:]\s*(?:write|save|load)|os\s*\.\s*(?:execute|remove|rename)',executable)
            for form in FORMS:
                q=bindings(code,form,route);text=controller(code,form,route)
                assert required_fields(source)<=q['ram'].keys()
                runtime.compile(text)
                records.append(dict(ROM=H(code),form=form,route=route,script_SHA256=H(text.encode()),
                    bytes=len(text.encode()),fields=len(q['ram']),hooks={name:[h['tag'],h['pc']]for name,h in q['hooks'].items()}))
    return dict(passed=True,source_compile_only=True,Mesen=False,outputs=0,
        source_SHA256=H(Path(__file__).read_bytes()),controllers=records,
        body_SHA256={route:H(body(route).encode()) for route in ROUTES},
        assertions_inputs_and_gameplay_body_unchanged=True,
        spin_contract=packet_contract(image)['spin'],
        scope='Current authenticated hooks/fields and Lua compile only; Root must run native flag/castle/1-2 lifecycle for both forms')


def native(raw,image,*,downloads=False,route='full',forms=FORMS,trial_only=False):
    """Root invocation only; retain the shared ROM/script exactly in finally."""
    from nightly_patch_guard_v1 import check
    from mesen_session_guard_v1 import require_free_workspace
    from run_stdout_mesen_1110 import run
    target,script=SHARED/'candidate.nes',SHARED/'controller.lua'
    assert set(SHARED.iterdir())=={target,script} and target.read_bytes()==raw
    guard=check(ROM);assert guard['ROM_sha256']==H(raw) and not guard['matching_patch_files']
    require_free_workspace(R,ROM,allow_interactive=True)
    original=script.read_bytes()
    try:
        for form in forms:
            launches=(('Downloads',raw,ROM),) if downloads else (
                (('trial',image,target),) if trial_only else (('baseline',raw,ROM),('trial',image,target)))
            for label,code,path in launches:
                if path==target:target.write_bytes(code)
                checked=check(path)
                assert checked['ROM_sha256']==H(code) and not checked['matching_patch_files']
                text=controller(code,form,route);script.write_bytes(text.encode())
                result=run(script,path,SHARED/'capture',H(code),240,
                           extra_env={'SMB_STDOUT_IMAGES':'0'},long_no_capture=True)
                print('SONIC CURRENT ROUTE '+json.dumps(dict(version=label,form=form,route=route,
                    ROM=H(code),adapter_SHA256=H(Path(__file__).read_bytes()),
                    script_SHA256=result['script_SHA256'],receipt_SHA256=result['receipt_SHA256'],
                    receipt=result['receipt']),separators=(',',':')),flush=True)
                assert result['passed'] and result['outputs_written']==0 and not result['images'],result['receipt']
    finally:
        target.write_bytes(raw);script.write_bytes(original)
        assert target.read_bytes()==ROM.read_bytes()==raw and check(ROM)==guard
        assert set(SHARED.iterdir())=={target,script}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component',required=True)
    parser.add_argument('--proof',required=True,type=Path)
    parser.add_argument('--downloads',action='store_true')
    parser.add_argument('--trial-only',action='store_true')
    parser.add_argument('--route',choices=ROUTES,default='full')
    parser.add_argument('--form',choices=(*FORMS,'both'),default='both')
    parser.add_argument('--check-only',action='store_true')
    args=parser.parse_args()
    raw,image=Generic.prepare(args.component,args.proof,args.downloads)
    def deny(*a,**kw):raise AssertionError('Compile-only validation attempted output/process')
    with patch.object(Path,'write_bytes',deny),patch.object(Path,'write_text',deny),patch('subprocess.Popen',deny):
        proof=validate(raw,image)
    if args.check_only:print(json.dumps(proof,separators=(',',':')),flush=True);return
    native(raw,image,downloads=args.downloads,route=args.route,
           forms=FORMS if args.form=='both' else (args.form,),trial_only=args.trial_only)


if __name__=='__main__':main()
