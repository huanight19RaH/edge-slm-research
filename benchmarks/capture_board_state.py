"""Read-only P1-02/P2-02 evidence. Does not alter OS, services or clocks."""
import datetime
import json
import platform
import subprocess
from pathlib import Path


def capture():
    commands = {
        'memory': ['free', '-b'], 'zram': ['zramctl', '--bytes'],
        'swap': ['swapon', '--show', '--bytes'],
        'top_rss': ['ps', '-eo', 'pid,comm,rss', '--sort=-rss'],
        'kernel': ['uname', '-a'], 'driver': ['modinfo', 'rknpu'],
    }
    result = {'timestamp_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'architecture': platform.machine(), 'kind': 'live_snapshot_not_idle_baseline',
              'commands': {}}
    for name, cmd in commands.items():
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            result['commands'][name] = {'command': cmd, 'exit_code': p.returncode,
                                       'stdout': '\n'.join(p.stdout.splitlines()[:20]), 'stderr': p.stderr}
        except (OSError, subprocess.TimeoutExpired) as e:
            result['commands'][name] = {'error': str(e)}
    info = {}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        info[key] = int(value.split()[0]) * 1024
    result['memtotal_bytes'] = info['MemTotal']
    result['memavailable_bytes'] = info['MemAvailable']
    result['system_used_bytes'] = info['MemTotal'] - info['MemAvailable']
    result['conservative_budget_bytes'] = 6_500_000_000
    result['npu_device_present'] = Path('/dev/dri/renderD129').exists()
    result['thermal_millicelsius'] = Path('/sys/class/thermal/thermal_zone0/temp').read_text().strip()
    result['benchmark_permission'] = 'NOT_GRANTED_BY_SNAPSHOT: check competing workload and artifact hash first'
    return result


if __name__ == '__main__':
    print(json.dumps(capture(), indent=2))
