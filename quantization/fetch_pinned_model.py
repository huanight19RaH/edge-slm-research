"""Fetch only manifest-listed model files and verify every expected SHA256."""
import argparse
import hashlib
import json
from pathlib import Path
import datetime


def main():
    from huggingface_hub import snapshot_download
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out-dir',required=True)
    p.add_argument('--receipt',required=True)
    a=p.parse_args()
    root=Path(__file__).resolve().parents[1]
    manifest=json.loads((root/'setup/quantization/model_manifest.json').read_text(encoding='utf-8'))['primary_model']
    path=Path(snapshot_download(manifest['repo_id'],revision=manifest['revision'],
                               allow_patterns=list(manifest['files_sha256']),local_dir=a.out_dir,max_workers=2))
    records={}
    for name,expected in manifest['files_sha256'].items():
        f=path/name
        with f.open('rb') as stream: digest=hashlib.file_digest(stream,'sha256').hexdigest()
        if f.stat().st_size!=expected['bytes'] or digest!=expected['sha256']:
            raise ValueError(f'Pinned model verification failed: {name}')
        records[name]={'bytes':f.stat().st_size,'sha256':digest}
        print(f'Verified {name}',flush=True)
    receipt={'timestamp_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
             'repo_id':manifest['repo_id'],'revision':manifest['revision'],'files':records,
             'status':'ALL_MANIFEST_FILES_VERIFIED'}
    out=Path(a.receipt); out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__': main()
