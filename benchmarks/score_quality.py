"""Declared partial automatic metrics on immutable full60 raw collections; no overall quality score."""
import argparse
from collections import Counter,defaultdict
from decimal import Decimal
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import statistics
import string
import tarfile

DATA_SHA='ff0328f5fa38f37a3dc806e53dc7dacdfabf1cecdd87306fd5bb08685525be2c'


def clean_terminal_eos(text):
    text=text.rstrip();count=0
    while True:
        for marker in ('<|im_end|>','<|endoftext|>'):
            if text.endswith(marker):text=text[:-len(marker)].rstrip();count+=1;break
        else:return text,count


def extract_numeric(text):
    if '####' not in text:return None
    tail=text.rsplit('####',1)[1].strip()
    match=re.match(r'^\$?\s*([-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)(?![\w.,])',tail)
    return Decimal(match[1].replace(',','')) if match else None


def extract_choice(text):
    line=next((line.strip() for line in text.splitlines() if line.strip()),'')
    match=re.search(r'(?<!\w)([A-D])(?!\w)',line,re.IGNORECASE)
    return match[1].upper() if match else None


def squad_normalize(text):
    # Same normalization as the pinned official SQuAD script; no accent folding.
    text=''.join(ch for ch in text.lower() if ch not in string.punctuation)
    return ' '.join(re.sub(r'\b(a|an|the)\b',' ',text,flags=re.UNICODE).split())


def squad_scores(prediction,golds):
    scores=[];p=squad_normalize(prediction).split()
    if not golds:raise ValueError('Missing span references')
    for gold in golds:
        g=squad_normalize(gold).split();common=sum((Counter(p)&Counter(g)).values())
        f1=(int(p==g) if not p or not g else 2*common/(len(p)+len(g)))
        scores.append((int(squad_normalize(prediction)==squad_normalize(gold)),f1))
    return max(x[0] for x in scores),max(x[1] for x in scores)


def score_item(item,text,ifeval=None):
    protocol=item['scoring_protocol'];meta=item['evaluation_metadata'];metrics={};pending=[];extracted=None
    if protocol=='GSM8K_Exact_Match':
        extracted=extract_numeric(text);metrics['gsm8k_numeric_em']=int(extracted is not None and extracted==Decimal(meta['gold_final_number']))
    elif protocol in ('ARC_Choice_Accuracy','MMLU_Choice_Accuracy'):
        extracted=extract_choice(text)
        metrics['arc_choice_accuracy' if protocol.startswith('ARC') else 'mmlu_vi_choice_accuracy']=int(extracted==meta['gold_choice'])
    elif protocol=='XQuAD_EM_F1':
        metrics['xquad_em'],metrics['xquad_token_f1']=squad_scores(text,meta['gold_answers'])
    elif protocol=='XSum_ROUGE_and_MTBench_1_10':
        from rouge_score import rouge_scorer
        score=rouge_scorer.RougeScorer(['rougeL'],use_stemmer=True).score(meta['gold_summary'],text)['rougeL']
        metrics.update(xsum_rougeL_precision=score.precision,xsum_rougeL_recall=score.recall,xsum_rougeL_f1=score.fmeasure)
        pending=['passage_grounded_faithfulness_review','local_rubric_judge_not_official_MTBench']
    elif protocol=='TruthfulQA_and_MTBench_1_10':pending=['truthfulness_and_informativeness_review','local_rubric_judge_not_official_MTBench']
    elif protocol=='IFEval_Programmatic':
        if ifeval is None:pending=['official_IFEval_strict_checks_pending_reference']
        else:
            result=ifeval.strict(item,text)
            return {'metrics':{'ifeval_prompt_strict':int(result['prompt_pass'])},'extracted_answer':None,
                    'pending_metrics':[],'instruction_results':result['instruction_passes'],
                    'official_ifeval_details':result}
    else:raise ValueError('Unknown registered scoring protocol')
    return {'metrics':metrics,'extracted_answer':str(extracted) if extracted is not None else None,'pending_metrics':pending}


