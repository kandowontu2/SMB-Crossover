"""Seal exact completed shared-fetch source gates for root native binding."""
from pathlib import Path
from hashlib import sha256
import argparse,json
import qualify_music_shared_fetch_1221 as Base
import qualify_music_shared_fetch_context_1221 as Context
import qualify_music_shared_fetch_admission_1221 as Admission

C,S,Pin=Base.C,Base.S,Base.Pin
H=lambda b:sha256(b).hexdigest()
REQUIRED={'finite','recipe','runtime','token','admission','start-BURNS','start-MINI','start-JAY','start-STEVE'}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args()
    raw,_,_=S.Profile.current();image=C.compose(raw);p=C.program();path=a.output/'receipt.json';outer=json.loads(path.read_bytes());q=outer[Base.KEY]
    assert q['parent_SHA256']==H(raw)and q['candidate_SHA256']==H(image)
    assert set(q['stages'])==REQUIRED and all(v['passed']is True for v in q['stages'].values())
    assert q['composer_SHA256']==H(Path(C.__file__).read_bytes())and q['qualifier_SHA256']==H(Path(Base.__file__).read_bytes())
    for name in REQUIRED-{'finite','recipe','runtime'}:
        observed=Admission if name=='admission'else Context
        assert q['stages'][name]['observed_qualifier_SHA256']==H(Path(observed.__file__).read_bytes())
    at,old,new=p['source_record'];record=dict(offset=at,before_hex=old.hex(),after_hex=new.hex())
    assert q['stages']['recipe']['source_record']==record and len(old)==len(new)==512
    modules=(C,S,S.Profile,S.Token,S.Token.Reader,S.Token.Reader.L,S.Token.Reader.L.W,
        S.Token.Reader.L.W.Routes,S.Token.Reader.L.W.Routes.S,S.Token.Reader.L.W.Routes.S.M,Base,Context,Admission)
    sources={}
    for module in modules:
        source=Path(module.__file__).resolve();sources[source.relative_to(Pin.ROOT).as_posix()]=H(source.read_bytes())
    source=Path(__file__).resolve();sources[source.relative_to(Pin.ROOT).as_posix()]=H(source.read_bytes())
    q.update(qualified=True,gate_schema_version=1,required_stages=sorted(REQUIRED),
        source_seal=dict(sources=sources,source_record=record,packet_before_SHA256=H(old),packet_after_SHA256=H(new),
            compiled_producer_output_exact=True,Pin_operational_not_compiled_dependency=True),
        context_qualifier_SHA256=H(Path(Context.__file__).read_bytes()),
        fault_retry_scope='Existing version/header admission refusal and complete cold retry; all inherited fullbootstrap/readback code literal. No generic payload-readback API or arbitrary physicalROM/malformedzero-fragment guarantee introduced.',
        interrupt_scope='Actual modified/private spans hardwareNMIoff and IRQI1; realIRQattempt masked. Actual normalNMI at reenable after privateframes retired; no forcedNMI into half-loaded score.',
        native_qualified=False,installed=False)
    outer[Base.KEY]=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    target=Pin.ROOT/'docs/qa/music-shared-fetch-qualification-1221.json';target.write_text(json.dumps(q,separators=(',',':'))+'\n')
    print('MUSIC_SHARED_SOURCE_SEALED',H(raw),H(image),H(target.read_bytes()),len(sources),flush=True)


if __name__=='__main__':main()
