"""Reversible CPU frequency cap; caller must hold the benchmark lock."""
from contextlib import contextmanager
from pathlib import Path
import subprocess


def sudo_write(path,value):
    subprocess.run(['sudo','-n','tee',str(path)],input=str(value)+'\n',
                   text=True,stdout=subprocess.DEVNULL,check=True)


@contextmanager
def frequency_cap(khz,root=Path('/sys/devices/system/cpu/cpufreq'),write=sudo_write,audit=lambda receipt:None):
    policies=sorted(Path(root).glob('policy[0-9]*'))
    if not policies: raise ValueError('No cpufreq policies available')
    before={p.name:{n:int((p/n).read_text()) for n in ('scaling_min_freq','scaling_max_freq')} for p in policies}
    for p in policies:
        available=[int(v) for v in (p/'scaling_available_frequencies').read_text().split()]
        if khz not in available: raise ValueError('Requested cap not available on '+p.name)
    receipt={'cap_khz':khz,'before':before,'restored':False,'restore_errors':[]}
    audit(receipt)
    try:
        for p in policies:
            write(p/'scaling_min_freq',min(before[p.name]['scaling_min_freq'],khz))
            write(p/'scaling_max_freq',khz)
        receipt['applied']={p.name:{n:int((p/n).read_text()) for n in ('scaling_min_freq','scaling_max_freq')} for p in policies}
        audit(receipt)
        yield receipt
    finally:
        for p in policies:
            for n in ('scaling_max_freq','scaling_min_freq'):
                try: write(p/n,before[p.name][n])
                except Exception as e: receipt['restore_errors'].append({'policy':p.name,'field':n,'error':str(e)})
        receipt['restored']=all(int((p/n).read_text())==v for p in policies for n,v in before[p.name].items())
        audit(receipt)
        if receipt['restore_errors'] or not receipt['restored']:
            raise RuntimeError('CPU frequency restoration failed: '+str(receipt))
