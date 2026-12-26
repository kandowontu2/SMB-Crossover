"""Retain the two compact canonical-art diagnostics before further work."""
from pathlib import Path
from hashlib import sha256
import json

ROOT=Path(__file__).resolve().parents[2]
H=lambda b:sha256(b).hexdigest()


def main():
    p=ROOT/'build/bgm-dpad-current-1225/receipt.json';q=json.loads(p.read_bytes())
    out=dict(report='LegacyBGMavatarscorruptafterexpandedpreviews',installed_SHA256=q['legacy_after_expanded']['ROM_SHA256'],
        source_SHA256=H(Path(__file__).read_bytes()),source_receipt_SHA256=H(p.read_bytes()),
        affected_report=['Bill','Bass','Sophia','Simon','Scrooge','Samus','Ryu','Rygar','Pit','Mega Man','Mario and Luigi','Link','Lance'],
        fresh=q['legacy_canonical_diagnostic'],after_expanded=q['legacy_after_expanded'],
        finding='Legacyroute0omitscanonicalFmNativePrepare. NativeafterMini/Celeste retainsmode82,upper2,Wide1andguestwindows701..703; Mario maps530instead14,Mega576instead53.',
        status='Reproduced; source-only funded repair under qualification. No fix for this report installed yet.',
        previous_tests_scope='576Dpadcheckscoverraster/chrome;56targetedtransitionscovercontinuity/OAM. Neither provesalllegacyartcanonicalafterexpandedhistory.')
    (ROOT/'docs/qa/bgm-legacy-corruption-1225.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
    print('LEGACY_DIAGNOSTIC_RETAINED',out['installed_SHA256'],flush=True)


if __name__=='__main__':main()
