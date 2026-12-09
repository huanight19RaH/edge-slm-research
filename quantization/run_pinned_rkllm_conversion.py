"""Linux host-only pinned RK3588 W8A8 conversion with input hashes and guard."""
import argparse
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def sha(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()


def build_command(root,model_dir,out,dataset,dtype,max_context=2048):
    if dtype not in ('w8a8','w8a8_g128','w8a8_g256'):
        raise ValueError('Unsupported experiment dtype')
    if max_context<128 or max_context>32768 or max_context%128: raise ValueError('Invalid compile context')
    return [sys.executable,str(root/'setup/quantization/convert_rkllm.py'),
            '--model-dir',str(model_dir.resolve()),'--out-dir',str(out),
            '--platform','rk3588','--dtype',dtype,'--algorithm','normal',
            '--optimization-level','0','--num-npu-core','3','--max-context',str(max_context),
            '--hybrid-rate','0','--dataset',str(dataset),'--device','cpu','--load-dtype','float16']


def main():
    import psutil
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--model-dir',required=True); p.add_argument('--out-dir',required=True)
    p.add_argument('--dtype',choices=['w8a8','w8a8_g128','w8a8_g256'],default='w8a8')
    p.add_argument('--max-context',type=int,default=2048)
    p.add_argument('--allow-local-swap',action='store_true',
                   help='Allow documented host-only swap while retaining emergency headroom')
    a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    version=importlib.metadata.version('rkllm-toolkit')
    if version!='1.3.1': raise ValueError('Expected actual rkllm-toolkit 1.3.1')
    source=json.loads((root/'setup/quantization/model_manifest.json').read_text())['primary_model']
    verified={}
    for name,expected in source['files_sha256'].items():
        file=Path(a.model_dir)/name
        actual=sha(file)
        if actual!=expected['sha256'] or file.stat().st_size!=expected['bytes']:
            raise ValueError('Source verification failed: '+name)
        verified[name]=actual
    dataset=root/'datasets/calibration_pilot_v1.json'
    calibration=json.loads((root/'datasets/calibration_pilot_manifest.json').read_text())
    if sha(dataset)!=calibration['sha256']: raise ValueError('Calibration hash mismatch')
    out=Path(a.out_dir); out.mkdir(parents=True,exist_ok=True)
    if (out/'run_receipt.json').exists(): raise ValueError('Use a fresh output directory')
    command=build_command(root,Path(a.model_dir),out,dataset,a.dtype,a.max_context)
    receipt={'source_revision':source['revision'],'source_file_hashes':verified,
             'quantized_dtype':a.dtype,'hybrid_rate':0,'compiled_max_context':a.max_context,
             'calibration_sha256':calibration['sha256'],'calibration_status':calibration['status'],
             'toolkit_actual_version':version,'command':command,
             'torch_actual_version':importlib.metadata.version('torch'),
             'host_swap_allowed':a.allow_local_swap,
             'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'status':'RUNNING','resource_samples':[]}
    receipt_path=out/'run_receipt.json'
    def save():
        pending=receipt_path.with_suffix('.tmp')
        pending.write_text(json.dumps(receipt,indent=2)+'\n'); pending.replace(receipt_path)
    save()
    env=os.environ.copy(); env['OMP_NUM_THREADS']='4'; env['MKL_NUM_THREADS']='4'
    with (out/'conversion.txt').open('w') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env,start_new_session=True)
        try:
            while proc.poll() is None:
                vm=psutil.virtual_memory()
                try: rss=psutil.Process(proc.pid).memory_info().rss
                except psutil.NoSuchProcess: break
                swap=psutil.swap_memory()
                receipt['resource_samples'].append({'t':time.time(),'available_bytes':vm.available,'rss_bytes':rss,
                                                    'swap_total_bytes':swap.total,'swap_used_bytes':swap.used})
                save()
                stop=(vm.available<1024**3) if not a.allow_local_swap else (
                    (vm.available<256*2**20 and swap.free<2**30) or swap.used>12*2**30)
                if stop:
                    receipt['status']='MEMORY_GUARD_STOPPED'
                    os.killpg(proc.pid,signal.SIGTERM)
                    break
                time.sleep(1)
            try: code=proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid,signal.SIGKILL); code=proc.wait()
            receipt['exit_code']=code
            if receipt['status']=='RUNNING': receipt['status']='COMPLETED' if code==0 else 'FAILED'
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGTERM)
                try: proc.wait(timeout=20)
                except subprocess.TimeoutExpired: os.killpg(proc.pid,signal.SIGKILL); proc.wait()
            save()
    print(receipt['status'],flush=True)
    return 0 if receipt['status']=='COMPLETED' else 1


if __name__=='__main__': raise SystemExit(main())
