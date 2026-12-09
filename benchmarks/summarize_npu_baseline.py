"""Validate NPU callback evidence and summarize exactly five measured runs."""
import argparse
import json
import hashlib
from pathlib import Path
from benchmarks.summarize_streaming_baseline import distribution
from benchmarks.run_npu_token_benchmark import npu_driver_nodes


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True); p.add_argument('--out',required=True)
    a=p.parse_args()
    source=Path(a.input)
    config=json.loads((source/'configuration.json').read_text())
    adjudication=None
    if config['status']!='COMPLETED':
        adjudication=json.loads((source/'device_adjudication.json').read_text(encoding='utf-8'))
        if adjudication['status']!='COMPLETED_AFTER_DRIVER_MAPPING_AUDIT':
            raise ValueError('Incomplete run has not passed driver mapping audit')
        for name,digest in adjudication['source_file_sha256'].items():
            with (source/name).open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=digest:
                    raise ValueError('Adjudicated raw evidence changed')
        if not npu_driver_nodes(config['observed_drm_devices'],adjudication['drivers']):
            raise ValueError('No observed descriptor maps to the RKNPU driver')
    elif not npu_driver_nodes(config['observed_drm_devices'],config['observed_drm_drivers']):
        raise ValueError('No observed RKNPU driver')
    if config['exit_code']!=0 or config['failures'] or config['completed_measured_runs']!=5:
        raise ValueError('Process did not complete five measured runs cleanly')
    records=[json.loads(line) for line in (source/'runs.jsonl').read_text().splitlines() if line.strip()]
    measured=[r for r in records if not r['is_warmup']]
    if len(measured)!=5 or not all(r['ok'] and r['callback_tokens']==128 and r['prefill_tokens']==256 for r in records):
        raise ValueError('Need five valid measured 256/128 runs')
    samples=[json.loads(line) for line in (source/'telemetry.jsonl').read_text().splitlines() if line.strip()]
    rss=[]; system=[]; temperatures=[]
    for run in measured:
        events=[json.loads(line) for line in (source/f'events-{run["index"]}.jsonl').read_text().splitlines()]
        if len(events)!=128 or events[-1]['arrival_ms']<=events[0]['arrival_ms']:
            raise ValueError('Invalid raw callback evidence')
        window=[s for s in samples if run['start_unix_ms']<=s['unix_ms']<=run['start_unix_ms']+run['wall_ms']]
        if not window: raise ValueError('No aligned per-run telemetry')
        rss.append(max(s['rss_bytes'] for s in window)/2**30)
        system.append(max(s['system_used_bytes'] for s in window)/2**30)
        temperatures.append(max(s['thermal_c'] for s in window))
    summary={'status':'COMPLETED','n':5,'ttft_ms':distribution([r['ttft_ms'] for r in measured]),
             'intertoken_tokens_per_sec':distribution([r['intertoken_tps'] for r in measured]),
             'native_decode_tokens_per_sec':distribution([r['generate_tokens']*1000/r['generate_ms'] for r in measured]),
             'prefill_tokens_per_sec':distribution([r['prefill_tokens']*1000/r['prefill_ms'] for r in measured]),
             'peak_rss_gib':max(rss),'peak_system_used_gib':max(system),'peak_thermal_c':max(temperatures),
             'peak_rss_all_phases_gib':config['peak_rss_bytes_all']/2**30,
             'peak_system_all_phases_gib':config['peak_system_used_bytes_all']/2**30,
             'runtime_version':'1.3.1','driver_version':'0.9.8','platform':'RK3588',
             'npu_cores':3,'runtime_enabled_cpu_cores':[4,5,6,7],
             'model_sha256':config['model_sha256'],'configuration':config,
             'device_adjudication':adjudication,
             'limitations':['One fixed performance prompt; not a quality evaluation',
                            'TTFT excludes model load; measured from RKLLM call to token callback',
                            'CPU measurement includes loopback HTTP; backend and quantization both change',
                            'Peak per-run metrics exclude initialization; all-phase values provided separately']}
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='configuration'},indent=2))


if __name__=='__main__': main()
