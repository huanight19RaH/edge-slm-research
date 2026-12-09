from pathlib import Path
import pytest
from benchmarks.cpu_frequency_guard import frequency_cap


def policy(root, name, minimum, maximum):
    p=root/name; p.mkdir()
    for n,v in {'scaling_min_freq':minimum,'scaling_max_freq':maximum,
                'scaling_governor':'ondemand','scaling_available_frequencies':'408000 1200000 1800000 2256000'}.items():
        (p/n).write_text(str(v))
    return p


def kernel_write(path,value):
    other=path.parent/('scaling_max_freq' if path.name=='scaling_min_freq' else 'scaling_min_freq')
    if path.name=='scaling_min_freq': assert int(value)<=int(other.read_text())
    else: assert int(value)>=int(other.read_text())
    path.write_text(str(value))


def test_cap_releases_pinned_minimum_and_restores_on_child_failure(tmp_path):
    p=policy(tmp_path,'policy0',1800000,1800000)
    with pytest.raises(RuntimeError,match='child failed'):
        with frequency_cap(1200000,tmp_path,kernel_write) as receipt:
            assert int((p/'scaling_max_freq').read_text())==1200000
            assert receipt['before']['policy0']['scaling_min_freq']==1800000
            raise RuntimeError('child failed')
    assert int((p/'scaling_min_freq').read_text())==1800000
    assert int((p/'scaling_max_freq').read_text())==1800000
    assert receipt['restored'] is True


def test_partial_apply_failure_restores_all_policies(tmp_path):
    policies=[policy(tmp_path,'policy0',1800000,1800000),policy(tmp_path,'policy4',408000,2256000)]
    count=0
    def failing(path,value):
        nonlocal count
        count+=1
        if count==3: raise OSError('write failed')
        kernel_write(path,value)
    with pytest.raises(OSError,match='write failed'):
        with frequency_cap(1200000,tmp_path,failing): pass
    assert int((policies[0]/'scaling_min_freq').read_text())==1800000
    assert int((policies[1]/'scaling_max_freq').read_text())==2256000


def test_unsupported_frequency_rejected_before_any_write(tmp_path):
    policy(tmp_path,'policy0',1800000,1800000)
    def forbidden(*args): pytest.fail('must not mutate invalid profile')
    with pytest.raises(ValueError,match='available'):
        with frequency_cap(1300000,tmp_path,forbidden): pass


def test_receipt_is_persisted_before_mutation_and_after_restore(tmp_path):
    policy(tmp_path,'policy0',1800000,1800000)
    snapshots=[]
    def audit(receipt):
        import copy
        snapshots.append(copy.deepcopy(receipt))
    def write(path,value):
        assert snapshots and snapshots[0]['before']['policy0']['scaling_min_freq']==1800000
        kernel_write(path,value)
    with frequency_cap(1200000,tmp_path,write,audit=audit): pass
    assert snapshots[-1]['restored'] is True
