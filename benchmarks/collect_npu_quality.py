"""Board-only resident RKLLM raw quality collector; pilot before full collection."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import time

from benchmarks.collect_cpu_quality import LifecycleGuard,INPUT_SHA,sha
from benchmarks.quality_collection_contract import quality_payload,validate_quality_inputs
from benchmarks.npu_quality_contract import decode_native_quality
from benchmarks.run_npu_token_benchmark import scan_drm_devices,npu_driver_nodes
from benchmarks.streaming_cpu_baseline import write_atomic

RUNTIME_SHA='f25e9b099db08aaacd0a3ac62b4697d3951d6ae61ae41ea09f6702cfa89eb32c'
MODEL_SHA={'W8A8':'38fda31f5fa384dfc7abd4ba22b0711473b282693a8ab652e10c7bb4a03cb057',
           'G256':'a50ef33529e21aa96a2ab1d0d575d4fe70a1753467024170c19a5e00074caf7e'}


def prepare_manifest(items,out):
    ids=[x['id'] for x in items]
    if len(set(ids))!=len(ids) or any(not name or not name.replace('_','').isalnum() for name in ids):
        raise ValueError('Unsafe or duplicate manifest ID')
    if any(ch.isspace() for ch in str(out.resolve())):raise ValueError('Native manifest paths cannot contain whitespace')
    for item in items:quality_payload(item)
    rows=[]
    for item in items:
        tokens=out/(item['id']+'.tokens.txt')
        with tokens.open('x',encoding='utf-8',newline='\n') as stream:stream.write(''.join(str(t)+'\n' for t in item['token_ids']))
        rows.append(f'{item["id"]}\t{item["input_tokens"]}\t{item["output_limit"]}\t{tokens.resolve()}\n')
    path=out/'native_manifest.tsv';path.write_text(''.join(rows),encoding='utf-8');return path


def frequencies():
    return {p.name:{field:int((p/field).read_text()) for field in ('scaling_min_freq','scaling_max_freq')}
            for p in Path('/sys/devices/system/cpu/cpufreq').glob('policy*')}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('binary','binary-sha','model','runtime-lib','inputs','warmup','out'):p.add_argument('--'+name,required=True)
    p.add_argument('--format',choices=tuple(MODEL_SHA),required=True)
    p.add_argument('--pilot-ids',nargs='+')
    a=p.parse_args()
    import fcntl
    import psutil
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    receipt={'status':'RUNNING','pid':__import__('os').getpid(),'format':a.format,
        'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'mode':'pilot' if a.pilot_ids else 'full',
        'source_revision':'aa8e72537993ba99e69dfaafa59ed015b17504d1','quality_scores':None,
        'completed_ids':[],'generation':{'top_k':1,'top_p':1,'temperature':0,'repeat_penalty':1.1,
             'ignore_eos_token':False,'skip_special_token':False,'seed':'NOT_EXPOSED_BY_PINNED_SDK','context':512},
        'stop_reason_observability':'SDK_FINISH_has_no_reason; raw states/IDs and labeled inference retained'}
    save=lambda:write_atomic(out/'receipt.json',receipt)
    save();proc=None
    def interrupted(signum,frame):raise SystemExit(128+signum)
    signal.signal(signal.SIGTERM,interrupted)
    try:
        with open('/tmp/slm-research-benchmark.lock','w') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with LifecycleGuard(out/'lifecycle_telemetry.jsonl') as guard:
                if sha(a.inputs)!=INPUT_SHA:raise ValueError('Quality input hash mismatch')
                items=[json.loads(x) for x in Path(a.inputs).read_text(encoding='utf-8').splitlines()];validate_quality_inputs(items)
                if a.pilot_ids:
                    if len(set(a.pilot_ids))!=len(a.pilot_ids) or set(a.pilot_ids)-{x['id'] for x in items}:raise ValueError('Invalid pilot IDs')
                    items=[x for x in items if x['id'] in a.pilot_ids]
                warm=json.loads(Path(a.warmup).read_text());warm.update(id='warmup',input_tokens=256,output_limit=96)
                if len(warm['token_ids'])!=256:raise ValueError('Separate256 warmup required')
                if sha(a.model)!=MODEL_SHA[a.format] or sha(a.binary)!=a.binary_sha:raise ValueError('Pinned model/binary hash mismatch')
                library=Path(a.runtime_lib)/'librkllmrt.so'
                if sha(library)!=RUNTIME_SHA:raise ValueError('Runtime hash mismatch')
                vm=psutil.virtual_memory()
                if vm.total-vm.available+Path(a.model).stat().st_size+int(.65*2**30)>6500000000:raise RuntimeError('Projected RAM exceeds guard')
                manifest=prepare_manifest([warm]+items,out)
                receipt.update(model_path=a.model,model_sha256=MODEL_SHA[a.format],runtime_sha256=RUNTIME_SHA,
                    binary_sha256=a.binary_sha,input_sha256=INPUT_SHA,warmup_sha256=sha(a.warmup),
                    selected_ids=[x['id'] for x in items],frequency_before=frequencies(),
                    collector_source_sha256=sha(__file__),contract_source_sha256=sha(Path(__file__).with_name('npu_quality_contract.py')))
                save();devices=set()
                import os
                env=os.environ.copy();env['LD_LIBRARY_PATH']=str(Path(a.runtime_lib).resolve())
                with (out/'runtime.txt').open('x') as log:
                    proc=guard.spawn(lambda:subprocess.Popen([a.binary,a.model,str(manifest),str(out)],stdout=log,
                        stderr=subprocess.STDOUT,env=env))
                    receipt['native_pid']=proc.pid;save();started=time.monotonic()
                    try:
                        while proc.poll() is None:
                            guard.check();devices.update(scan_drm_devices(proc.pid))
                            if time.monotonic()-started>14400:raise RuntimeError('Whole job duration guard')
                            time.sleep(.1)
                        receipt['exit_code']=proc.wait();guard.check()
                    finally:
                        if proc.poll() is None:proc.terminate()
                        try:proc.wait(timeout=15)
                        except subprocess.TimeoutExpired:proc.kill();proc.wait()
                drivers={}
                for node in devices:
                    try:drivers[node]=(Path('/sys/class/drm')/Path(node).name/'device/driver').resolve(strict=True).name
                    except OSError:pass
                receipt.update(observed_drm_devices=sorted(devices),observed_drm_drivers=drivers)
                if receipt['exit_code']!=0 or not npu_driver_nodes(devices,drivers):raise RuntimeError('Native failure or missing RKNPU evidence')
                native=[json.loads(x) for x in (out/'native_results.jsonl').read_text().splitlines()]
                if [x['id'] for x in native]!=['warmup']+receipt['selected_ids']:raise ValueError('Incomplete native ID set/order')
                with (out/'answers.jsonl').open('x',encoding='utf-8') as answers:
                    for item,row in zip([warm]+items,native):
                        if row['prefill_tokens']!=item['input_tokens']:raise ValueError('Native input mismatch')
                        events=[json.loads(x) for x in (out/(item['id']+'.events.jsonl')).read_text().splitlines()]
                        answer=decode_native_quality(events,row,item['output_limit']);answer.update(id=item['id'],native_summary=row)
                        write_atomic(out/(item['id']+'.answer.json'),answer)
                        if item['id']!='warmup':
                            answers.write(json.dumps(answer,ensure_ascii=False)+'\n');answers.flush()
                            receipt['completed_ids'].append(item['id']);save()
                receipt['frequency_after']=frequencies()
                if receipt['frequency_after']!=receipt['frequency_before']:raise RuntimeError('CPU policy changed during NPU run')
            receipt['status']='PILOT_COMPLETED_RAW_PENDING_REVIEW' if a.pilot_ids else 'RAW_COLLECTION_COMPLETED_UNSCORED'
    except BaseException as error:
        receipt.update(status='FAILED_PARTIAL',error=repr(error));save();raise
    finally:
        # Also cover exceptions between Popen and the inner monitoring try.
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:proc.wait(timeout=15)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
        receipt['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()


if __name__=='__main__':main()
