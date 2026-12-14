"""Call hash-pinned official IFEval strict checks, with declared nullable-union cleanup."""
import hashlib
import importlib
import json
from pathlib import Path
import random
import sys

REVISION='e6890f85757dd84e27ca6df2dd30651dafad28e0'


def clean_kwargs(kwargs):
    # HF's nullable union schema adds unrelated None keys to every instruction.
    # Only null keys are omitted; zero/False/empty containers are preserved.
    return [{k:v for k,v in row.items() if v is not None} for row in kwargs]


class OfficialIFEval:
    def __init__(self,reference):
        reference=Path(reference).resolve();self.provenance=json.loads(reference.read_text())
        if self.provenance['revision']!=REVISION:raise ValueError('Unregistered IFEval source revision')
        root=reference.parent;folder=root/'instruction_following_eval'
        for name,meta in self.provenance['files'].items():
            if hashlib.sha256((folder/name).read_bytes()).hexdigest()!=meta['sha256']:raise ValueError('Official source hash mismatch')
        if 'nltk_data' in self.provenance:
            meta=self.provenance['nltk_data'];data=root/'nltk_data'
            if hashlib.sha256((data/'tokenizers/punkt_tab.zip').read_bytes()).hexdigest()!=meta['zip_sha256']:
                raise ValueError('NLTK resource archive hash mismatch')
            for name,digest in meta.get('english_files_sha256',{}).items():
                if hashlib.sha256((data/'tokenizers/punkt_tab/english'/name).read_bytes()).hexdigest()!=digest:
                    raise ValueError('NLTK English tokenizer data changed')
        sys.path.insert(0,str(root))
        import nltk
        nltk.data.path.insert(0,str(root/'nltk_data'))
        self.lib=importlib.import_module('instruction_following_eval.evaluation_lib')
        if Path(self.lib.__file__).resolve()!=folder/'evaluation_lib.py':raise ValueError('Foreign IFEval module already loaded')
        from langdetect import DetectorFactory
        DetectorFactory.seed=42

    def strict(self,item,text):
        meta=item['evaluation_metadata'];kwargs=clean_kwargs(meta['kwargs'])
        if len(kwargs)!=len(meta['instruction_id_list']):raise ValueError('Instruction/kwargs count mismatch')
        random.seed(42)
        inp=self.lib.InputExample(key=int(item['id'].split('_')[-1]),instruction_id_list=meta['instruction_id_list'],
                                  prompt=item['prompt'],kwargs=kwargs)
        result=self.lib.test_instruction_following_strict(inp,{item['prompt']:text})
        return {'prompt_pass':bool(result.follow_all_instructions),
                'instruction_passes':[bool(v) for v in result.follow_instruction_list],
                'instruction_ids':meta['instruction_id_list'],'effective_kwargs':kwargs}
