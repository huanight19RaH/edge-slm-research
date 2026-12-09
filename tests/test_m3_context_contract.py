from argparse import Namespace
from pathlib import Path
import pytest
from benchmarks.streaming_cpu_baseline import validate_context,build_server_command,parse_zram_mm_stat
from benchmarks.build_m3_inputs import compose_ids
from quantization.run_pinned_rkllm_conversion import build_command


def test_input_bins_reserve_output_without_truncation():
    with pytest.raises(ValueError,match='context'):
        validate_context(4096,4096,128)
    validate_context(4096,4224,128)
    validate_context(256,512,128)


def test_context_case_retains_cpu_profile():
    a=Namespace(server='/server',context_tokens=2176,threads=8,threads_batch=8,port=18081,cpu_strict=True,poll=0)
    command=build_server_command(a,{'path':'/model.gguf'})
    for flag,value in [('--ctx-size','2176'),('--threads','8'),('--threads-batch','8'),('--cpu-strict','1'),('--poll','0')]:
        assert command[command.index(flag)+1]==value


def test_logical_and_physical_zram_stay_separate():
    assert parse_zram_mm_stat('600 200 240 1000 300 0 0')=={'original_data_bytes':600,'compressed_bytes':200,'physical_total_bytes':240}
    with pytest.raises(ValueError): parse_zram_mm_stat('600')


def test_exact_prompt_preserves_both_chat_template_boundaries():
    assert compose_ids([1,2],[10,11,12,13,14],[3,4],7)==[1,2,10,11,12,3,4]
    with pytest.raises(ValueError):compose_ids([1,2],[10],[3,4],4)
    with pytest.raises(ValueError):compose_ids([1,2],[10],[3,4],10)


def test_larger_npu_graph_changes_only_compile_context():
    paths=[Path('/repo'),Path('/model'),Path('/out'),Path('/calibration.json')]
    baseline=build_command(*paths,'w8a8')
    larger=build_command(*paths,'w8a8',max_context=4608)
    assert [(a,b) for a,b in zip(baseline,larger) if a!=b]==[('2048','4608')]
