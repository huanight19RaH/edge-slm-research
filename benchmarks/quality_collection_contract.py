"""Pure contracts for M3 raw quality collection; no device execution or scoring."""
from collections import Counter
import json
import time

from benchmarks.streaming_cpu_baseline import validate_context


def quality_payload(item, context_tokens=512):
    """Allowlist model-facing fields so dataset gold never enters the request."""
    tokens=item['token_ids']
    if (not tokens or any(type(token) is not int or token<0 for token in tokens)
            or len(tokens)!=item['input_tokens']):
        raise ValueError('Pinned input token count mismatch')
    limit=item['output_limit']
    if limit not in (96,128,160,256):
        raise ValueError('Unregistered item output limit')
    validate_context(len(tokens),context_tokens,limit)
    return {'prompt':list(tokens),'n_predict':limit,'stream':True,'return_tokens':True,
            'temperature':0,'seed':42,'repeat_penalty':1.1,'cache_prompt':False,'ignore_eos':False}


def validate_quality_inputs(items):
    if len(items)!=60 or len({item['id'] for item in items})!=60:
        raise ValueError('Expected 60 unique quality IDs')
    categories=('logic_reasoning','knowledge_qa','summarization','instruction_following')
    if Counter(item['category'] for item in items)!=Counter({name:15 for name in categories}):
        raise ValueError('Registered category mix changed')
    if Counter(item['language'] for item in items)!=Counter({'vi':10,'en':50}):
        raise ValueError('Registered language mix changed')
    for item in items:
        if not item['rendered_text']: raise ValueError('Missing rendered text for tokenizer check')
        quality_payload(item)


def consume_quality_stream(lines, started, input_tokens, output_limit,
                           clock=time.perf_counter, on_event=lambda event:None):
    """Keep native counts separate from emitted IDs, including natural EOS cases.

    Empty EOS and output-limit stops are quality outcomes. Missing final events,
    prompt truncation and changed input counts are collection failures.
    """
    pieces=[];tokens=[];first_token_ms=first_visible_ms=None;final=None
    for line in lines:
        line=line.decode('utf-8').strip() if isinstance(line,bytes) else line.strip()
        if not line.startswith('data:'): continue
        raw=line[5:].strip()
        if raw=='[DONE]': break
        payload=json.loads(raw);elapsed_ms=(clock()-started)*1000
        on_event({'arrival_ms':elapsed_ms,'payload':payload})
        content=payload.get('content','');ids=payload.get('tokens',[])
        if not isinstance(content,str) or not isinstance(ids,list) or any(type(t) is not int or t<0 for t in ids):
            raise ValueError('Malformed content or token event')
        if ids and first_token_ms is None:first_token_ms=elapsed_ms
        if content and first_visible_ms is None:first_visible_ms=elapsed_ms
        pieces.append(content);tokens.extend(ids)
        if payload.get('stop'):
            final=payload
            break
    if final is None:raise ValueError('Stream ended without final stop event')
    if final.get('truncated') is not False:raise ValueError('Prompt truncation status not verified')
    if final.get('tokens_evaluated')!=input_tokens:raise ValueError('Unexpected evaluated prompt count')
    native_count=final.get('tokens_predicted')
    if type(native_count) is not int or not 0<=native_count<=output_limit:
        raise ValueError('Invalid native output count')
    if len(tokens)>output_limit:raise ValueError('Emitted token IDs exceed item output limit')
    return {'text':''.join(pieces),'token_ids':tokens,'ttft_ms':first_token_ms,
            'first_visible_text_ms':first_visible_ms,'native_tokens_predicted':native_count,
            'token_count_delta':native_count-len(tokens),'stop_type':final.get('stop_type'),
            'final':final}
