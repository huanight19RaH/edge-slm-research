"""Guard one pinned-model NPU process and preserve callback/telemetry evidence."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import time
from benchmarks.streaming_cpu_baseline import validate_context,parse_zram_mm_stat


def scan_drm_devices(pid):
    """An exiting process may make fd inventory unreadable before poll sees exit."""
    import os
    devices=set()
    try:
        for fd in (Path('/proc')/str(pid)/'fd').iterdir():
            try:
                target=os.readlink(fd)
                if target.startswith('/dev/dri/'): devices.add(target)
            except OSError: pass
    except (FileNotFoundError,PermissionError): pass
    return devices


def npu_driver_nodes(devices,drivers):
    """Identify actual RKNPU devices, including primary DRM card aliases."""
    return [node for node in devices if drivers.get(node,'').casefold()=='rknpu']


def sha(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def native_command(binary,model,tokens,out,input_tokens,context_tokens,output_tokens):
    validate_context(input_tokens,context_tokens,output_tokens)
    command=list(map(str,[binary,model,tokens,out]))
    if (input_tokens,context_tokens,output_tokens)!=(256,512,128):
        command.extend(map(str,[input_tokens,context_tokens,output_tokens]))
    return command


def valid_run_contract(records,input_tokens,output_tokens):
    return (len(records)==6 and all(
        r.get('index')==i and r.get('is_warmup') is (i==0) and r.get('ok') is True
        and r.get('return_code')==0 and r.get('prefill_tokens')==input_tokens
        and r.get('callback_tokens')==output_tokens for i,r in enumerate(records)))


def main():
    import fcntl
    import psutil
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--binary',required=True); p.add_argument('--model',required=True)
    p.add_argument('--sha256',required=True); p.add_argument('--prompt',required=True)
    p.add_argument('--out',required=True); p.add_argument('--runtime-lib',required=True)
    p.add_argument('--input-tokens',type=int,default=256)
    p.add_argument('--context-tokens',type=int,default=512)
    p.add_argument('--output-tokens',type=int,default=128)
    p.add_argument('--expected-runtime-sha')
    a=p.parse_args()
    validate_context(a.input_tokens,a.context_tokens,a.output_tokens)
    out=Path(a.out)
    if out.exists(): raise ValueError('Use a fresh run directory')
    out.mkdir(parents=True)
    with open('/tmp/slm-research-benchmark.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if sha(a.model)!=a.sha256: raise ValueError('NPU model checksum mismatch')
        prompt=json.loads(Path(a.prompt).read_text())
        if len(prompt['token_ids'])!=a.input_tokens: raise ValueError('Need exact expected prompt IDs')
        tokens=out/'token_ids.txt'; tokens.write_text('\n'.join(map(str,prompt['token_ids']))+'\n')
        library=Path(a.runtime_lib)/'librkllmrt.so'
        if a.expected_runtime_sha and sha(library)!=a.expected_runtime_sha: raise ValueError('Runtime hash mismatch')
        meta={'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'model_path':a.model,'model_sha256':a.sha256,'runtime_library_sha256':sha(library),
              'binary_sha256':sha(a.binary),'prompt_sha256':sha(a.prompt),'status':'RUNNING',
              'budget_bytes':6_500_000_000,'temperature_guard_c':80,
              'input_tokens':a.input_tokens,'runtime_context_tokens':a.context_tokens,'expected_output_tokens':a.output_tokens,
              'timing_scope':'rkllm_run invocation to first nonnegative-token-id callback',
              'warning':'CPU TTFT includes loopback HTTP transport; backend and quantization both change'}
        (out/'configuration.json').write_text(json.dumps(meta,indent=2)+'\n')
        # LD_LIBRARY_PATH is scoped to this child, never changed globally.
        import os
        env=os.environ.copy(); env['LD_LIBRARY_PATH']=str(Path(a.runtime_lib).resolve())
        samples=[]; devices=set(); failures=[]
        with (out/'runtime.txt').open('w') as log, (out/'telemetry.jsonl').open('w') as telemetry:
            proc=subprocess.Popen(native_command(a.binary,a.model,tokens,out,a.input_tokens,a.context_tokens,a.output_tokens),stdout=log,
                                  stderr=subprocess.STDOUT,env=env)
            started=time.monotonic()
            while proc.poll() is None:
                vm=psutil.virtual_memory()
                try:
                    rss=psutil.Process(proc.pid).memory_info().rss
                    devices.update(scan_drm_devices(proc.pid))
                except (psutil.NoSuchProcess,FileNotFoundError): break
                thermal=float(Path('/sys/class/thermal/thermal_zone0/temp').read_text())/1000
                row={'unix_ms':time.time()*1000,'rss_bytes':rss,'system_used_bytes':vm.total-vm.available,
                     'memavailable_bytes':vm.available,'thermal_c':thermal,'swap_used_bytes':psutil.swap_memory().used}
                if len(samples)%10==0:
                    try: row['zram0']=parse_zram_mm_stat(Path('/sys/block/zram0/mm_stat').read_text())
                    except (OSError,ValueError) as error: failures.append('zram_observation_error: '+repr(error))
                samples.append(row); telemetry.write(json.dumps(row)+'\n'); telemetry.flush()
                if row['system_used_bytes']>6_500_000_000 or thermal>=80 or time.monotonic()-started>3600:
                    failures.append('resource_or_duration_guard'); proc.kill(); break
                time.sleep(.05)
            code=proc.wait(timeout=30)
        records=[]
        if (out/'runs.jsonl').exists():
            records=[json.loads(line) for line in (out/'runs.jsonl').read_text().splitlines() if line.strip()]
        measured=[r for r in records if not r['is_warmup']]
        drivers={}
        for node in devices:
            try:
                drivers[node]=(Path('/sys/class/drm')/Path(node).name/'device/driver').resolve(strict=True).name
            except OSError: pass
        valid=(code==0 and valid_run_contract(records,a.input_tokens,a.output_tokens)
               and bool(npu_driver_nodes(devices,drivers)) and not failures)
        meta.update({'status':'COMPLETED' if valid else 'INCOMPLETE','exit_code':code,
                     'observed_drm_devices':sorted(devices),'failures':failures,
                     'observed_drm_drivers':drivers,
                     'completed_measured_runs':len(measured),
                     'peak_rss_bytes_all':max((s['rss_bytes'] for s in samples),default=None),
                     'peak_system_used_bytes_all':max((s['system_used_bytes'] for s in samples),default=None)})
        (out/'configuration.json').write_text(json.dumps(meta,indent=2)+'\n')
        print(json.dumps(meta,indent=2))
        return 0 if valid else 1


if __name__=='__main__': raise SystemExit(main())
