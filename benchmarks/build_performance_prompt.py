"""Create exactly 256 input tokens including ChatML, using pinned local tokenizer."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    from transformers import AutoTokenizer
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tokenizer-dir',required=True); p.add_argument('--out',required=True)
    a=p.parse_args()
    tokenizer=AutoTokenizer.from_pretrained(a.tokenizer_dir,local_files_only=True)
    prefix='<|im_start|>system\nYou are a concise and accurate assistant.<|im_end|>\n<|im_start|>user\n'
    suffix='<|im_end|>\n<|im_start|>assistant\n'
    body=('Explain the difference between prefill and decode in an offline language model. '
          'Discuss why model weights, the key value cache, and runtime buffers have different memory costs. '
          'Use concrete examples and distinguish measured latency from theoretical estimates. ')*20
    encode=lambda s:tokenizer.encode(s,add_special_tokens=False)
    first,last=encode(prefix),encode(suffix)
    ids=first+encode(body)[:256-len(first)-len(last)]+last
    rendered=tokenizer.decode(ids,skip_special_tokens=False)
    if encode(rendered)!=ids or len(ids)!=256:
        raise ValueError('Exact token roundtrip failed')
    record={'kind':'fixed_english_performance_prompt_not_quality_item','model_repo':'Qwen/Qwen2.5-3B-Instruct',
            'revision':'aa8e72537993ba99e69dfaafa59ed015b17504d1','input_tokens_including_template':256,
            'token_ids':ids,'rendered_text':rendered,
            'sha256_rendered_utf8':hashlib.sha256(rendered.encode()).hexdigest()}
    Path(a.out).write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__': main()
