"""Linux per-thread CPU-time and affinity evidence, separate from memory metrics."""
from pathlib import Path
import os
import time


def parse_thread_stat(text):
    fields=text.rsplit(')',1)[1].split()
    return {'cpu_ticks':int(fields[11])+int(fields[12]),'last_cpu':int(fields[36])}


def observe(pid):
    threads={}
    for task in (Path('/proc')/str(pid)/'task').iterdir():
        try:
            row=parse_thread_stat((task/'stat').read_text())
            row['affinity']=sorted(os.sched_getaffinity(int(task.name)))
            threads[task.name]=row
        except (FileNotFoundError,ProcessLookupError): pass
    frequencies={}
    for policy in Path('/sys/devices/system/cpu/cpufreq').glob('policy[0-9]*'):
        frequencies[policy.name]=int((policy/'scaling_cur_freq').read_text())
    return {'unix_ms':time.time()*1000,'threads':threads,'frequency_khz':frequencies}


def active_pinned_cores(samples):
    """Only count positive CPU time with unchanged singleton affinity."""
    active=set(); previous={}
    for sample in samples:
        for tid,row in sample['threads'].items():
            old=previous.get(tid)
            if old and len(row['affinity'])==1 and old['affinity']==row['affinity'] and row['cpu_ticks']>old['cpu_ticks']:
                active.add(row['affinity'][0])
            previous[tid]=row
    return sorted(active)
