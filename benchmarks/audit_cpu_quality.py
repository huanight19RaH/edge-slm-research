"""Audit raw CPU quality collection independently of task scoring, without extraction."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

from benchmarks.collect_cpu_quality import INPUT_SHA, SERVER_SHA, select_quality_model
from benchmarks.quality_collection_contract import consume_quality_stream, validate_quality_inputs


def audit(archive,expected_sha):
    digest=hashlib.sha256(Path(archive).read_bytes()).hexdigest()
    if digest!=expected_sha:raise ValueError('Raw export hash mismatch')
    input_path=Path(__file__).resolve().parents[1]/'datasets/m3_inputs_20261209/quality_inputs.jsonl'
    assert hashlib.sha256(input_path.read_bytes()).hexdigest()==INPUT_SHA
    items=[json.loads(x) for x in input_path.read_text(encoding='utf-8').splitlines()]
    validate_quality_inputs(items);items={x['id']:x for x in items}
    with tarfile.open(archive) as raw:
        names=[m.name for m in raw.getmembers() if m.isfile() and m.name.endswith('/receipt.json')]
        assert len(names)==1
        prefix=names[0].removesuffix('receipt.json')
        def lines(name):return [json.loads(x) for x in raw.extractfile(prefix+name).read().decode().splitlines() if x.strip()]
        def data(name):return json.load(raw.extractfile(prefix+name))
        receipt=data('receipt.json')
        assert receipt['status'] in ('PILOT_COMPLETED','RAW_COLLECTION_COMPLETED_UNSCORED')
        select_quality_model([receipt['model']],receipt['model']['quantization'])
        assert receipt['server_sha256']==SERVER_SHA
        assert receipt['quality_inputs_sha256']==INPUT_SHA
        assert receipt['completed_ids']==receipt['selected_ids']
        assert len(set(receipt['completed_ids']))==len(receipt['completed_ids'])
        if receipt['mode']=='full':assert set(receipt['completed_ids'])==set(items)
        else:assert receipt['mode']=='pilot'
        profile=data('frequency_profile.json')
        assert profile['restored'] is True and not profile['restore_errors']
        assert profile['cap_khz']==1200000 and receipt['frequency_after_cleanup']==profile['before']
        assert all(v['scaling_max_freq']==1200000 for v in profile['applied'].values())
        telemetry=lines('lifecycle_telemetry.jsonl')
        assert telemetry and max(x['system_used_bytes'] for x in telemetry)<=6500000000
        assert max(x['thermal_c'] for x in telemetry)<80
        assert any('zram0' in x for x in telemetry)
        answers=lines('answers.jsonl');assert [x['id'] for x in answers]==receipt['completed_ids']
        summary=[]
        for answer in answers:
            item=items[answer['id']]
            assert answer==data(item['id']+'.answer.json')
            events=lines(item['id']+'.events.jsonl')
            timestamps=iter(e['arrival_ms']/1000 for e in events)
            replay=consume_quality_stream(['data: '+json.dumps(e['payload']) for e in events],0,
                item['input_tokens'],item['output_limit'],clock=lambda:next(timestamps))
            for key in replay:assert replay[key]==answer[key]
            final=answer['final'];settings=final['generation_settings']
            assert final['timings']['cache_n']==0
            assert settings['ignore_eos'] is False and settings['temperature']==0 and settings['seed']==42
            assert abs(settings['repeat_penalty']-1.1)<1e-6 and settings['n_predict']==item['output_limit']
            assert answer['input_tokens']==item['input_tokens'] and answer['output_limit']==item['output_limit']
            assert answer['stop_type'] in ('eos','limit','word')
            summary.append({'id':item['id'],'category':item['category'],'language':item['language'],
                'stop_type':answer['stop_type'],'native_tokens_predicted':answer['native_tokens_predicted'],
                'emitted_token_ids':len(answer['token_ids']),'token_count_delta':answer['token_count_delta'],
                'answer_characters':len(answer['text'])})
        return {'status':'RAW_COLLECTION_AUDITED_UNSCORED','mode':receipt['mode'],
            'quantization':receipt['model']['quantization'],
            'archive_sha256':digest,'items':summary,'quality_scores':None,
            'max_system_used_bytes':max(x['system_used_bytes'] for x in telemetry),
            'max_thermal_c':max(x['thermal_c'] for x in telemetry),
            'limits':['Internal reproducibility audit, not independent scientific review.',
                      ('Full60 raw collection completed; no task quality scores established.' if receipt['mode']=='full'
                       else 'Pilot subset is not the full60 benchmark and establishes no quality score.'),
                      'Raw natural EOS/limit outcomes preserved; correctness and faithfulness not judged.']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('archive','sha256','out'):p.add_argument('--'+name,required=True)
    args=p.parse_args();result=audit(args.archive,args.sha256)
    Path(args.out).write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
