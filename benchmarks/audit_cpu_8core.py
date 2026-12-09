"""Independent replay of pinned-core CPU evidence; no device mutations."""
import argparse
import hashlib
import json
from pathlib import Path
from benchmarks.cpu_observation import active_pinned_cores
from benchmarks.summarize_streaming_baseline import intertoken_rate


def audit(source,after,manifest):
    profile=json.loads((source/'frequency_profile.json').read_text(encoding='utf-8'))
    assert profile['restored'] and not profile['restore_errors']
    assert json.loads(after.read_text(encoding='utf-8'))==profile['before']
    assert profile['cap_khz']==1200000
    expected=json.loads(manifest.read_text(encoding='utf-8'))['artifacts']; results={}
    for quant in ('Q4_K_M','Q8_0'):
        folder=source/quant; config=json.loads((folder/'configuration.json').read_text(encoding='utf-8'))
        assert config['model']['sha256']==expected[quant]['sha256']
        assert config['model']['source_revision']=='aa8e72537993ba99e69dfaafa59ed015b17504d1'
        assert 'commit e38ea71)' in config['runtime_version']
        command=config['command']
        for flag,value in [('--threads','8'),('--threads-batch','8'),('--cpu-mask','ff'),('--cpu-strict','1'),
                           ('--cpu-mask-batch','ff'),('--cpu-strict-batch','1'),('--poll','0'),('--poll-batch','0')]:
            assert command[command.index(flag)+1]==value
        records=json.loads((folder/'results.json').read_text(encoding='utf-8'))
        assert [r['index'] for r in records]==list(range(6))
        assert [r['is_warmup'] for r in records]==[True]+[False]*5
        frequencies=[]
        for row in records:
            index=row['index']; assert row['status']=='ok'
            assert row['timings']['prompt_n']==256 and row['timings']['predicted_n']==128 and row['timings']['cache_n']==0
            obs=json.loads((folder/f'cpu-observations-{index:02}.json').read_text(encoding='utf-8'))
            assert len(obs)>=2 and active_pinned_cores(obs)==list(range(8))
            for sample in obs:
                assert len(sample['frequency_khz'])==3
                frequencies.extend(sample['frequency_khz'].values())
            assert max(frequencies)<=1200000
            telemetry=json.loads((folder/f'telemetry-{index:02}.json').read_text(encoding='utf-8')); assert telemetry
            assert max(x['thermal_c'] for x in telemetry)<80
            assert max(x['system_used_bytes'] for x in telemetry)<=6500000000
            assert row['peak_rss_bytes']==max(x['rss_bytes'] for x in telemetry)
            assert row['peak_system_used_bytes']==max(x['system_used_bytes'] for x in telemetry)
            events=[json.loads(l) for l in (folder/f'events-{index:02}.jsonl').read_text(encoding='utf-8').splitlines()]
            rate=intertoken_rate(events); assert rate>0
            first=next(e['arrival_ms'] for e in events if e['payload'].get('tokens'))
            assert abs(first-row['ttft_ms'])<1e-8
        results[quant]={'warmup':1,'measured':5,'all_runs_active_pinned_cores':list(range(8)),
                        'observed_frequency_min_khz':min(frequencies),'observed_frequency_max_khz':max(frequencies)}
    return {'status':'VERIFIED','scope':'Qwen3B CPU8 cap1.2GHz; not unrestricted maximum-clock performance',
            'frequency_restored_independently':True,'configurations':results}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--input',required=True);p.add_argument('--after',required=True)
    p.add_argument('--manifest',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    result=audit(Path(a.input),Path(a.after),Path(a.manifest))
    Path(a.out).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))
