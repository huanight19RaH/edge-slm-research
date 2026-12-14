"""Recreate hash-pinned public scoring references in authoring scratch, never modify raw evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile


def checked_download(url,path,digest):
    if path.exists():
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError('Existing reference changed: '+str(path))
        return
    data=urllib.request.urlopen(url,timeout=60).read()
    if hashlib.sha256(data).hexdigest()!=digest:raise ValueError('Reference download hash mismatch: '+url)
    path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[1];evidence=root/'results/m3_quality_metrics_20261214';out=Path(a.out).resolve();out.mkdir(parents=True,exist_ok=True)
    meta=json.loads((evidence/'official_ifeval_reference.json').read_text())
    for name,entry in meta['files'].items():checked_download(entry['url'],out/'instruction_following_eval'/name,entry['sha256'])
    data=out/'nltk_data';archive=data/'tokenizers/punkt_tab.zip'
    checked_download('https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/tokenizers/punkt_tab.zip',archive,meta['nltk_data']['zip_sha256'])
    english=data/'tokenizers/punkt_tab/english'
    if not english.exists():
        with zipfile.ZipFile(archive) as packed:
            target=archive.parent.resolve()
            for name in packed.namelist():
                if not (target/name).resolve().is_relative_to(target):raise ValueError('Unsafe reference ZIP path')
            packed.extractall(target)
    for name,digest in meta['nltk_data']['english_files_sha256'].items():
        if hashlib.sha256((english/name).read_bytes()).hexdigest()!=digest:raise ValueError('English tokenizer data mismatch')
    (out/'ifeval_reference.json').write_text(json.dumps(meta,indent=2)+'\n')
    squad=json.loads((evidence/'official_span_parity.json').read_text())
    checked_download(squad['url'],out/'squad_evaluate.py',squad['sha256'])
    (out/'squad_reference.json').write_text(json.dumps(squad,indent=2)+'\n')
    print('Pinned official references and tokenizer data verified')


if __name__=='__main__':main()
