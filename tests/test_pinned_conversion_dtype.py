from pathlib import Path
import pytest
from quantization.run_pinned_rkllm_conversion import build_command


@pytest.mark.parametrize('dtype',['w8a8_g128','w8a8_g256'])
def test_grouped_conversion_changes_only_dtype(dtype):
    paths=[Path('/repo'),Path('/model'),Path('/out'),Path('/calibration.json')]
    baseline=build_command(*paths,'w8a8')
    grouped=build_command(*paths,dtype)
    changed=[(a,b) for a,b in zip(baseline,grouped) if a!=b]
    assert changed==[('w8a8',dtype)]
    assert grouped[grouped.index('--hybrid-rate')+1]=='0'
    assert grouped[grouped.index('--max-context')+1]=='2048'


def test_unsupported_w4_is_not_a_replacement():
    with pytest.raises(ValueError,match='dtype'):
        build_command(*[Path('/x')]*4,'w4a16')
