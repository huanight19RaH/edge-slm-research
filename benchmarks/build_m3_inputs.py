"""Pinned local tokenizer; exact input bins and untruncated quality prompts."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

REVISION='aa8e72537993ba99e69dfaafa59ed015b17504d1'


def compose_ids(prefix,body,suffix,target):
    needed=target-len(prefix)-len(suffix)
    if needed<=0 or len(body)<needed: raise ValueError('Insufficient body or template budget')
    return prefix+body[:needed]+suffix


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    from transformers import AutoTokenizer
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tokenizer-dir',required=True);p.add_argument('--out',required=True)
    a=p.parse_args();root=Path(__file__).resolve().parents[1];out=Path(a.out)
    if out.exists():raise ValueError('Use fresh input directory')
    source=json.loads((root/'setup/quantization/model_manifest.json').read_text(encoding='utf-8'))['primary_model']
    verified={}
    for name,entry in source['files_sha256'].items():
        if 'tokenizer' in name or name in ('config.json','vocab.json','merges.txt'):
            actual=sha(Path(a.tokenizer_dir)/name)
            if actual!=entry['sha256']:raise ValueError('Tokenizer hash mismatch: '+name)
            verified[name]=actual
    tok=AutoTokenizer.from_pretrained(a.tokenizer_dir,local_files_only=True)
    enc=lambda text:tok.encode(text,add_special_tokens=False)
    prefix='<|im_start|>system\nYou are a concise and accurate assistant.<|im_end|>\n<|im_start|>user\n'
    suffix='<|im_end|>\n<|im_start|>assistant\n'
    body=('Explain how an offline language model stores text in its key value cache. '
          'Keep memory units consistent and distinguish observations from predictions. ')*600
    out.mkdir(parents=True);cases=[]
    for n in (512,1024,2048,4096):
        ids=compose_ids(enc(prefix),enc(body),enc(suffix),n);text=tok.decode(ids,skip_special_tokens=False)
        if enc(text)!=ids:raise ValueError('Token roundtrip failed')
        case={'kind':'synthetic_context_memory_probe_not_quality_item','model_repo':source['repo_id'],'revision':REVISION,
              'input_tokens_including_template':n,'runtime_context_tokens':n+128,'output_tokens':128,
              'token_ids':ids,'rendered_text':text,'sha256_rendered_utf8':hashlib.sha256(text.encode()).hexdigest()}
        file=out/f'input_{n}.json';file.write_text(json.dumps(case,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        cases.append({'input_tokens':n,'context_tokens':n+128,'file':file.name,'sha256':sha(file)})
    manifest=json.loads((root/'datasets/dataset_manifest.json').read_text(encoding='utf-8'))
    data=root/manifest['dataset_file']
    if sha(data)!=manifest['dataset_sha256']:raise ValueError('Quality dataset hash mismatch')
    quality=[]
    for line in data.read_text(encoding='utf-8').splitlines():
        item=json.loads(line)
        text=tok.apply_chat_template([{'role':'system','content':'You are a concise and accurate assistant.'},
                                     {'role':'user','content':item['prompt']}],tokenize=False,add_generation_prompt=True)
        ids=enc(text)
        quality.append({'id':item['id'],'category':item['category'],'language':item['language'],
                        'input_tokens':len(ids),'output_limit':item['target_max_tokens'],
                        'token_ids':ids,'rendered_text':text})
    if len(quality)!=60 or len({x['id'] for x in quality})!=60:raise ValueError('Need60 unique quality IDs')
    file=out/'quality_inputs.jsonl';file.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in quality),encoding='utf-8')
    result={'source_revision':REVISION,'tokenizer_files_verified':verified,'context_cases':cases,
            'context_semantics':'Input token bins include ChatML; runtime context additionally reserves128 output tokens',
            'quality_dataset_sha256':sha(data),'quality_input_sha256':sha(file),'quality_items':60,
            'category_counts':dict(Counter(x['category'] for x in quality)),
            'max_quality_input_tokens':max(x['input_tokens'] for x in quality),
            'max_quality_requested_total':max(x['input_tokens']+x['output_limit'] for x in quality),
            'quality_status':'PREPARED_NOT_EXECUTED_OR_SCORED'}
    (out/'manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
