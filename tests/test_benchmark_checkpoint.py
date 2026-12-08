import csv
import json
import pytest
from benchmarks import benchmark_runner as runner


def test_completed_prompt_survives_interruption(tmp_path, monkeypatch):
    original = runner.run_single_prompt
    calls = 0

    def interrupt_second(**kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise KeyboardInterrupt('simulated quota/session interruption')
        return original(**kwargs)

    monkeypatch.setattr(runner, 'run_single_prompt', interrupt_second)
    output = tmp_path/'partial.json'
    summary = tmp_path/'partial.csv'
    with pytest.raises(KeyboardInterrupt):
        runner.main(['--backend','dry-run','--max-prompts','3',
                     '--output-json',str(output),'--output-csv',str(summary)])
    records = json.loads(output.read_text(encoding='utf-8'))
    assert len(records) == 1
    assert records[0]['is_dry_run'] is True
    with summary.open(encoding='utf-8') as handle:
        assert [r['run_id'] for r in csv.DictReader(handle)] == [records[0]['run_id']]
