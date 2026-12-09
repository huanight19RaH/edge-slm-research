import pytest
from benchmarks.summarize_streaming_baseline import summarize, intertoken_rate


def record(t,warmup=False):
    return {'is_warmup':warmup,'status':'ok','ttft_ms':t,
            'timings':{'predicted_n':128,'predicted_per_second':10,'prompt_per_second':20},
            'peak_rss_bytes':2**30,'peak_system_used_bytes':3*2**30,'peak_thermal_c':65}


def test_partial_run_is_not_promoted():
    with pytest.raises(ValueError,match='five'):
        summarize([record(1),record(2),record(3),record(4)])


def test_warmup_excluded_and_inclusive_iqr():
    result=summarize([record(9999,True)]+[record(t) for t in [100,200,300,400,500]])
    assert result['n']==5
    assert result['ttft_ms']=={'median':300,'q1':200,'q3':400,'iqr':200}


def test_intertoken_rate_uses_127_intervals_for_128_events():
    events=[{'arrival_ms':i*10,'payload':{'tokens':[i]}} for i in range(128)]
    assert intertoken_rate(events)==100