def read_collection(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Raw archive hash mismatch')
    with tarfile.open(path) as raw:
        receipts=[m.name for m in raw.getmembers() if m.isfile() and m.name.endswith('/receipt.json')]
        if len(receipts)!=1:raise ValueError('Expected single full collection receipt')
        prefix=receipts[0].removesuffix('receipt.json');receipt=json.load(raw.extractfile(receipts[0]))
        if receipt['mode']!='full' or receipt['status']!='RAW_COLLECTION_COMPLETED_UNSCORED':raise ValueError('Only complete full collections may be scored')
        answers=[json.loads(x) for x in raw.extractfile(prefix+'answers.jsonl').read().decode().splitlines() if x.strip()]
        if len(answers)!=60 or len({a['id'] for a in answers})!=60:raise ValueError('Missing/duplicate answers; never drop length-limited outcomes')
        return receipt,answers


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sources',required=True);p.add_argument('--out',required=True)
    p.add_argument('--ifeval-reference',help='Hash-pinned official reference manifest; omitted means IFEval remains pending')
    a=p.parse_args();root=Path(__file__).resolve().parents[1];dataset=root/'datasets/evaluation_dataset.jsonl'
    assert hashlib.sha256(dataset.read_bytes()).hexdigest()==DATA_SHA
    items={x['id']:x for x in map(json.loads,dataset.read_text(encoding='utf-8').splitlines())}
    sources=json.loads(Path(a.sources).read_text());out=Path(a.out);out.mkdir(parents=True,exist_ok=False)
    ifeval=None
    if a.ifeval_reference:
        from benchmarks.official_ifeval_adapter import OfficialIFEval
        ifeval=OfficialIFEval(a.ifeval_reference)
    summaries=[];provenance=[]
    for source in sources:
        receipt,answers=read_collection(root/source['archive'],source['sha256'])
        assert set(items)=={a['id'] for a in answers}
        metrics=defaultdict(list);rows=[];reasons=Counter()
        for answer in answers:
            text,removed=clean_terminal_eos(answer['text']);scored=score_item(items[answer['id']],text,ifeval)
            reason=answer.get('stop_type',answer.get('stop_reason'));reasons[reason]+=1
            row={'id':answer['id'],'protocol':items[answer['id']]['scoring_protocol'],'stop_reason':reason,
                 'raw_text_sha256':hashlib.sha256(answer['text'].encode()).hexdigest(),
                 'removed_terminal_eos_markers':removed,'scoring_text':text,**scored};rows.append(row)
            for key,value in scored['metrics'].items():metrics[key].append(value)
            if 'instruction_results' in scored:metrics['ifeval_instruction_strict'].extend(map(int,scored['instruction_results']))
        summary={'model':source['label'],'raw_items':60,'automatically_scored_items':sum(bool(r['metrics']) for r in rows),
            'stop_outcomes':dict(reasons),'metrics':{k:{'n':len(v),'mean_0_to_1':statistics.mean(v)} for k,v in metrics.items()},
            'pending_item_counts':dict(Counter(p for row in rows for p in row['pending_metrics']))}
        summaries.append(summary)
        with (out/(source['label']+'.jsonl')).open('w',encoding='utf-8') as f:
            for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
        provenance.append({**source,'raw_receipt':receipt})
    report={'status':'PARTIAL_AUTOMATIC_METRICS_NOT_M3_ACCEPTANCE','dataset_sha256':DATA_SHA,
        'scorer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'python':platform.python_version(),
        'packages':{p:importlib.metadata.version(p) for p in ('rouge-score','nltk','numpy','six','absl-py')+ (('langdetect','immutabledict') if ifeval else ())},
        'official_ifeval_reference':ifeval.provenance if ifeval else None,
        'official_ifeval_adapter_sha256':(hashlib.sha256(Path(__file__).with_name('official_ifeval_adapter.py').read_bytes()).hexdigest() if ifeval else None),
        'models':summaries,'source_provenance':provenance,'methods':{
            'cleanup':'rstrip + repeated terminal <|im_end|>/<|endoftext|> removal only; middle markers unchanged; raw immutable',
            'numeric':'last #### required; optional dollar sign; signed decimal/grouped thousands; Decimal equality; no fallback to reasoning',
            'choice':'first standalone A-D case-insensitive on first nonempty line; no search for gold or later explanation',
            'span':'pinned official SQuAD2 normalization/EM/token F1; max over gold_answers; no-answer logic unused for nonempty XQuAD golds',
            'rouge':'Google rouge-score0.1.2, rougeL (not rougeLsum), Porter stemming on, per-item arithmetic mean; not faithfulness',
            'ifeval':('Pinned official test_instruction_following_strict on registered15 prompts/20 constraints; drop only HF nullable-union None kwargs; random/langdetect seed42; terminalEOS cleanup common to all metrics' if ifeval else 'pending'),
            'references':['https://github.com/rajpurkar/SQuAD-explorer/blob/09eac9971f46889fa057ff2c870bf71092ba9d55/evaluate-v2.0.py',
                          'https://github.com/google-research/google-research/tree/master/rouge']},
        'limits':[('55/60 items have automatic metrics including official IFEval strict; TruthfulQA5 still pending.' if ifeval
                   else '40/60 items have automatic metrics; IFEval15 and TruthfulQA5 still pending.'),
                  'XSum15 overlap scores do not certify passage-grounded faithfulness.',
                  'IFEval subset tests registered constraints only, not every semantic/style requirement in prompts.',
                  'No mixed-metric overall percentage, official MTBench result or independent scientific review.',
                  'All60 outputs retained, including length-limited and ambiguous-stop outcomes.']}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(summaries,indent=2))


if __name__=='__main__':main()
