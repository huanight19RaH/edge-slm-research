"""Resident llama-server CPU baseline with loopback token-event TTFT and raw logs.

Execute on the board only. Launches/terminates only its own server child, never
unrelated services. Uses a shared advisory lock and a conservative memory guard.
"""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import threading
import time
import urllib.request
import urllib.error


def consume_stream(lines, started, clock=time.perf_counter, on_event=lambda event:None):
    first_token_ms=first_visible_ms=None
    final=None
    for line in lines:
        line=line.decode('utf-8').strip() if isinstance(line,bytes) else line.strip()
        if not line.startswith('data:'): continue
        raw=line[5:].strip()
        if raw=='[DONE]': break
        payload=json.loads(raw)
        elapsed_ms=(clock()-started)*1000
        on_event({'arrival_ms':elapsed_ms,'payload':payload})
        if payload.get('tokens') and first_token_ms is None:
            first_token_ms=elapsed_ms
        if payload.get('content') and first_visible_ms is None:
            first_visible_ms=elapsed_ms
        if payload.get('stop'): final=payload
    if final is None: raise ValueError('Stream ended without final stop event')
    if first_token_ms is None: raise ValueError('No token-id event; TTFT cannot be certified')
    return {'ttft_ms':first_token_ms,'first_visible_text_ms':first_visible_ms,'final':final}


def thermal():
    return float(Path('/sys/class/thermal/thermal_zone0/temp').read_text())/1000


def wait_cool(timeout=300):
    start=time.monotonic()
    while thermal()>=55:
        if time.monotonic()-start>timeout: raise RuntimeError('Cooldown gate not reached')
        time.sleep(2)


def write_atomic(path,payload):
    pending=path.with_suffix(path.suffix+'.tmp')
    pending.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    pending.replace(path)


