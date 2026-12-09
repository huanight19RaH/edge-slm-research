"""Board-only remaining seven cases, preserving completed W8/P512 pilot.

Cancellation waits for the current guarded wrapper to exit, then stops. Never
kill a wrapper alone: it owns native-process monitoring and the shared lock.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import sys
import time

from benchmarks.run_npu_token_benchmark import valid_run_contract, npu_driver_nodes
from benchmarks.streaming_cpu_baseline import write_atomic

RUNTIME_SHA='f25e9b099db08aaacd0a3ac62b4697d3951d6ae61ae41ea09f6702cfa89eb32c'
BINARY_SHA='179466b0215dd1892948766dd9df4819d0eb6a543a211ec2aa4a9e2a28c93edf'
MODELS={'W8A8':('m3_hf_model_w8a8_opt0_rk3588.rkllm','18fb375c37e5973b1b61082071875fe255351e157112820b670b8b046dbfb16d'),
        'G256':('m3_hf_model_w8a8_g256_opt0_rk3588.rkllm','d835f26adfb27ffe162fb0fdc66220a76a915faede51fd991c738a9ce55f02df')}


def remaining_cases():
    return [{'model_key':model,'input_tokens':p,'context_tokens':p+128}
            for model in MODELS for p in (512,1024,2048,4096) if (model,p)!=('W8A8',512)]


def case_command(base,out,case):
    base=Path(base);name,digest=MODELS[case['model_key']];p=case['input_tokens']
    return [sys.executable,'-m','benchmarks.run_npu_token_benchmark',
            '--binary',str(base/'m3_npu_code/m3_token_event_benchmark'),'--model',str(base/name),
            '--sha256',digest,'--prompt',str(base/f'm3_inputs/input_{p}.json'),'--out',str(out),
            '--runtime-lib','/home/orangepi/TeamB_SLM/runtime/rkllm/lib','--expected-runtime-sha',RUNTIME_SHA,
            '--input-tokens',str(p),'--context-tokens',str(p+128),'--output-tokens','128']


def wait_without_killing(child,on_tick=lambda:None,sleep=time.sleep):
    while child.poll() is None:
        on_tick();sleep(1)
    return child.wait()


def verify_completed(directory,p,context,model_sha):
    meta=json.loads((directory/'configuration.json').read_text())
    records=[json.loads(x) for x in (directory/'runs.jsonl').read_text().splitlines() if x.strip()]
    if not (meta['status']=='COMPLETED' and meta['exit_code']==0 and not meta['failures']
            and meta['input_tokens']==p and meta['runtime_context_tokens']==context
            and meta['model_sha256']==model_sha and meta['runtime_library_sha256']==RUNTIME_SHA
            and meta['binary_sha256']==BINARY_SHA and valid_run_contract(records,p,128)
            and npu_driver_nodes(meta['observed_drm_devices'],meta['observed_drm_drivers'])):
        raise ValueError('Case did not satisfy pinned completion contract')
    return meta


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--base',required=True);p.add_argument('--out',required=True)
    p.add_argument('--cases',nargs='+',help='Explicit fresh subset, e.g. W8A8:1024 G256:4096; never retries existing outputs')
    args=p.parse_args()
    import fcntl
    base=Path(args.base);out=Path(args.out)
    if out.exists():raise ValueError('Fresh sequence output required')
    cases=remaining_cases();allowed={f'{c["model_key"]}:{c["input_tokens"]}':c for c in cases}
    if args.cases:
        if len(set(args.cases))!=len(args.cases) or set(args.cases)-set(allowed):raise ValueError('Unknown/duplicate case')
        cases=[allowed[key] for key in args.cases]
    stop_requested=False
    def request_stop(signum,frame):
        nonlocal stop_requested
        stop_requested=True
    signal.signal(signal.SIGTERM,request_stop);signal.signal(signal.SIGINT,request_stop)
    with open('/tmp/slm-m3-npu-context.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # Earlier pilot is a prerequisite, never repeated or silently accepted from compile evidence.
        verify_completed(base/'m3_npu_context_w8_p512_v1',512,640,MODELS['W8A8'][1])
        binary=base/'m3_npu_code/m3_token_event_benchmark'
        if hashlib.sha256(binary.read_bytes()).hexdigest()!=BINARY_SHA:raise ValueError('Binary changed')
        manifest=json.loads((base/'m3_inputs/manifest.json').read_text())
        for prompt in manifest['context_cases']:
            if hashlib.sha256((base/'m3_inputs'/prompt['file']).read_bytes()).hexdigest()!=prompt['sha256']:
                raise ValueError('Prompt checksum changed')
        out.mkdir(parents=True)
        receipt={'status':'RUNNING','pid':__import__('os').getpid(),
                 'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
                 'pilot_reference':str(base/'m3_npu_context_w8_p512_v1'),'cases':[],
                 'selected_cases':[f'{c["model_key"]}:{c["input_tokens"]}' for c in cases],
                 'cancellation':'wait for current guarded wrapper; never kill wrapper alone'}
        save=lambda:write_atomic(out/'sequence_receipt.json',receipt)
        save();child=None
        try:
            for case in cases:
                if stop_requested:break
                target=out/f'{case["model_key"]}_input_{case["input_tokens"]}'
                row={**case,'output':str(target),'status':'RUNNING','command':case_command(base,target,case)}
                receipt['cases'].append(row);save()
                with (out/f'{target.name}.console.txt').open('x') as log:
                    child=subprocess.Popen(row['command'],stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT)
                    row['wrapper_pid']=child.pid;save()
                    def tick():
                        if stop_requested and not receipt.get('stop_after_current_case'):
                            receipt['stop_after_current_case']=True;save()
                    row['exit_code']=wait_without_killing(child,on_tick=tick)
                if row['exit_code']!=0:raise RuntimeError('Guarded wrapper failed; inspect raw and native process before retry')
                verify_completed(target,case['input_tokens'],case['context_tokens'],MODELS[case['model_key']][1])
                row['status']='COMPLETED';save();child=None
            receipt['status']=('COMPLETED' if len(receipt['cases'])==len(cases) and all(c['status']=='COMPLETED' for c in receipt['cases'])
                               else 'STOPPED_AFTER_CURRENT_CASE')
        except BaseException as error:
            receipt.update(status='FAILED_PARTIAL',error=repr(error))
            if child is not None and child.poll() is None:
                receipt.update(status='DETACHED_GUARDED_CHILD_STILL_RUNNING',active_wrapper_pid=child.pid)
            raise
        finally:
            receipt['updated_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()


if __name__=='__main__':main()
