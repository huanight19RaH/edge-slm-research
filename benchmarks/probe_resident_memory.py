"""Read memory attribution only for this experiment's resident llama-server."""
import datetime
import json
from pathlib import Path


def main():
    records=[]
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit(): continue
        try:
            if (entry/'comm').read_text().strip()!='llama-server': continue
            command=(entry/'cmdline').read_bytes().decode().split('\0')
            if not any(arg.startswith('/home/orangepi/slm_codex_runs/20261209/models/') for arg in command): continue
            memory={}
            for line in (entry/'smaps_rollup').read_text().splitlines()[1:]:
                if ':' not in line: continue
                key,raw=line.split(':',1)
                parts=raw.split()
                if len(parts)==2 and parts[1]=='kB': memory[key+'_bytes']=int(parts[0])*1024
            records.append({'pid':int(entry.name),'memory':memory})
        except (OSError,ValueError): continue
    print(json.dumps({'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      'kind':'smaps_rollup_attribution_snapshot_not_peak','records':records},indent=2))


if __name__=='__main__': main()
