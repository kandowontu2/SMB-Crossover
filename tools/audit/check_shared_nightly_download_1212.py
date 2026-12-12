"""Read the public tester link without cookies and compare its ROM bytes."""
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/shared-nightly-download-1212/receipt.json'
FILE_ID='1B0E83IyBxbL-jfQm5_-cTYsmdlNlfs19'
SOURCE=Path('C:/Users/kando/Downloads/SMB-Crossover-Latest-WIP-MMC5.nes')
URL='https://drive.google.com/uc?export=download&id='+FILE_ID
SHA=lambda b:hashlib.sha256(b).hexdigest()


def main():
    before=SOURCE.read_bytes()
    q=dict(passed=False,authenticated=False,source=str(SOURCE),file_id=FILE_ID,view_url='https://drive.google.com/file/d/'+FILE_ID+'/view',
           url=URL,installed_SHA256=SHA(before),expected_bytes=len(before),outputs=0)
    try:
        with urllib.request.urlopen(URL,timeout=30)as response:
            value=response.read(2_097_169)
            q.update(http_status=response.status,final_URL=response.url,response_bytes=len(value),response_SHA256=SHA(value))
        assert value==before==SOURCE.read_bytes(),(q.get('http_status'),len(value),value[:64])
        q['passed']=True
    except BaseException as e:
        q['failure']=repr(e)[:400]
        raise
    finally:
        OUT.parent.mkdir(parents=True,exist_ok=True)
        OUT.write_text(json.dumps(q,separators=(',',':'))+'\n')
        print(q)


if __name__=='__main__':main()
