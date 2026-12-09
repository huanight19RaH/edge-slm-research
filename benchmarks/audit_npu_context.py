"""Replay complete NPU M3 cases from a hash-pinned raw archive, without extraction."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import statistics
import tarfile

from benchmarks.run_npu_context_sequence import BINARY_SHA,RUNTIME_SHA,MODELS
from benchmarks.run_npu_token_benchmark import valid_run_contract,npu_driver_nodes


def audit(archive,expected_sha):
    if hashlib.sha256(Path(archive).read_bytes()).hexdigest()!=expected_sha:raise ValueError('Raw archive hash mismatch')
    summaries=[]
    with tarfile.open(archive) as raw:
        def data(name):return json.load(raw.extractfile(name))
        def lines(name):return [json.loads(x) for x in raw.extractfile(name).read().decode().splitlines() if x.strip()]
        configs=[m.name for m in raw.getmembers() if m.isfile() and m.name.endswith('/configuration.json')]
        assert configs
        for config_path in configs:
            prefix=config_path.removesuffix('configuration.json');meta=data(config_path)
            records=lines(prefix+'runs.jsonl');p=meta['input_tokens']
            assert p in (512,1024,2048,4096) and meta['runtime_context_tokens']==p+128
            assert meta['status']=='COMPLETED' and meta['exit_code']==0 and not meta['failures']
            assert meta['runtime_library_sha256']==RUNTIME_SHA and meta['binary_sha256']==BINARY_SHA
            model=[k for k,v in MODELS.items() if v[1]==meta['model_sha256']];assert len(model)==1
            pinned=Path(__file__).resolve().parents[1]/f'datasets/m3_inputs_20261209/input_{p}.json'
            assert hashlib.sha256(pinned.read_bytes()).hexdigest()==meta['prompt_sha256']
            assert valid_run_contract(records,p,128)
            assert npu_driver_nodes(meta['observed_drm_devices'],meta['observed_drm_drivers'])
            assert meta['budget_bytes']==6500000000 and meta['temperature_guard_c']==80
            samples=lines(prefix+'telemetry.jsonl');assert samples
            assert max(s['system_used_bytes'] for s in samples)<=6500000000
            assert max(s['thermal_c'] for s in samples)<80
            assert any('zram0' in s for s in samples)
            assert max(s['rss_bytes'] for s in samples)==meta['peak_rss_bytes_all']
            assert max(s['system_used_bytes'] for s in samples)==meta['peak_system_used_bytes_all']
            for i,r in enumerate(records):
                events=lines(prefix+f'events-{i}.jsonl')
                assert len(events)==128 and all(type(e['token_id']) is int and e['token_id']>=0 for e in events)
                times=[e['arrival_ms'] for e in events]
                assert all(math.isfinite(t) and t>=0 for t in times) and all(b>a for a,b in zip(times,times[1:]))
                # Native JSON events use six significant digits; summary retains twelve.
                assert abs(times[0]-r['ttft_ms'])<=.1
                assert math.isclose(127000/(times[-1]-times[0]),r['intertoken_tps'],rel_tol=1e-4)
            measured=records[1:]
            summaries.append({'model':model[0],'input_tokens':p,'requested_context_tokens':p+128,
                'measured_runs':5,'warmup_runs':1,
                'ttft_median_s':statistics.median(r['ttft_ms']/1000 for r in measured),
                'intertoken_median_tps':statistics.median(r['intertoken_tps'] for r in measured),
                'peak_rss_gib_all':meta['peak_rss_bytes_all']/2**30,
                'peak_system_gib_all':meta['peak_system_used_bytes_all']/2**30,
                'peak_thermal_c_all':max(s['thermal_c'] for s in samples),
                'peak_swap_used_bytes_all':max(s['swap_used_bytes'] for s in samples),
                'native_generate_tokens':sorted(set(r['generate_tokens'] for r in records))})
    return {'status':'COMPLETE_NPU_CASES_RAW_AUDITED','archive_sha256':expected_sha,'cases':summaries,
            'limits':['Internal raw replay audit, not external scientific review.',
                      'Fixed synthetic prompt/output128 with ignoreEOS; no quality score.',
                      'Vendor generate count127 is distinct from128 token callbacks; do not rewrite either.',
                      'NPU call-to-callback TTFT differs from CPU HTTP request-to-event scope.',
                      'Whole-native-process peaks include load/cooldown/warmup, not per-run peaks.',
                      'RSS/system/ZRAM accounting is not isolated KV memory.']}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('archive','sha256','out'):p.add_argument('--'+name,required=True)
    a=p.parse_args();r=audit(a.archive,a.sha256)
    Path(a.out).write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');print(json.dumps(r,indent=2))


if __name__=='__main__':main()
