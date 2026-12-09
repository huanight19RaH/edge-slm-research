"""Board-only M3 input-length sweep; each child owns the shared device lock."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from benchmarks.streaming_cpu_baseline import write_atomic,parse_zram_mm_stat,validate_context


def main():
    import fcntl
    import psutil
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('inputs','server','models','out'):p.add_argument('--'+name,required=True)
    a=p.parse_args();out=Path(a.out)
    if out.exists():raise ValueError('Use fresh sweep output; never overwrite partial attempts')
    manifest=json.loads((Path(a.inputs)/'manifest.json').read_text(encoding='utf-8'))
    if [c['input_tokens'] for c in manifest['context_cases']]!=[512,1024,2048,4096]:raise ValueError('Unexpected input bins')
    for case in manifest['context_cases']:
        file=Path(a.inputs)/case['file']
        if hashlib.sha256(file.read_bytes()).hexdigest()!=case['sha256']:raise ValueError('Prompt hash mismatch')
        validate_context(case['input_tokens'],case['context_tokens'],128)
    out.mkdir(parents=True)
    receipt={'status':'RUNNING','pid':os.getpid(),'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'source_revision':manifest['source_revision'],'cases':[],'limits':'Input bins, not total-context bins;128output reserved'}
    save=lambda:write_atomic(out/'sweep_receipt.json',receipt)
    save()
    with open('/tmp/slm-m3-cpu-sweep.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        try:
            for case in manifest['context_cases']:
                target=out/f'input_{case["input_tokens"]}'
                command=[sys.executable,'-m','benchmarks.streaming_cpu_baseline','--server',a.server,'--models',a.models,
                         '--prompt',str(Path(a.inputs)/case['file']),'--out',str(target),'--threads','8','--threads-batch','8',
                         '--cpu-strict','--frequency-cap-khz','1200000','--poll','0','--input-tokens',str(case['input_tokens']),
                         '--context-tokens',str(case['context_tokens']),'--request-timeout-sec','1800']
                record={**case,'status':'RUNNING','command':command};receipt['cases'].append(record);save()
                with (out/f'input_{case["input_tokens"]}.console.txt').open('w') as log, (out/f'input_{case["input_tokens"]}.ambient.jsonl').open('w') as raw:
                    child=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL)
                    record['child_pid']=child.pid;save();started=time.monotonic()
                    try:
                        while child.poll() is None:
                            vm=psutil.virtual_memory();temp=float(Path('/sys/class/thermal/thermal_zone0/temp').read_text())/1000
                            sample={'unix_ms':time.time()*1000,'system_used_bytes':vm.total-vm.available,
                                    'memavailable_bytes':vm.available,'swap_used_bytes':psutil.swap_memory().used,
                                    'thermal_c':temp,'zram0':parse_zram_mm_stat(Path('/sys/block/zram0/mm_stat').read_text())}
                            raw.write(json.dumps(sample)+'\n');raw.flush()
                            if sample['system_used_bytes']>6500000000 or temp>=80 or time.monotonic()-started>10800:
                                record['status']='RESOURCE_OR_TIME_GUARD_STOPPED';child.send_signal(signal.SIGTERM);break
                            time.sleep(1)
                        code=child.wait(timeout=45)
                    finally:
                        if child.poll() is None:
                            child.send_signal(signal.SIGTERM);child.wait(timeout=45)
                    record['exit_code']=code
                if code!=0 or record['status']!='RUNNING':raise RuntimeError('Context child did not complete cleanly')
                for q in ('Q4_K_M','Q8_0'):
                    runs=json.loads((target/q/'results.json').read_text(encoding='utf-8'))
                    if len(runs)!=6 or any(r['status']!='ok' or r['active_pinned_cores']!=list(range(8)) for r in runs):raise ValueError('Incomplete CPU case')
                if not json.loads((target/'frequency_profile.json').read_text())['restored']:raise ValueError('Frequency not restored')
                record['status']='COMPLETED';save()
            receipt['status']='COMPLETED'
        except BaseException as error:
            receipt['status']='INCOMPLETE';receipt['error']=repr(error);raise
        finally:save()
    return 0


if __name__=='__main__':raise SystemExit(main())
