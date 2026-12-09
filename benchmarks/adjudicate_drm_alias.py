"""Review a completed run rejected only by an obsolete DRM node-name check.

Preserves configuration/raw logs, checks independent sysfs driver mapping and
all measurement criteria, and emits a content-addressed adjudication receipt.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
from benchmarks.run_npu_token_benchmark import npu_driver_nodes


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True)
    args=parser.parse_args()
    root=Path(args.input)
    config=json.loads((root/'configuration.json').read_text())
    mapping=json.loads((root/'drm_device_mapping.json').read_text(encoding='utf-8-sig'))
    drivers={node:entry['driver'] for node,entry in mapping['nodes'].items()}
    if (config['status']!='INCOMPLETE' or config['exit_code']!=0 or config['failures']
            or config['completed_measured_runs']!=5):
        raise ValueError('Not a clean run rejected only at backend verification')
    if not npu_driver_nodes(config['observed_drm_devices'],drivers):
        raise ValueError('No observed descriptor maps to RKNPU')
    if mapping['nodes']['/dev/dri/card1']['device_path']!=mapping['nodes']['/dev/dri/renderD129']['device_path']:
        raise ValueError('Primary/render node equivalence not established')
    native=(root/'runtime.txt').read_text()
    if not all(text in native for text in ['rkllm-runtime version: 1.3.1','rknpu driver version: 0.9.8',
                                           'npu_core_num: 3','target_platform: RK3588','model_dtype: W8A8']):
        raise ValueError('Native runtime identity mismatch')
    records=[json.loads(line) for line in (root/'runs.jsonl').read_text().splitlines() if line.strip()]
    if len(records)!=6 or sum(not r['is_warmup'] for r in records)!=5:
        raise ValueError('Expected one warm-up and five measured runs')
    for record in records:
        if not(record['ok'] and record['return_code']==0 and record['callback_tokens']==128 and record['prefill_tokens']==256):
            raise ValueError('Invalid inference record')
        events=[json.loads(line) for line in (root/f'events-{record["index"]}.jsonl').read_text().splitlines()]
        if len(events)!=128 or any(e['token_id']<0 for e in events):
            raise ValueError('Invalid raw token callbacks')
        if any(a['arrival_ms']>b['arrival_ms'] for a,b in zip(events,events[1:])):
            raise ValueError('Non-monotonic token callbacks')
    telemetry=[json.loads(line) for line in (root/'telemetry.jsonl').read_text().splitlines() if line.strip()]
    if not telemetry or any(t['system_used_bytes']>6_500_000_000 or t['thermal_c']>=80 for t in telemetry):
        raise ValueError('Resource acceptance failed')
    names=['configuration.json','runs.jsonl','runtime.txt','telemetry.jsonl','drm_device_mapping.json',
           'token_ids.txt']+[f'events-{i}.jsonl' for i in range(6)]
    hashes={}
    for name in names:
        with (root/name).open('rb') as stream: hashes[name]=hashlib.file_digest(stream,'sha256').hexdigest()
    receipt={'status':'COMPLETED_AFTER_DRIVER_MAPPING_AUDIT',
             'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'original_status':config['status'],'drivers':drivers,
             'observed_devices':config['observed_drm_devices'],
             'reason':'Observed card1 and expected renderD129 resolve to the same fdab0000.npu / RKNPU driver; all inference, exit and resource criteria pass',
             'configuration_preserved':True,'source_file_sha256':hashes}
    (root/'device_adjudication.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(receipt['status'])


if __name__=='__main__': main()
