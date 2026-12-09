import pytest
from benchmarks.npu_quality_contract import decode_native_quality


def event(state=0,token=10,text=b'',t=0):
    return {'state':state,'token_id':token,'text_hex':text.hex(),'arrival_ms':t}


def final(count=2,native=1):
    return {'return_code':0,'finished':True,'callback_tokens':count,'generate_tokens':native}


def test_utf8_fragments_join_before_decoding_and_waiting_not_duplicated():
    encoded='ế'.encode()
    events=[event(1,-1,encoded[:1]),event(0,1,encoded[:1],1),event(0,2,encoded[1:],2),event(2,-1,t=3)]
    r=decode_native_quality(events,final(),96)
    assert r['text']=='ế' and r['normal_token_ids']==[1,2]
    assert r['waiting_events']==1 and r['native_generate_tokens']==1
    assert r['stop_reason']=='eos_inferred_below_limit'
    assert r['stop_reason_reported_by_sdk'] is False


def test_observed_eos_is_distinguished_from_inference():
    r=decode_native_quality([event(token=151645),event(2,-1,t=1)],final(1,0),96)
    assert r['stop_reason']=='eos_token_observed' and r['eos_token_ids_observed']==[151645]


def test_limit_boundary_remains_ambiguous():
    events=[event(token=i,t=i) for i in range(96)]+[event(2,-1,t=100)]
    r=decode_native_quality(events,final(96,95),96)
    assert r['stop_reason']=='limit_or_eos_at_limit'


def test_waiting_token_ids_remain_separate_and_reason_uncertain():
    r=decode_native_quality([event(1,7),event(token=8,t=1),event(2,-1,t=2)],final(1,1),96)
    assert r['waiting_token_ids']==[7]
    assert r['stop_reason']=='finish_reason_unobserved_with_waiting_tokens'


@pytest.mark.parametrize('events,summary',[
    ([event()],final(1,0)),
    ([event(3),event(2,-1,t=1)],final(0,0)),
    ([event(text=b'\xff'),event(2,-1,t=1)],final(1,0)),
    ([event(),event(2,-1,t=1)],final(2,0)),
])
def test_collection_failure_is_not_a_quality_answer(events,summary):
    with pytest.raises((ValueError,UnicodeDecodeError)):decode_native_quality(events,summary,96)
