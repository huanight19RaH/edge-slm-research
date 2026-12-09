"""Board-only resident Q8/Q4 raw quality collector. Pilot before full collection.

No scoring. Uses a fresh output directory and never resumes partial attempts.
The shared device lock covers hashes, loading, warmup, collection and cleanup.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import signal
import subprocess
import threading
import time
import urllib.error
import urllib.request

from benchmarks.quality_collection_contract import quality_payload, consume_quality_stream, validate_quality_inputs
from benchmarks.streaming_cpu_baseline import build_server_command, parse_zram_mm_stat, thermal, write_atomic

INPUT_SHA='180a8698b57f230305c2323b7817dd68d8e871b2981faa36981bb357404585d3'
SERVER_SHA='13233cc9f27b5c894f64411fa1a09440e901b87529acfb5bc442351fcf928f97'
Q8_SHA='0c3a409bf4b3dc0c0c0b93aa774584effe716d398047fd8fa1a0fd53ddd1a3c2'
Q4_SHA='ae06d8ef12ad18a927cfa1667110f3311a8833518a937158ce16c26324808885'


def select_quality_model(models,quantization):
    expected={'Q8_0':Q8_SHA,'Q4_K_M':Q4_SHA}
    if quantization not in expected:raise ValueError('Unregistered quality model')
    selected=[m for m in models if m['quantization']==quantization]
    if len(selected)!=1 or selected[0]['sha256']!=expected[quantization]:
        raise ValueError('Missing, duplicate or unpinned quality model')
    return selected[0]


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def collect_item(item,out,request):
    if request('tokenize',{'content':item['rendered_text'],'add_special':False,'parse_special':True})['tokens']!=item['token_ids']:
        raise ValueError('Server tokenizer differs from pinned inputs')
    # Input IDs originate in the hash-verified dataset, not arbitrary filenames.
    name=item['id']
    if not name.replace('_','').isalnum():raise ValueError('Unsafe item ID')
    with (out/f'{name}.events.jsonl').open('x',encoding='utf-8') as raw:
        def event(payload):raw.write(json.dumps(payload,ensure_ascii=False)+'\n');raw.flush()
        started=time.perf_counter()
        result=consume_quality_stream(request('completion',quality_payload(item),stream=True),started,
                                      item['input_tokens'],item['output_limit'],on_event=event)
    if result['stop_type'] not in ('eos','limit','word'):
        raise ValueError('Unverified stop reason; inspect preserved raw stream before adapting schema')
    result.update(id=name,input_tokens=item['input_tokens'],output_limit=item['output_limit'],
                  wall_ms=(time.perf_counter()-started)*1000,source_event_file=f'{name}.events.jsonl')
    write_atomic(out/f'{name}.answer.json',result)
    return result


class LifecycleGuard:
    def __init__(self,path,sample=None):
        self.path=path;self.sample=sample or self.board_sample
        self.child=None;self.failures=[];self.lock=threading.Lock();self.stop=threading.Event()
        self.samples=0;self.thread=None

    def board_sample(self):
        import psutil
        vm=psutil.virtual_memory()
        result={'unix_ms':time.time()*1000,'system_used_bytes':vm.total-vm.available,
                'memavailable_bytes':vm.available,'thermal_c':thermal(),'swap_used_bytes':psutil.swap_memory().used}
        if self.child is not None and self.child.poll() is None:
            try:result['rss_bytes']=psutil.Process(self.child.pid).memory_info().rss
            except psutil.NoSuchProcess:pass  # Normal child exit can race the sample.
        if self.samples%10==0:result['zram0']=parse_zram_mm_stat(Path('/sys/block/zram0/mm_stat').read_text())
        return result

    def tick(self):
        with self.lock:
            try:
                row=self.sample();self.samples+=1
                with self.path.open('a',encoding='utf-8') as raw:raw.write(json.dumps(row)+'\n')
                if row['system_used_bytes']>6_500_000_000 or row['thermal_c']>=80:
                    raise RuntimeError('memory_or_80C_guard')
            except Exception as error:
                self.failures.append(repr(error))
                if self.child is not None and self.child.poll() is None:self.child.kill()

    def check(self):
        if self.failures:raise RuntimeError('Lifecycle guard: '+str(self.failures))

    def spawn(self,factory):
        with self.lock:
            self.check();self.child=factory();return self.child

    def __enter__(self):
        self.tick();self.check()
        def loop():
            while not self.stop.wait(.05):
                self.tick()
                if self.failures:break
        self.thread=threading.Thread(target=loop,daemon=True);self.thread.start();return self

    def __exit__(self,*exc):
        self.stop.set();self.thread.join(timeout=5)
        if self.thread.is_alive():raise RuntimeError('Guard thread did not stop')
        if exc[0] is None:self.check()


def cool(guard,timeout=300):
    started=time.monotonic()
    while thermal()>=55:
        guard.check()
        if time.monotonic()-started>timeout:raise RuntimeError('Cooldown gate not reached')
        time.sleep(1)
    guard.check()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('server','models','inputs','warmup','out'):p.add_argument('--'+name,required=True)
    p.add_argument('--pilot-ids',nargs='+',help='Explicit subset; receipt remains PILOT_COMPLETED, never full collection')
    p.add_argument('--port',type=int,default=18081)
    p.add_argument('--quantization',choices=('Q8_0','Q4_K_M'),default='Q8_0')
    args=p.parse_args()
    import fcntl
    import psutil
    from benchmarks.cpu_frequency_guard import frequency_cap
    args.context_tokens=512;args.threads=args.threads_batch=8;args.cpu_strict=True;args.poll=0
    out=Path(args.out);out.mkdir(parents=True,exist_ok=False)
    receipt={'status':'RUNNING','pid':__import__('os').getpid(),'mode':'pilot' if args.pilot_ids else 'full',
             'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'completed_ids':[],
             'quality_scores':None,'sampling':'greedy / repeat_penalty1.1 / naturalEOS / seed42',
             'guards':{'max_system_used_bytes':6500000000,'max_thermal_c':80,'cooldown_c':55,'sampling_ms':50}}
    save=lambda:write_atomic(out/'receipt.json',receipt)
    save()
    def interrupted(signum,frame):raise SystemExit(128+signum)
    signal.signal(signal.SIGTERM,interrupted)
    try:
        with open('/tmp/slm-research-benchmark.lock','w') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            with LifecycleGuard(out/'lifecycle_telemetry.jsonl') as guard:
                if sha(args.inputs)!=INPUT_SHA:raise ValueError('Registered quality input hash changed')
                items=[json.loads(x) for x in Path(args.inputs).read_text(encoding='utf-8').splitlines()]
                validate_quality_inputs(items)
                if args.pilot_ids:
                    if len(set(args.pilot_ids))!=len(args.pilot_ids) or set(args.pilot_ids)-{x['id'] for x in items}:
                        raise ValueError('Unknown or duplicate pilot IDs')
                    items=[x for x in items if x['id'] in args.pilot_ids]
                models=json.loads(Path(args.models).read_text())
                model=select_quality_model(models,args.quantization)
                if sha(model['path'])!=model['sha256']:raise ValueError('Quality model hash mismatch')
                if sha(args.server)!=SERVER_SHA:raise ValueError('Pinned server hash mismatch')
                warmup=json.loads(Path(args.warmup).read_text())
                if len(warmup['token_ids'])!=256:raise ValueError('Expected separate 256-token warmup')
                warmup={**warmup,'id':'warmup','input_tokens':256,'output_limit':96}
                # Warmup has the same tokenizer check; it is never a graded item.
                quality_payload(warmup)
                vm=psutil.virtual_memory()
                if vm.total-vm.available+Path(model['path']).stat().st_size+int(.65*2**30)>6500000000:
                    raise RuntimeError('Projected load exceeds 6.5 GB SI')
                command=build_server_command(args,model)
                receipt.update(model=model,server_sha256=SERVER_SHA,quality_inputs_sha256=INPUT_SHA,
                               warmup_sha256=sha(args.warmup),selected_ids=[x['id'] for x in items],command=command,
                               runtime_version=subprocess.run([args.server,'--version'],capture_output=True,text=True).stderr)
                save();cool(guard)
                with frequency_cap(1200000,audit=lambda data:write_atomic(out/'frequency_profile.json',data)):
                    # A healthy listener must belong to our child, never a pre-existing server.
                    with (out/'server.log').open('x',encoding='utf-8') as log:
                        proc=guard.spawn(lambda:subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT))
                        def request(endpoint,payload,stream=False):
                            guard.check()
                            if proc.poll() is not None:raise RuntimeError('Owned server exited')
                            req=urllib.request.Request(f'http://127.0.0.1:{args.port}/{endpoint}',
                                data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
                            if stream:
                                def lines():
                                    with urllib.request.urlopen(req,timeout=1800) as response:
                                        yield from response
                                return lines()
                            with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)
                        try:
                            for _ in range(240):
                                guard.check()
                                if proc.poll() is not None:raise RuntimeError('Server exited during load')
                                listeners=psutil.Process(proc.pid).net_connections(kind='tcp')
                                owns_port=any(c.status=='LISTEN' and c.laddr.port==args.port for c in listeners)
                                if owns_port:
                                    try:
                                        with urllib.request.urlopen(f'http://127.0.0.1:{args.port}/health',timeout=1) as response:
                                            if response.status==200:break
                                    except (urllib.error.URLError,TimeoutError):pass
                                time.sleep(.5)
                            else:raise RuntimeError('Owned server readiness timeout')
                            cool(guard);collect_item(warmup,out,request);guard.check()
                            with (out/'answers.jsonl').open('x',encoding='utf-8') as answers:
                                for item in items:
                                    cool(guard);result=collect_item(item,out,request);guard.check()
                                    answers.write(json.dumps(result,ensure_ascii=False)+'\n');answers.flush()
                                    receipt['completed_ids'].append(item['id']);save()
                        finally:
                            if proc.poll() is None:proc.terminate()
                            try:proc.wait(timeout=15)
                            except subprocess.TimeoutExpired:proc.kill();proc.wait()
                guard.check()
                frequency=json.loads((out/'frequency_profile.json').read_text())
                actual={name:{field:int((Path('/sys/devices/system/cpu/cpufreq')/name/field).read_text())
                              for field in ('scaling_min_freq','scaling_max_freq')} for name in frequency['before']}
                receipt['frequency_after_cleanup']=actual
                if actual!=frequency['before']:raise RuntimeError('Independent frequency restoration check failed')
                if len(receipt['completed_ids'])!=len(items):raise RuntimeError('Incomplete collection')
        receipt['status']='PILOT_COMPLETED' if args.pilot_ids else 'RAW_COLLECTION_COMPLETED_UNSCORED'
    except BaseException as error:
        receipt.update(status='FAILED_PARTIAL',error=repr(error));save();raise
    finally:
        receipt['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()


if __name__=='__main__':main()