def run_configuration(args,model,output):
    import psutil
    output.mkdir(parents=True,exist_ok=True)
    if (output/'results.json').exists(): raise ValueError('Use a new output directory; results already exist')
    wait_cool()
    memory=psutil.virtual_memory()
    projected=memory.total-memory.available+Path(model['path']).stat().st_size+int(.65*2**30)
    if projected>6_500_000_000: raise RuntimeError('Preflight projected RAM exceeds 6.5 GB SI')
    prompt=json.loads(Path(args.prompt).read_text(encoding='utf-8'))
    if len(prompt['token_ids'])!=256: raise ValueError('Exactly 256 prompt IDs required')
    command=[args.server,'--model',model['path'],'--ctx-size','512','--threads',str(args.threads),
             '--threads-batch',str(args.threads_batch),'--batch-size','256','--ubatch-size','128',
             '--n-gpu-layers','0','--parallel','1','--host','127.0.0.1','--port',str(args.port)]
    records=[]
    meta={'model':model,'command':command,'prompt':prompt,'warmup_runs':1,'measured_runs':args.repeats,
          'kind':'resident_model_uncached_prompt_loopback_sse_token_event',
          'budget_bytes':6_500_000_000,'sample_interval_ms':50,
          'preflight_memory':{'total_bytes':memory.total,'available_bytes':memory.available,
                              'system_used_bytes':memory.total-memory.available,
                              'swap_used_bytes':psutil.swap_memory().used},
          'runtime_version':subprocess.run([args.server,'--version'],capture_output=True,text=True).stderr,
          'generation_parameters':{'n_predict':128,'temperature':0,'seed':42,'repeat_penalty':1.1,
                                   'cache_prompt':False,'ignore_eos':True,'return_tokens':True},
          'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    write_atomic(output/'configuration.json',meta)
    with (output/'server.log').open('w',encoding='utf-8') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(240):
                if proc.poll() is not None: raise RuntimeError('Server exited during load')
                if psutil.virtual_memory().total-psutil.virtual_memory().available>6_500_000_000:
                    raise RuntimeError('Memory guard exceeded during model load')
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{args.port}/health',timeout=1) as response:
                        if response.status==200: break
                except (urllib.error.URLError,TimeoutError): time.sleep(.5)
            else: raise RuntimeError('Server readiness timeout')
            # Independent tokenizer comparison at the exact server being measured.
            req=urllib.request.Request(f'http://127.0.0.1:{args.port}/tokenize',
                data=json.dumps({'content':prompt['rendered_text'],'add_special':False,'parse_special':True}).encode(),
                headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(req,timeout=30) as response:
                tokenized=json.load(response)['tokens']
            if tokenized!=prompt['token_ids']: raise ValueError('Server tokenizer differs from pinned tokenizer')
            for index in range(args.repeats+1):
                wait_cool()
                event_stop=threading.Event()
                samples=[]
                failures=[]
                def sample():
                    while not event_stop.is_set():
                        vm=psutil.virtual_memory()
                        temp=thermal()
                        try: rss=psutil.Process(proc.pid).memory_info().rss
                        except psutil.NoSuchProcess: break
                        samples.append({'t':time.perf_counter(),'rss_bytes':rss,
                                        'system_used_bytes':vm.total-vm.available,
                                        'memavailable_bytes':vm.available,'thermal_c':temp})
                        if vm.total-vm.available>6_500_000_000 or temp>=80:
                            failures.append('memory_or_80C_guard')
                            write_atomic(output/f'guard-failure-{index:02}.json',
                                         {'reason':failures[-1],'last_sample':samples[-1]})
                            proc.kill()  # Graceful server shutdown can wait on the active stream.
                            break
                        event_stop.wait(.05)
                monitor=threading.Thread(target=sample,daemon=True); monitor.start()
                payload={'prompt':prompt['token_ids'],'n_predict':128,'stream':True,'return_tokens':True,
                         'temperature':0,'seed':42,'repeat_penalty':1.1,'cache_prompt':False,'ignore_eos':True}
                req=urllib.request.Request(f'http://127.0.0.1:{args.port}/completion',
                    data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
                try:
                    with (output/f'events-{index:02}.jsonl').open('w',encoding='utf-8') as raw:
                        def event(event):
                            raw.write(json.dumps(event,ensure_ascii=False)+'\n'); raw.flush()
                        started=time.perf_counter()
                        with urllib.request.urlopen(req,timeout=180) as response:
                            result=consume_stream(response,started,on_event=event)
                        result['wall_ms']=(time.perf_counter()-started)*1000
                finally:
                    event_stop.set(); monitor.join(timeout=5)
                    write_atomic(output/f'telemetry-{index:02}.json',samples)
                if failures: raise RuntimeError(str(failures))
                timings=result['final'].get('timings',{})
                if result['final'].get('truncated'): raise ValueError('Prompt truncated')
                if result['final'].get('tokens_evaluated')!=256: raise ValueError('Unexpected prompt token count')
                if timings.get('predicted_n')!=128: raise ValueError('Unexpected generated token count')
                record={'index':index,'is_warmup':index==0,'ttft_ms':result['ttft_ms'],
                        'first_visible_text_ms':result['first_visible_text_ms'],'wall_ms':result['wall_ms'],
                        'timings':timings,'peak_rss_bytes':max(s['rss_bytes'] for s in samples),
                        'peak_system_used_bytes':max(s['system_used_bytes'] for s in samples),
                        'peak_thermal_c':max(s['thermal_c'] for s in samples),
                        'status':'ok','source_event_file':f'events-{index:02}.jsonl'}
                records.append(record); write_atomic(output/'results.json',records)
                print(json.dumps({'model':model['quantization'],**record}),flush=True)
        finally:
            if proc.poll() is None: proc.terminate()
            try: proc.wait(timeout=15)
            except subprocess.TimeoutExpired: proc.kill(); proc.wait()


def main():
    import fcntl
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--server',required=True); p.add_argument('--models',required=True)
    p.add_argument('--prompt',required=True); p.add_argument('--out',required=True)
    p.add_argument('--repeats',type=int,default=5); p.add_argument('--port',type=int,default=18081)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--threads-batch',type=int,default=2)
    a=p.parse_args()
    if a.repeats<5: p.error('At least five measured repeats required')
    out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    with open('/tmp/slm-research-benchmark.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for model in json.loads(Path(a.models).read_text()):
            with Path(model['path']).open('rb') as source:
                actual=hashlib.file_digest(source,'sha256').hexdigest()
            if actual!=model['sha256']: raise ValueError('Board model checksum mismatch')
            run_configuration(a,model,out/model['quantization'])


if __name__=='__main__': main()
