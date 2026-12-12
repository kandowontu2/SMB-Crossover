"""Build the user's source in place while directing outputs to one bounded folder."""
from pathlib import Path
import hashlib
import json
import os
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SOURCE=Path('C:/Users/kando/Documents/ChatGPT/SNES Ports/upstream-nes')
ORIGINAL=Path("C:/NES/the stash/Celeste Mario's Zap & Dash Deluxe.nes")
OUT=ROOT/'build/celeste-original-source-1212'
H=lambda b:hashlib.sha256(b).hexdigest()


def main():
    sources=(SOURCE/'MG.65s',SOURCE/'asm6.exe',SOURCE/'src/BankM_MusicCoreKarmic.65s',SOURCE/'src/musicdata.65s')
    before={str(p):H(p.read_bytes())for p in sources}
    OUT.mkdir(parents=True,exist_ok=True)
    candidate=OUT/'reference.nes'
    labels=('MusicBankStart','songinit','m_play','song_bank','song_lo','song_hi','m_zp','v_bank',
            'clrvars','clrend','w7nclearstart','w7nclearend','initclr','initclrend',
            'v_eventflag','v_songflag','v_sfxflag','v_cursong','v_playflags')
    marker=b'CM-AUDIO-MAP'
    wrapper=OUT/'music-symbols.65s'
    wrapper.write_text('.include "'+(SOURCE/'MG.65s').as_posix()+'"\n.base $0000\n.db "CM-AUDIO-MAP"\n.dw '+
                       ','.join(labels)+'\n',encoding='utf8')
    q=dict(passed=False,reference_only=True,ROM_installed=False,source=str(SOURCE),
           source_SHA256=before,original_SHA256=H(ORIGINAL.read_bytes()),captures=0)
    try:
        run=subprocess.run([str(SOURCE/'asm6.exe'),str(wrapper),str(candidate)],
            cwd=SOURCE,capture_output=True,timeout=120,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt'else 0)
        q.update(returncode=run.returncode,stdout_tail=run.stdout.decode(errors='replace')[-1800:],
                 stderr_tail=run.stderr.decode(errors='replace')[-600:])
        assert run.returncode==0,q['stdout_tail']
        data=candidate.read_bytes()
        n=len(marker)+2*len(labels)
        assert data[-n:-n+len(marker)]==marker
        metadata=data[-n+len(marker):]
        q['music_symbols']={name:int.from_bytes(metadata[i*2:i*2+2],'little')for i,name in enumerate(labels)}
        data=data[:-n]
        candidate.write_bytes(data)
        assert data[:4]==b'NES\x1a'and len(data)<16_000_000
        q.update(candidate_SHA256=H(data),candidate_bytes=len(data),original_matches=data==ORIGINAL.read_bytes(),
                 unchanged_inputs=all(H(Path(p).read_bytes())==sha for p,sha in before.items()),
                 mapper=(data[6]>>4)|(data[7]&0xf0))
        assert q['unchanged_inputs']
        core=16+(q['music_symbols']['MusicBankStart']&127)*8192
        current=data[core:core+8192]
        original=ORIGINAL.read_bytes()
        q['music_core_file_half_open']=[core,core+8192]
        q['music_core_SHA256']=H(current)
        q['original_exact_music_core_offsets']=[at for at in range(16,len(original)-8191,8192)if original[at:at+8192]==current]
        s=q['music_symbols']
        songs=[]
        for index in range(60):
            tag=current[s['song_bank']-0x8000+index]
            pointer=current[s['song_lo']-0x8000+index]+256*current[s['song_hi']-0x8000+index]
            assert 0xa000<=pointer<0xc000 and tag&128,(index,tag,pointer)
            lo=16+(tag&127)*8192;blob=data[lo:lo+8192]
            assert len(blob)==8192
            songs.append(dict(logical_source_id=index,bank_tag=tag,header_PC=pointer,
                score_bank_SHA256=H(blob),exact_original_score_bank=original[lo:lo+8192]==blob))
        q['songs']=songs
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:500]
        raise
    finally:
        (OUT/'receipt.json').write_text(json.dumps(q,separators=(',',':'))+'\n')
        print(q)


if __name__=='__main__':main()
