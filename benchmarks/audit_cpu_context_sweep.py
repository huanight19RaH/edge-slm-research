"""Recompute M3 CPU evidence from the immutable compressed raw export, without extraction."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import statistics
import tarfile

from benchmarks.cpu_observation import active_pinned_cores


def audit(archive):
    expected='3aecd74417d8d7bb77f79813d3e2e48b96c1af199965fb0ce446e4808681429d'
    digest=hashlib.sha256(Path(archive).read_bytes()).hexdigest()
    if digest!=expected:raise ValueError('Immutable export checksum mismatch')
    rows=[];inventory=[]
    with tarfile.open(archive) as raw:
        def blob(name):return raw.extractfile('m3_cpu_context_v1/'+name).read()
        def data(name):return json.loads(blob(name))
        def lines(name):return [json.loads(line) for line in blob(name).decode().splitlines() if line.strip()]
        receipt=data('sweep_receipt.json')
        assert receipt['status']=='COMPLETED'
        assert [c['input_tokens'] for c in receipt['cases']]==[512,1024,2048,4096]
        for member in raw.getmembers():
            if member.isfile():
                content=raw.extractfile(member).read()
                inventory.append({'path':member.name,'bytes':len(content),'sha256':hashlib.sha256(content).hexdigest()})
        for case in receipt['cases']:
            p=case['input_tokens'];c=p+128;base=f'input_{p}/'
            assert case['status']=='COMPLETED' and case['exit_code']==0 and case['context_tokens']==c
            profile=data(base+'frequency_profile.json')
            assert profile['restored'] is True and profile['restore_errors']==[] and profile['cap_khz']==1200000
            assert profile['before']=={'policy0':{'scaling_min_freq':1800000,'scaling_max_freq':1800000},
                                      'policy4':{'scaling_min_freq':408000,'scaling_max_freq':2256000},
                                      'policy6':{'scaling_min_freq':408000,'scaling_max_freq':2256000}}
            assert all(v['scaling_max_freq']==1200000 for v in profile['applied'].values())
            ambient=lines(f'input_{p}.ambient.jsonl')
            assert ambient and max(x['system_used_bytes'] for x in ambient)<=6500000000
            assert max(x['thermal_c'] for x in ambient)<80
            for quant in ('Q4_K_M','Q8_0'):
                directory=base+quant+'/'
                config=data(directory+'configuration.json');records=data(directory+'results.json')
                assert config['input_tokens']==p and config['runtime_context_tokens']==c
                assert len(config['prompt']['token_ids'])==p
                pinned=Path(__file__).resolve().parents[1]/'datasets/m3_inputs_20261209'/case['file']
                assert hashlib.sha256(pinned.read_bytes()).hexdigest()==case['sha256']
                assert config['prompt']==json.loads(pinned.read_text(encoding='utf-8'))
                assert config['model']['source_revision']==receipt['source_revision']
                assert 'commit e38ea71' in config['runtime_version'] and 'aarch64' in config['runtime_version']
                expected_model={'Q4_K_M':'ae06d8ef12ad18a927cfa1667110f3311a8833518a937158ce16c26324808885',
                                'Q8_0':'0c3a409bf4b3dc0c0c0b93aa774584effe716d398047fd8fa1a0fd53ddd1a3c2'}
                assert config['model']['sha256']==expected_model[quant]
                cmd=config['command']
                for flag,value in (('--threads','8'),('--threads-batch','8'),('--poll','0'),
                                   ('--poll-batch','0'),('--cpu-strict','1'),('--cpu-strict-batch','1'),
                                   ('--cpu-mask','ff'),('--cpu-mask-batch','ff'),('--ctx-size',str(c))):
                    assert cmd[cmd.index(flag)+1]==value
                assert config['generation_parameters']=={'n_predict':128,'temperature':0,'seed':42,
                        'repeat_penalty':1.1,'cache_prompt':False,'ignore_eos':True,'return_tokens':True}
                log=blob(directory+'server.log').decode(errors='replace')
                slots=sorted(set(map(int,re.findall(r'n_ctx_slot = (\d+)',log))))
                assert len(slots)==1 and slots[0]>=c
                assert len(records)==6
                measured=[];all_samples=[]
                for i,record in enumerate(records):
                    assert record['index']==i and record['is_warmup'] is (i==0) and record['status']=='ok'
                    events=lines(directory+record['source_event_file'])
                    token_events=[e for e in events if e['payload'].get('tokens')]
                    assert len(token_events)==128 and all(len(e['payload']['tokens'])==1 for e in token_events)
                    final=events[-1]['payload']
                    assert final['stop'] is True and final['truncated'] is False and final['stop_type']=='limit'
                    assert final['tokens_evaluated']==p and final['tokens_predicted']==128
                    assert final['timings']['cache_n']==0 and final['timings']['prompt_n']==p
                    assert final['timings']['predicted_n']==128
                    assert abs(record['ttft_ms']-token_events[0]['arrival_ms'])<1e-6
                    observations=data(directory+f'cpu-observations-{i:02}.json')
                    assert active_pinned_cores(observations)==list(range(8))
                    samples=data(directory+f'telemetry-{i:02}.json');all_samples.extend(samples)
                    assert samples and max(x['system_used_bytes'] for x in samples)<=6500000000
                    assert max(x['thermal_c'] for x in samples)<80
                    assert any('zram0' in x for x in samples)
                    for field,key in (('rss_bytes','peak_rss_bytes'),('system_used_bytes','peak_system_used_bytes'),('thermal_c','peak_thermal_c')):
                        assert max(x[field] for x in samples)==record[key]
                    if i:
                        measured.append({'ttft_s':record['ttft_ms']/1000,
                            'intertoken_tps':127000/(token_events[-1]['arrival_ms']-token_events[0]['arrival_ms']),
                            'peak_rss_gib':record['peak_rss_bytes']/2**30,
                            'peak_system_gib':record['peak_system_used_bytes']/2**30,
                            'peak_thermal_c':record['peak_thermal_c']})
                row={'input_tokens':p,'requested_context_tokens':c,'observed_n_ctx_slot':slots[0],
                     'quantization':quant,'measured_runs':5,'warmup_runs':1}
                for key in measured[0]:
                    row[key+'_mean']=statistics.mean(r[key] for r in measured)
                    row[key+'_sd']=statistics.stdev(r[key] for r in measured)
                row['max_swap_used_bytes_all_runs']=max(s['swap_used_bytes'] for s in all_samples)
                row['max_zram_original_bytes_all_runs']=max(s['zram0']['original_data_bytes'] for s in all_samples if 'zram0' in s)
                row['max_zram_physical_bytes_all_runs']=max(s['zram0']['physical_total_bytes'] for s in all_samples if 'zram0' in s)
                row['case_ambient_peak_system_gib_both_models']=max(s['system_used_bytes'] for s in ambient)/2**30
                rows.append(row)
    return {'status':'CPU_CONTEXT_RAW_AUDITED','archive_sha256':digest,'rows':rows,
            'raw_file_inventory':inventory,'limits':[
                'Input bins include ChatML; output128 is reserved separately.',
                'Actual llama n_ctx_slot is padded above requested context; recorded per case.',
                'RSS/system peaks include model, allocator, mapped pages and unrelated system activity; not isolated KV.',
                'Cache element type/isolated allocation not certified by these logs; 36KiB/token is theoretical FP16 payload.',
                'Synthetic repeated prompt measures performance/memory, not task quality.',
                '1 warmup excluded; means and sample SD use five measured runs. No inferential confidence claim.',
                'Whole-case ambient peaks span both models; per-run peaks have separate scopes.',
                'Cooldown calls are in deployed source; nearest telemetry does not timestamp exact gate crossing.'
            ]}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archive',required=True);p.add_argument('--out',required=True)
    args=p.parse_args();result=audit(args.archive);out=Path(args.out);out.mkdir(parents=True,exist_ok=True)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    with (out/'summary.csv').open('w',newline='',encoding='utf-8') as csvfile:
        writer=csv.DictWriter(csvfile,fieldnames=list(result['rows'][0]));writer.writeheader();writer.writerows(result['rows'])
    print(json.dumps({'status':result['status'],'raw_files':len(result['raw_file_inventory']),
                      'rows':[{k:r[k] for k in ('input_tokens','observed_n_ctx_slot','quantization','ttft_s_mean','intertoken_tps_mean','peak_rss_gib_mean','peak_system_gib_mean')} for r in result['rows']]},indent=2))


if __name__=='__main__':main()
