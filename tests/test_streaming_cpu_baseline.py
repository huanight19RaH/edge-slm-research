import pytest
from benchmarks.streaming_cpu_baseline import consume_stream


def test_token_event_can_precede_visible_text_and_prefill_is_separate():
    ticks=iter([1.25,1.5,2.0])
    result=consume_stream([
        b'data: {"tokens":[123],"content":"","stop":false}\n',
        b'data: {"tokens":[456],"content":"hello","stop":false}\n',
        b'data: {"stop":true,"timings":{"prompt_ms":100}}\n',
    ],1.0,clock=lambda:next(ticks))
    assert result['ttft_ms']==250
    assert result['first_visible_text_ms']==500
    assert result['final']['timings']['prompt_ms']==100


def test_truncated_stream_does_not_produce_valid_measurement():
    with pytest.raises(ValueError,match='final stop'):
        consume_stream([b'data: {"tokens":[1]}\n'],0,clock=lambda:1)


def test_text_only_response_cannot_certify_first_model_token():
    with pytest.raises(ValueError,match='token-id'):
        consume_stream([b'data: {"content":"hello","stop":true}\n'],0,clock=lambda:1)
