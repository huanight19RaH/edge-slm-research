"""Read-only Linux resource screen; never launches inference or stops workloads.

A passing resource screen is not proof that Antigravity has released the board.
No process command lines, environment variables or credentials are collected.
"""
import argparse
import datetime
import json
import math
import os
import platform
from pathlib import Path
import time


def evaluate(sample, additional_bytes=4*2**30, budget_bytes=6_500_000_000, max_temp_c=55):
    reasons=[]
    unknown=[]
    if sample.get('architecture') != 'aarch64':
        unknown.append('Target ARM64 architecture not established')
    total=sample.get('memtotal_bytes')
    available=sample.get('memavailable_bytes')
    thermal=sample.get('thermal_c')
    if (not isinstance(total,int) or not isinstance(available,int)
            or not 0<=available<=total or total<=0):
        unknown.append('Memory inventory unavailable or invalid')
    else:
        if available < additional_bytes:
            reasons.append('MemAvailable is below planned additional memory')
        if total-available+additional_bytes > budget_bytes:
            reasons.append('Current system use plus planned increment exceeds conservative budget')
    if not isinstance(thermal,(float,int)) or not math.isfinite(thermal) or thermal<0:
        unknown.append('Temperature unavailable or invalid')
    elif thermal>=max_temp_c:
        reasons.append('Temperature above pre-run gate')
    if not sample.get('process_scan_complete'):
        unknown.append('Process inventory incomplete')
    for process in sample.get('processes',[]):
        name=process['name'].casefold()
        if (any(word in name for word in ('llama','llm_demo','rkllm','antigravity'))
                or (name.startswith('python') and process['rss_bytes']>=256*2**20)
                or process['cpu_percent']>=10):
            reasons.append(f'Competing workload candidate PID {process["pid"]} ({process["name"]})')
    status='WAIT' if reasons else ('INCONCLUSIVE' if unknown else 'ELIGIBLE_FOR_OWNERSHIP_CHECK')
    return {'status':status,'launch_authorized':False,'reasons':reasons,'unknown':unknown,
            'additional_bytes_assumption':additional_bytes,'budget_bytes':budget_bytes,
            'budget_policy':'conservative 6.5 GB SI pending team unit reconciliation',
            'next_step':'Wait if busy/unknown; otherwise establish exclusive board use and recheck immediately before inference'}


def scan_processes():
    processes={}
    complete=True
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            stat=(entry/'stat').read_text()
            name=stat.split('(',1)[1].rsplit(')',1)[0]
            fields=stat.rsplit(')',1)[1].split()
            processes[int(entry.name)]={
                'pid':int(entry.name),'name':name,
                'ticks':int(fields[11])+int(fields[12]),
                'start_ticks':int(fields[19]),
                'rss_bytes':max(0,int(fields[21]))*os.sysconf('SC_PAGE_SIZE'),
            }
        except FileNotFoundError:
            pass  # Process exited during the scan.
        except (OSError,ValueError,IndexError):
            complete=False
    return processes,complete


def capture():
    before,ok_before=scan_processes()
    started=time.monotonic()
    time.sleep(1)
    after,ok_after=scan_processes()
    elapsed=time.monotonic()-started
    hz=os.sysconf('SC_CLK_TCK')
    processes=[]
    complete=ok_before and ok_after
    for pid,entry in after.items():
        previous=before.get(pid)
        cpu=0.0
        if previous and previous['start_ticks']==entry['start_ticks']:
            cpu=100*max(0,entry['ticks']-previous['ticks'])/hz/elapsed
        elif pid!=os.getpid():
            complete=False  # New process has no reliable CPU sample yet.
        processes.append({key:entry[key] for key in ('pid','name','rss_bytes')} | {'cpu_percent':round(cpu,2)})
    mem={}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key,value=line.split(':',1)
        mem[key]=int(value.split()[0])*1024
    try:
        thermal=float(Path('/sys/class/thermal/thermal_zone0/temp').read_text())/1000
    except (OSError,ValueError):
        thermal=None
    return {'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'architecture':platform.machine(),
            'memtotal_bytes':mem.get('MemTotal'),'memavailable_bytes':mem.get('MemAvailable'),
            'thermal_c':thermal,'process_scan_complete':complete,
            'processes':sorted(processes,key=lambda p:p['rss_bytes'],reverse=True),
            'cpu_sample_seconds':elapsed,'cpu_percent_unit':'percent of one CPU core'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--additional-gib',type=float,default=4.0,
                        help='Conservative planned RAM increment, not a measured peak')
    args=parser.parse_args()
    if not math.isfinite(args.additional_gib) or args.additional_gib<=0:
        parser.error('--additional-gib must be finite and positive')
    try:
        sample=capture()
        report=evaluate(sample,additional_bytes=int(args.additional_gib*2**30))
        sample['process_count_scanned']=len(sample['processes'])
        # Keep useful audit evidence without recording hundreds of idle threads.
        sample['processes']=[p for p in sample['processes'] if p['rss_bytes']>=64*2**20
                             or p['cpu_percent']>=10
                             or any(w in p['name'].lower() for w in ('llama','llm_demo','rkllm','antigravity'))]
        sample['process_output_filter']='RSS >=64 MiB, CPU >=10% of one core, or known workload name; all processes evaluated before filtering'
        report['snapshot']=sample
    except (OSError,ValueError,KeyError,IndexError) as exc:
        report={'status':'INCONCLUSIVE','launch_authorized':False,'error':type(exc).__name__}
    print(json.dumps(report,indent=2))
    return {'ELIGIBLE_FOR_OWNERSHIP_CHECK':0,'WAIT':2,'INCONCLUSIVE':3}[report['status']]


if __name__=='__main__':
    raise SystemExit(main())
