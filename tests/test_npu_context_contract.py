import pytest
from benchmarks.run_npu_token_benchmark import native_command,valid_run_contract


def test_legacy_command_remains_byte_for_byte_compatible():
    assert native_command('/bin','/model','/tokens','/out',256,512,128)==['/bin','/model','/tokens','/out']


def test_long_input_preserves_output_reservation_in_native_arguments():
    assert native_command('/bin','/model','/tokens','/out',4096,4224,128)[4:]==['4096','4224','128']
    with pytest.raises(ValueError):native_command('/bin','/model','/tokens','/out',4096,4096,128)


def records():
    return [{'index':i,'is_warmup':i==0,'ok':True,'return_code':0,'prefill_tokens':2048,'callback_tokens':128} for i in range(6)]


def test_native_ok_flag_does_not_override_wrong_counts_or_missing_warmup():
    r=records();assert valid_run_contract(r,2048,128)
    r[2]['callback_tokens']=127;assert not valid_run_contract(r,2048,128)
    r=records();r[0]['is_warmup']=False;assert not valid_run_contract(r,2048,128)
    r=records();r[5]['index']=4;assert not valid_run_contract(r,2048,128)
