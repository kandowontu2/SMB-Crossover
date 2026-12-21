"""Pure carrier/token analysis of right-aligned in-place RAM6 staging."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import argparse,json
import study_music_page_wait_layout_1215 as L
import component_music_menu_packed_1213 as Menu

H=lambda b:sha256(b).hexdigest()
CHR=1048592


class Stream:
    def __init__(self,raw,lower=None,meta=None,index=None,linear=None):
        self.raw=raw;self.lower=list(lower or());self.meta=list(meta or());self.index=index;self.linear=linear
        self.pos=0;self.limit=0;self.base=0;self.bytes=[];self.fragments=[]
    def read(self):
        if self.linear is not None:
            at=CHR+self.linear;self.linear+=1
        else:
            if self.pos==self.limit:
                i=self.index;meta=self.meta[i];page=self.lower[i]+256*(meta&3);offset=(meta>>5)*256+(meta&28)*8
                at=CHR+page*1024+offset
                if i>=16:
                    length=self.raw[at]+256*self.raw[at+1];self.lower[i]=self.raw[at+2];self.meta[i]=self.raw[at+3];at+=4
                else:length=1024-offset;self.index+=1
                assert 0<length<=1024-(at-CHR-page*1024),(i,page,offset,length)
                self.base=at;self.pos=0;self.limit=length
                self.fragments.append(dict(index=i,page=page,offset=offset,payload_bytes=length))
            at=self.base+self.pos;self.pos+=1
        value=self.raw[at];self.bytes.append(value);return value


def decode(stream,bank):
    out=bytearray();observations=[];tokens=Counter()
    while len(out)<8192:
        token_at=len(stream.bytes);token=stream.read()
        if token<128:
            length=token+1;tokens['literal']+=1
            assert len(out)+length<=8192
            for _ in range(length):
                value=stream.read();observations.append((len(out),len(stream.bytes),token_at,'literal'));out.append(value)
        else:
            low=stream.read();distance=4096-(token&15)*256-low;length=(token>>4)-5
            if length==10:length=stream.read()or 256
            tokens['match']+=1
            assert 0<distance<=len(out)and len(out)+length<=8192,(bank,len(out),distance,length,token_at)
            for _ in range(length):
                observations.append((len(out),len(stream.bytes),token_at,'match'));out.append(out[-distance])
    return dict(SHA256=H(out),tokens=dict(tokens),observations=observations,encoded_end=len(stream.bytes))


def analyze(raw):
    _,_,obj=L.current_source(raw);z=obj['symbols'];ext=obj['images']['EXT'];aux=obj['images']['AUX']
    def take(label,count):
        pc=z[label];data=ext if pc>=0xda2c else aux;origin=0xda2c if pc>=0xda2c else 0xd767
        return list(data[pc-origin:pc-origin+count])
    lower=take('Lower',24);meta=take('Meta',24);starts=take('StreamStart',10)
    choices=L.W.Routes.C.choices(obj);names={}
    for name,row in L.Profile.R.Probe.I.Current.Cadence.Previous.roster(raw).items():
        values={0x6002:row['raw']};values.update({v['address']:v['value']for v in row['checks']})
        target=choices('Game',values)
        if target is not None:
            names.setdefault(target,[]).append(name)
    rows=[]
    for tag in(1,3,4,5,*[i+6 for i,v in enumerate(starts)if v&128]):
        if tag>=6:stream=Stream(raw,lower,meta,starts[tag-6]&127)
        else:stream=Stream(raw,linear=(308 if tag==1 else 476)*1024)
        first=decode(stream,5)
        if tag in(3,4,5):
            page=(225,230,233)[tag-3]+256;skip=(2,0,2)[tag-3]*256+(169,35,58)[tag-3]
            stream.linear=page*1024+skip
        second=decode(stream,6);length=len(stream.bytes);start=8192-length
        gaps=[start+consumed-position for position,consumed,_,_ in second['observations']]
        minimum=min(gaps);index=gaps.index(minimum);position,consumed,token_at,kind=second['observations'][index]
        rows.append(dict(tag=tag,names=names.get(tag,[]),encoded_bytes=length,first_bank_encoded_bytes=first['encoded_end'],
            second_bank_encoded_bytes=length-first['encoded_end'],fits_RAM6_8192=length<=8192,right_aligned_start=start,
            output_SHA256=[first['SHA256'],second['SHA256']],tokens=[first['tokens'],second['tokens']],
            second_bank_checked_positions=len(gaps),minimum_unread_gap=minimum,strict_no_unread_overwrite=minimum>0,
            worst=dict(destination_offset=position,total_encoded_consumed=consumed,next_unread_offset=start+consumed,
                token_start=token_at,kind=kind),fragments=stream.fragments,encoded_SHA256=H(bytes(stream.bytes))))
    return rows


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    raw=L.Profile.Sunny.ROM.read_bytes();rows=analyze(raw)
    result=dict(pure_data_analysis=True,implementation=False,new_grant=False,mounted=False,Mesen=False,ROM_files=0,
        parent_SHA256=H(raw),source_SHA256=H(Path(__file__).read_bytes()),rows=rows,
        scope='All generic native byte-LZ two-bank directories, including four legacy contiguous layouts. Sunny tag0 uses a different sentinel codec and is excluded.',
        checked_output_positions=sum(r['second_bank_checked_positions']for r in rows),
        criterion='For every second-bank write at offsetd, d <8192-totalEncoded+consumedBytes. Consumed includes token/header/literal bytes fetched before that write; carrier links are stripped.',
        remaining='Staging invalid-cache ownership/first-bank admission, exact parser/validator bounds, transport and visible yield caller/PPU/audio/native qualification. No installability claim.')
    path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['Music_RAM6_staging_1215']=result
    path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    (L.Profile.C.ROOT/'docs/qa/music-ram6-staging-1215.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print('RAM6_STAGING',[(r['tag'],r['names'],r['encoded_bytes'],r['minimum_unread_gap'])for r in rows],flush=True)


if __name__=='__main__':main()
