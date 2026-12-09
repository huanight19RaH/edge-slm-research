import json
from pathlib import Path
import pytest
from benchmarks.collect_cpu_quality import collect_item, LifecycleGuard, select_quality_model, Q8_SHA, Q4_SHA


def test_quality_model_selection_pins_both_quantizations():
    models=[{'quantization':'Q8_0','sha256':Q8_SHA},{'quantization':'Q4_K_M','sha256':Q4_SHA}]
    assert select_quality_model(models,'Q4_K_M') is models[1]
    assert select_quality_model(models,'Q8_0') is models[0]
    with pytest.raises(ValueError):select_quality_model(models,'unknown')
    with pytest.raises(ValueError):select_quality_model(models+[models[0]],'Q8_0')
    models[1]['sha256']='changed'
    with pytest.raises(ValueError):select_quality_model(models,'Q4_K_M')


def item():
    return {'id':'eval_001','token_ids':[1,2],'input_tokens':2,'output_limit':96,
            'rendered_text':'test','reference_answer':'SECRET'}


def test_item_checks_tokenizer_before_generation_and_persists_raw(tmp_path):
    calls=[]
    def request(endpoint,payload,stream=False):
        calls.append((endpoint,payload))
        if endpoint=='tokenize':return {'tokens':[1,2]}
        return iter(['data: '+json.dumps({'content':'answer','tokens':[3]}),
                     'data: '+json.dumps({'stop':True,'stop_type':'eos','truncated':False,
                                         'tokens_evaluated':2,'tokens_predicted':2})])
    result=collect_item(item(),tmp_path,request)
    assert result['text']=='answer' and result['token_count_delta']==1
    assert [c[0] for c in calls]==['tokenize','completion']
    assert 'SECRET' not in json.dumps(calls)
    assert len((tmp_path/'eval_001.events.jsonl').read_text().splitlines())==2
    assert json.loads((tmp_path/'eval_001.answer.json').read_text())['stop_type']=='eos'


def test_tokenizer_mismatch_prevents_completion(tmp_path):
    calls=[]
    def request(endpoint,payload,stream=False):
        calls.append(endpoint);return {'tokens':[9]}
    with pytest.raises(ValueError,match='tokenizer'):collect_item(item(),tmp_path,request)
    assert calls==['tokenize']


class Child:
    def __init__(self):self.killed=False
    def poll(self):return None
    def kill(self):self.killed=True


def test_guard_kills_only_attached_child_and_prevents_later_spawn(tmp_path):
    child=Child()
    guard=LifecycleGuard(tmp_path/'telemetry.jsonl',sample=lambda:{'thermal_c':81,'system_used_bytes':1})
    guard.child=child
    guard.tick()
    assert child.killed
    with pytest.raises(RuntimeError,match='guard'):guard.check()
    with pytest.raises(RuntimeError):guard.spawn(lambda:pytest.fail('must not spawn'))


def test_guard_sensor_failure_fails_closed(tmp_path):
    def broken():raise OSError('sensor unavailable')
    guard=LifecycleGuard(tmp_path/'telemetry.jsonl',sample=broken)
    guard.tick()
    with pytest.raises(RuntimeError,match='sensor unavailable'):guard.check()
