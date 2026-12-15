"""Read-only installed CF transaction/decoder binding and hot-leaf census.

No kernel edits, encoder, historical tree reconstruction, emulator or ROM
writer. The actual115BF38 caller executes its mounted current512B packet,
all three write/readback pairs, FF restore/readback and full cookie commit.
"""
from pathlib import Path
from unittest.mock import patch
from collections import Counter
import argparse,json,struct
import cf_zx02_stream_1214 as Stream
import compose_cf_resident_mount_1214 as Mount
import compose_cf_packed_tail_lag_1214 as Tail
import study_cf_main_hot_lag_1214 as Profile
import qualify_empty_actor_music_m0_1214 as Current

T,N,W=Profile.Main.T,Profile.Main.T.N,Profile.Main.T.W
H=Stream.H
AT=2006032


def bind(raw):
    archive=raw[AT:AT+15360];directory=tuple(tuple(r)for r in struct.iter_unpack('3B',archive[480:489]))
    prefix,labels,used=Stream.program(directory)
    assert prefix==archive[:512],'Current installed decoder must equal actual source emission'
    assert used==351
    # Reconstruct only the changed PRG fragments to invoke the original exact
    # whole-core preimage guard. This also binds unchanged admit/fail/publish.
    restored=Mount.inverse(raw);assert Mount.compose(restored)==raw
    recipe=json.loads((Path(__file__).resolve().parents[2]/'docs/qa/cf-packed-tail-lag-1214.json').read_bytes())['CF_packed_tail_recipe']
    assert recipe['source_SHA256']==H(Path(Tail.__file__).read_bytes())
    matching=[r for r in recipe['archives']if r['archive_SHA256']==H(archive)]
    assert len(matching)==1 and matching[0]['payload_SHA256']==recipe['candidate_payload_SHA256']
    assert all(raw[site:site+16].hex()==recipe['candidate_cookie']for site in Tail.COOKIE_SITES)
    return archive,labels,dict(parent_SHA256=H(raw),archive_SHA256=H(archive),kernel_SHA256=H(prefix),
        payload_SHA256=matching[0]['payload_SHA256'],cookie=recipe['candidate_cookie'],
        current_version=7,directory=directory,kernel_bytes=used,mounted_prefix=512,archive_capacity=15360,
        art950_958_SHA256=H(raw[AT+15360:AT+24576]),
        current_resident_mount_and_original_core_checkpoint_bound=True,
        source_SHA256={Path(p).name:H(Path(p).read_bytes())for p in(Stream.__file__,Mount.__file__,Tail.__file__)})


class Bus(Profile.Bus64):
    cf_profile=False


class CPU(Current.CurrentAuditCPU):
    def step(self):
        m=self.memory
        if not getattr(m,'cf_profile',False):return super().step()
        point=T.point(self);op=m[self.pc];labels=m.cf_labels
        while m.cf_stack and(point,self.sp)==m.cf_stack[-1]['return']:
            frame=m.cf_stack.pop();key=frame['key'];m.cf_inclusive[key]+=self.processorCycles-frame['begin']
        stage=None
        if m.rawtags[1]==2 and 0xa000<=self.pc<0xa200:
            stage=m.ram[2][Stream.BANK-Stream.ORIGIN]+1, bool(m.ram[2][Stream.MODE-Stream.ORIGIN]&128)
            m.cf_seen_stages.add(stage)
            if self.pc==labels['GetByte']:m.cf_byte_kinds[stage,self.x<128]+=1
            if self.pc==labels['PutByte']:
                m.cf_put_calls[stage,self.x<128]+=1;m.cf_put_lengths[stage,self.x<128,self.y]+=1
            if self.pc==labels['Store']:m.cf_stores[stage]+=1
            if self.pc==labels['Compare']:m.cf_compares[stage]+=1
        if op==0x20:
            target=m[self.pc+1]|m[self.pc+2]<<8
            name=m.cf_names.get(target)
            if name and m.rawtags[1]==2:
                key=(name,stage);m.cf_calls[key]+=1
                m.cf_stack.append(dict(key=key,begin=self.processorCycles,return_=((point[0],(self.pc+3)&65535),self.sp)))
                m.cf_stack[-1]['return']=m.cf_stack[-1].pop('return_')
        before=self.processorCycles;out=super().step();cycles=self.processorCycles-before
        m.cf_pc_cycles[point]+=cycles;m.cf_pc_hits[point]+=1
        if m.cf_stack:m.cf_exclusive[m.cf_stack[-1]['key']]+=cycles
        return out


