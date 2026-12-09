"""Supplementary one-second swap/ZRAM trace for an already-running CPU job."""
import json
from pathlib import Path
import time


def main():
    target='/home/orangepi/slm_codex_runs/20261209/streaming_cpu_baseline.py'
    driver=None
    for item in Path('/proc').iterdir():
        if not item.name.isdigit(): continue
        try:
            args=(item/'cmdline').read_bytes().decode().split('\0')
            if len(args)>1 and args[1]==target: driver=item; break
        except OSError: continue
    if driver is None: raise RuntimeError('No matching active experiment driver')
    while driver.exists():
        values={}
        for line in Path('/proc/meminfo').read_text().splitlines():
            key,value=line.split(':',1)
            if key in ('MemTotal','MemAvailable','SwapTotal','SwapFree','Cached','SReclaimable','Shmem'):
                values[key+'_bytes']=int(value.split()[0])*1024
        zram={}
        for path in Path('/sys/block').glob('zram*/mm_stat'):
            fields=list(map(int,path.read_text().split()))
            zram[path.parent.name]={'orig_data_bytes':fields[0],'compressed_data_bytes':fields[1],
                                    'physical_allocated_bytes':fields[2],'raw_mm_stat':fields}
        print(json.dumps({'unix_ms':time.time()*1000,'monotonic_seconds':time.perf_counter(),
                          'memory':values,'zram':zram}),flush=True)
        time.sleep(1)


if __name__=='__main__': main()
