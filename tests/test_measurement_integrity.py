from benchmarks.benchmark_runner import parse_llamacpp_metrics, parse_rkllm_metrics
import subprocess
import sys
import benchmarks.benchmark_runner as runner


def test_prefill_is_not_request_to_first_token_latency():
    cpu = parse_llamacpp_metrics('', 'prompt eval time = 125.0 ms / 32 tokens (256.0 tokens per second)')
    npu, _ = parse_rkllm_metrics('Prefill 92.75 47 1.97 506.71', '')
    assert cpu['ttft_ms'] is None
    assert npu['ttft_ms'] is None
    assert cpu['prefill_ms'] == 125.0
    assert npu['prefill_ms'] == 92.75


def test_runtime_pipes_are_drained_and_stdin_closed_once(monkeypatch, tmp_path):
    real_popen = subprocess.Popen
    def launch(cmd, **kwargs):
        # Exceeds OS pipe buffers and waits for stdin EOF, reproducing both
        # native runner failure modes without loading model weights.
        code = "import sys; sys.stdin.read(); sys.stdout.write('x'*200000); sys.stderr.write('y'*200000)"
        return real_popen([sys.executable, '-c', code], **kwargs)
    monkeypatch.setattr(runner.subprocess, 'Popen', launch)
    model = tmp_path/'stub.rkllm'
    model.write_text('test-only')
    record = runner.run_single_prompt(
        backend='rkllm', model_path=str(model), model_name='test', quantization='W8A8',
        milestone='P0', context_length=512, prompt_item={'id':'pipe','prompt':'hello'},
        max_new_tokens=8, threads=4, npu_cores=3, binary_path=sys.executable,
        rkllm_lib_dir=None, temperature=0, is_warmup=False, timeout_sec=3)
    assert record['status']['exit_code'] == 0
    assert record['status']['error_message'] is None or 'budget' in record['status']['error_message']
