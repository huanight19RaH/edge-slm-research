import pytest
from benchmarks.collect_npu_quality import prepare_manifest


def item():return {'id':'eval_001','token_ids':[1,2],'input_tokens':2,'output_limit':96,'reference_answer':'SECRET'}


def test_native_manifest_only_contains_ids_counts_limits_and_token_file(tmp_path):
    path=prepare_manifest([item()],tmp_path)
    text=path.read_text()
    assert 'eval_001\t2\t96\t' in text and 'SECRET' not in text
    assert (tmp_path/'eval_001.tokens.txt').read_text()=='1\n2\n'


def test_manifest_rejects_duplicate_ids_and_unsafe_path_components(tmp_path):
    with pytest.raises(ValueError):prepare_manifest([item(),item()],tmp_path)
    bad=item();bad['id']='../bad'
    with pytest.raises(ValueError):prepare_manifest([bad],tmp_path)
