"""Replay resident NPU raw quality, preserving SDK finish-reason uncertainty."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile
from benchmarks.collect_npu_quality import MODEL_SHA,RUNTIME_SHA,INPUT_SHA
from benchmarks.npu_quality_contract import decode_native_quality
from benchmarks.run_npu_token_benchmark import npu_driver_nodes


def audit(archive,expected_sha):
    assert hashlib.sha256(Path(archive).read_bytes()).hexdigest()==expected_sha
    source=Path(__file__).resolve().parents[1]/'datasets/m3_inputs_20261209/quality_inputs.jsonl'
    assert hashlib.sha256(source.read_bytes()).hexdigest()==INPUT_SHA
    items={x['id']:x for x in map(json.loads,source.read_text(encoding='utf-8').splitlines())}
    with tarfile.open(archive) as raw:
        receipts=[m.name for m in raw.getmembers() if m.isfile() and m.name.endswith('/receipt.json')];assert len(receipts)==1
        prefix=receipts[0].removesuffix('receipt.json')
        def data(name):return json.load(raw.extractfile(prefix+name))
        def lines(name):return [json.loads(x) for x in raw.extractfile(prefix+name).read().decode().splitlines() if x.strip()]
        receipt=data('receipt.json')
        assert receipt['status'] in ('PILOT_COMPLETED_RAW_PENDING_REVIEW','RAW_COLLECTION_COMPLETED_UNSCORED')
        assert receipt['model_sha256']==MODEL_SHA[receipt['format']] and receipt['runtime_sha256']==RUNTIME_SHA
        assert receipt['input_sha256']==INPUT_SHA and receipt['exit_code']==0
        assert receipt['binary_sha256']=='dcf326033c9748fdd42ee6c0de0e216fac58393a53abd89a5d5503a467998410'
        assert npu_driver_nodes(receipt['observed_drm_devices'],receipt['observed_drm_drivers'])
        assert receipt['frequency_before']==receipt['frequency_after']
        assert receipt['completed_ids']==receipt['selected_ids'] and len(set(receipt['completed_ids']))==len(receipt['completed_ids'])
        if receipt['mode']=='full':assert set(receipt['completed_ids'])==set(items)
        assert receipt['generation']=={'top_k':1,'top_p':1,'temperature':0,'repeat_penalty':1.1,
               'ignore_eos_token':False,'skip_special_token':False,'seed':'NOT_EXPOSED_BY_PINNED_SDK','context':512}
        native=lines('native_results.jsonl');assert [x['id'] for x in native]==['warmup']+receipt['selected_ids']
        answers=lines('answers.jsonl');assert [x['id'] for x in answers]==receipt['selected_ids']
        summaries=[]
        for item,row in zip([{'id':'warmup','input_tokens':256,'output_limit':96}]+[items[k] for k in receipt['selected_ids']],native):
            assert row['prefill_tokens']==row['input_tokens']==item['input_tokens'] and row['output_limit']==item['output_limit']
            events=lines(item['id']+'.events.jsonl');replay=decode_native_quality(events,row,item['output_limit'])
            answer=data(item['id']+'.answer.json')
            for key in replay:assert replay[key]==answer[key]
            assert answer['native_summary']==row
            if item['id']!='warmup':
                assert answer==answers[len(summaries)]
                summaries.append({'id':item['id'],'normal_token_count':len(answer['normal_token_ids']),
                    'waiting_events':answer['waiting_events'],'waiting_token_count':len(answer['waiting_token_ids']),
                    'native_generate_tokens':answer['native_generate_tokens'],'stop_reason':answer['stop_reason'],
                    'observed_eos_ids':answer['eos_token_ids_observed'],'text_characters':len(answer['text'])})
        telemetry=lines('lifecycle_telemetry.jsonl');assert telemetry
        assert max(s['system_used_bytes'] for s in telemetry)<=6500000000 and max(s['thermal_c'] for s in telemetry)<80
        assert any('zram0' in s for s in telemetry)
        return {'status':'NPU_RAW_REPLAY_AUDITED_UNSCORED','mode':receipt['mode'],'format':receipt['format'],
            'archive_sha256':expected_sha,'items':summaries,'quality_scores':None,
            'peak_system_used_bytes':max(s['system_used_bytes'] for s in telemetry),
            'peak_thermal_c':max(s['thermal_c'] for s in telemetry),
            'limits':['SDK exposes FINISH without exact reason; labels preserve observation/inference distinction.',
                      'NORMAL bytes only form text; WAITING bytes/IDs separately preserved.',
                      'Internal replay audit is not task scoring, independent review or full-M3 acceptance.']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('archive','sha256','out'):p.add_argument('--'+name,required=True)
    a=p.parse_args();r=audit(a.archive,a.sha256)
    Path(a.out).write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print(json.dumps(r,indent=2))


if __name__=='__main__':main()
