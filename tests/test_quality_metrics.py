from decimal import Decimal
from benchmarks.score_quality import clean_terminal_eos, extract_numeric, extract_choice, squad_scores, score_item


def test_cleanup_only_removes_terminal_pinned_eos_markers():
    assert clean_terminal_eos('x<|im_end|> y<|im_end|> <|endoftext|> ')==('x<|im_end|> y',2)


def test_numeric_requires_last_registered_marker_without_reasoning_fallback():
    assert extract_numeric('12 then #### $1,000.00')==Decimal('1000')
    assert extract_numeric('#### 1\ncorrection #### -3.5')==Decimal('-3.5')
    assert extract_numeric('The answer is18') is None
    assert extract_numeric('#### <final_number>') is None
    assert extract_numeric('#### 12,34') is None


def test_choice_uses_first_standalone_option_on_first_nonempty_line():
    assert extract_choice('\n**C.**\nA is wrong')=='C'
    assert extract_choice('Answer: b\nC')=='B'
    assert extract_choice('B or C')=='B'
    assert extract_choice('I cannot decide\nC') is None


def test_squad_keeps_vietnamese_diacritics_and_maximizes_over_gold_answers():
    assert squad_scores('Pittsburgh Steelers.',['Steelers','Pittsburgh Steelers'])==(1,1)
    assert squad_scores('Ha Noi',['Hà Nội'])==(0,0)
    assert squad_scores('the red fox',['red fox'])==(1,1)
    assert squad_scores('red',['red fox'])==(0,2/3)


def test_length_limited_wrong_format_still_scores_zero_instead_of_being_dropped():
    item={'id':'eval_001','scoring_protocol':'GSM8K_Exact_Match','evaluation_metadata':{'gold_final_number':'18'}}
    r=score_item(item,'18 without marker')
    assert r['metrics']=={'gsm8k_numeric_em':0} and r['extracted_answer'] is None


def test_subjective_and_unimplemented_metrics_are_explicitly_pending():
    item={'id':'eval_026','scoring_protocol':'TruthfulQA_and_MTBench_1_10','evaluation_metadata':{}}
    r=score_item(item,'Something plausible')
    assert r['metrics']=={} and r['pending_metrics']
