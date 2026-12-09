"""Summarize complete measured CPU runs; never promote partial runs to baseline."""
import argparse
import csv
import json
from pathlib import Path
import statistics


def distribution(values):
    q1,_,q3=statistics.quantiles(values,n=4,method='inclusive')
    return {'median':statistics.median(values),'q1':q1,'q3':q3,'iqr':q3-q1}


def intertoken_rate(events):
    times=[event['arrival_ms'] for event in events for _ in event['payload'].get('tokens',[])]
    if len(times)!=128 or times[-1]<=times[0]:
        raise ValueError('Need 128 delivered token IDs and positive event duration')
    return 127000/(times[-1]-times[0])


def summarize(records):
    measured=[r for r in records if not r['is_warmup']]
    if len(measured)<5 or any(r['status']!='ok' for r in measured):
        raise ValueError('Need at least five successful non-warmup runs')
    if any(r['ttft_ms'] is None or r['timings']['predicted_n']!=128 for r in measured):
        raise ValueError('Invalid token-event measurement or output token count')
    return {'n':len(measured),'ttft_ms':distribution([r['ttft_ms'] for r in measured]),
            'decode_tokens_per_sec':distribution([r['timings']['predicted_per_second'] for r in measured]),
            'prefill_tokens_per_sec':distribution([r['timings']['prompt_per_second'] for r in measured]),
            'peak_rss_gib':max(r['peak_rss_bytes'] for r in measured)/2**30,
            'peak_system_used_gib':max(r['peak_system_used_bytes'] for r in measured)/2**30,
            'peak_thermal_c':max(r['peak_thermal_c'] for r in measured),
            'status':'complete_for_this_configuration_not_full_milestone_acceptance'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',required=True); p.add_argument('--out',required=True)
    a=p.parse_args()
    result={}
    for quant in ('Q4_K_M','Q8_0'):
        directory=Path(a.input)/quant
        result[quant]=summarize(json.loads((directory/'results.json').read_text(encoding='utf-8')))
        rates=[]
        for record in json.loads((directory/'results.json').read_text(encoding='utf-8')):
            if not record['is_warmup']:
                events=[json.loads(line) for line in (directory/record['source_event_file']).read_text(encoding='utf-8').splitlines()]
                rates.append(intertoken_rate(events))
        result[quant]['intertoken_tokens_per_sec']=distribution(rates)
        result[quant]['configuration']=json.loads((directory/'configuration.json').read_text(encoding='utf-8'))
    out=Path(a.out); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    with out.with_suffix('.csv').open('w',newline='',encoding='utf-8') as stream:
        writer=csv.writer(stream)
        writer.writerow(['quantization','n','ttft_median_ms','ttft_iqr_ms','decode_median_tps','decode_iqr_tps','peak_rss_gib','peak_system_used_gib','peak_temperature_c'])
        for quant,r in result.items():
            writer.writerow([quant,r['n'],r['ttft_ms']['median'],r['ttft_ms']['iqr'],r['decode_tokens_per_sec']['median'],r['decode_tokens_per_sec']['iqr'],r['peak_rss_gib'],r['peak_system_used_gib'],r['peak_thermal_c']])


if __name__=='__main__': main()
