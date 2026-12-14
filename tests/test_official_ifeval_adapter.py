import os
from pathlib import Path
import pytest
from benchmarks.official_ifeval_adapter import clean_kwargs, OfficialIFEval


def test_nullable_parquet_union_fields_removed_without_dropping_real_values():
    assert clean_kwargs([{'unused':None,'n':0,'flag':False,'list':[]}])==[{'n':0,'flag':False,'list':[]}]


@pytest.mark.skipif(not os.environ.get('M3_IFEVAL_REFERENCE'),reason='Pinned official reference required')
def test_official_strict_prompt_and_instruction_outcomes():
    scorer=OfficialIFEval(Path(os.environ['M3_IFEVAL_REFERENCE']))
    item={'id':'eval_046','prompt':'Use lowercase and no commas.',
          'evaluation_metadata':{'instruction_id_list':['change_case:english_lowercase','punctuation:no_comma'],
                                 'kwargs':[{'unused':None},{'unused':None}]}}
    r=scorer.strict(item,'hello world')
    assert r['prompt_pass'] is True and r['instruction_passes']==[True,True]
    r=scorer.strict(item,'hello, world')
    assert r['prompt_pass'] is False and r['instruction_passes']==[True,False]
    item['evaluation_metadata']={'instruction_id_list':['detectable_format:json_format'],'kwargs':[{}]}
    assert scorer.strict(item,'{"value": 1}')['prompt_pass'] is True
    assert scorer.strict(item,'not json')['prompt_pass'] is False
