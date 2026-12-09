import json
import pytest
from benchmarks.quality_collection_contract import quality_payload, consume_quality_stream, validate_quality_inputs


def item():
    return {'id':'eval_001','category':'logic_reasoning','language':'en',
            'input_tokens':2,'token_ids':[1,2],'output_limit':96,'rendered_text':'prompt',
            'reference_answer':'SECRET GOLD'}


def stream(*events):
    return ['data: '+json.dumps(e) for e in events]


def test_payload_excludes_gold_and_respects_eos():
    payload=quality_payload(item())
    assert payload['prompt']==[1,2]
    assert payload['n_predict']==96 and payload['ignore_eos'] is False
    assert payload['temperature']==0 and payload['repeat_penalty']==1.1
    assert 'SECRET' not in json.dumps(payload)


def test_stream_preserves_text_ids_native_counts_and_length_outcome():
    result=consume_quality_stream(stream({'content':'Hello','tokens':[11]},
        {'content':' world','tokens':[12]},
        {'stop':True,'stop_type':'limit','tokens_predicted':3,'tokens_evaluated':2,'truncated':False}),0,2,96,clock=lambda:1)
    assert result['text']=='Hello world' and result['token_ids']==[11,12]
    assert result['native_tokens_predicted']==3
    assert result['token_count_delta']==1 and result['stop_type']=='limit'
    assert result['ttft_ms']==1000


def test_empty_eos_is_valid_quality_outcome():
    result=consume_quality_stream(stream({'stop':True,'stop_type':'eos','tokens_predicted':0,
        'tokens_evaluated':2,'truncated':False}),0,2,96)
    assert result['text']=='' and result['ttft_ms'] is None


@pytest.mark.parametrize('last',[
    {'stop':False},
    {'stop':True,'truncated':True,'tokens_evaluated':2},
    {'stop':True,'truncated':False,'tokens_evaluated':1},
    {'stop':True,'truncated':False,'tokens_evaluated':2,'tokens_predicted':97},
])
def test_invalid_stream_not_accepted(last):
    with pytest.raises(ValueError): consume_quality_stream(stream(last),0,2,96)


def test_registered_dataset_mix_and_context():
    from pathlib import Path
    rows=[json.loads(line) for line in (Path(__file__).parents[1]/'datasets/m3_inputs_20261209/quality_inputs.jsonl').read_text(encoding='utf-8').splitlines()]
    validate_quality_inputs(rows)
    rows[0]['id']=rows[1]['id']
    with pytest.raises(ValueError): validate_quality_inputs(rows)


def test_overflow_and_count_mismatch_rejected():
    bad=item();bad['input_tokens']=500
    with pytest.raises(ValueError):quality_payload(bad)