def profile(raw,labels,binding):
    with T.context(),patch.object(N,'Bus',Bus),patch.object(W,'ControllerBus',Bus),patch.object(N,'NesMPU',CPU),patch.object(T.Q.P.O.UI.F,'NesMPU',CPU):
        m=N.fresh(dict(W.Symbols.bundle(),raw=raw));Mount.M.fields(m)
        N.put(m,SelectedCharacter=31,FmGroups=0,CurrentPlayer=0,PlayerStatus=0,PlayerSize=1,PlayerFacingDir=1,GamePauseStatus=0)
        m.cf_labels=labels;m.cf_names={labels[n]:n for n in('Run','GetByte','GetElias','EliasSkip','PutByte')}
        m.cf_pc_cycles=Counter();m.cf_pc_hits=Counter();m.cf_calls=Counter();m.cf_inclusive=Counter();m.cf_exclusive=Counter()
        m.cf_byte_kinds=Counter();m.cf_put_calls=Counter();m.cf_put_lengths=Counter();m.cf_stores=Counter();m.cf_compares=Counter();m.cf_seen_stages=set();m.cf_stack=[]
        Mount.M.clear(m);m.cf_profile=True;c=Mount.M.invoke(m,0xbf38,115);m.cf_profile=False
        assert c.p&1 and len(m.ram)==8 and not m.blocked
        payload=bytearray(b''.join(m.ram[1:4]));payload[8192+0x1fe0:8192+0x1ff0]=bytes(16)
        assert H(payload)==binding['payload_SHA256'],'Actual fully decoded/restored current private payload'
        assert bytes(m.ram[2][0x1fe0:0x1ff0]).hex()==binding['cookie']
        assert all(m.cf_stores[(bank,False)]==m.cf_compares[(bank,True)]==count for bank,count in((1,8192),(2,6912),(3,8192)))
        assert m.cf_seen_stages>={(b,v)for b in(1,2,3)for v in(False,True)}
        rows=[]
        for(name,stage),calls in m.cf_calls.items():
            rows.append(dict(name=name,stage=stage,calls=calls,inclusive=m.cf_inclusive[name,stage],exclusive=m.cf_exclusive[name,stage]))
        def shape(table):return[dict(stage=stage,history=history,count=n)for(stage,history),n in sorted(table.items())]
        codec_cycles=sum(n for(tag,pc),n in m.cf_pc_cycles.items()if tag==2 and 0xa000<=pc<0xa200)
        top=[dict(tag=tag,PC=pc,cycles=n,hits=m.cf_pc_hits[tag,pc])for(tag,pc),n in m.cf_pc_cycles.most_common(32)]
        output_bytes=sum(m.cf_stores.values())+sum(m.cf_compares.values());put_calls=sum(m.cf_put_calls.values())
        # Removing BITMode/branch from each byte while retaining one test per
        # run is a ceiling estimate before allocating any replacement code.
        mode_test_ceiling=7*sum(m.cf_stores.values())+6*sum(m.cf_compares.values())-7*put_calls
        return dict(passed=True,total_transaction_cycles=c.processorCycles,mounted_codec_cycles=codec_cycles,
            resident_transport_and_FF_cycles=c.processorCycles-codec_cycles,PPUDATA_reads=m.ppu_reads,
            complete_payload_and_cookie_exact=True,actual8bank_initialized_native_context=True,
            called_entry=[115,0xbf38],source_path='Actual resident CE93 mounts A2 A000, all three source streams run write then compare, resident restores/verifies1280FF before original full commit.',
            decoder_labels=labels,hot_heads=top,leaves=rows,
            source_and_history_GetByte=shape(m.cf_byte_kinds),PutByte_calls=shape(m.cf_put_calls),
            output_byte_operations=output_bytes,PutByte_runs=put_calls,
            PutByte_run_length_histogram=[dict(stage=stage,history=history,length=length,count=n)for(stage,history,length),n in sorted(m.cf_put_lengths.items())],
            concrete_proposal=dict(first='Keep the original GetByte/PPU wrap and Elias bit decoder. Dispatch write-versus-compare once per PutByte run, using separate bounded loop tails; preserve every source read, destination write/readback and error unwind.',
                mode_dispatch_savings_ceiling_cycles=mode_test_ceiling,
                second='Inline the history-byte fast path inside a history-only PutByte loop if the measured call overhead justifies its extra code; retain the original shared source-PPU reader for Elias and literals.',
                funding='Current mounted512B prefix has351B code, Directory atA1E0;129B owner-reserved code capacity remains before the directory. No archive/art/music allocation or new RAM is proposed.',
                qualification='Profile/proposal only. No replacement assembled, cartridge patch, speedup acceptance or delivery claim.'))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True,type=Path);a=ap.parse_args();raw=T.ROM.read_bytes()
    archive,labels,binding=bind(raw);q=dict(binding=binding,source_SHA256=H(Path(__file__).read_bytes()),source_only=True,Mesen=False,ROM_files=0)
    q.update(profile(raw,labels,binding));path=a.output/'receipt.json';outer=json.loads(path.read_bytes());outer['CF_current_cold_profile_1215']=q;path.write_text(json.dumps(outer,separators=(',',':'))+'\n')
    print('CF_COLD_PROFILE '+json.dumps({k:q[k]for k in('total_transaction_cycles','mounted_codec_cycles','resident_transport_and_FF_cycles','output_byte_operations','PutByte_runs','concrete_proposal')},separators=(',',':')),flush=True)


if __name__=='__main__':main()
