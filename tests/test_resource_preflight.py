from benchmarks.resource_preflight import evaluate


def idle():
    return {'architecture':'aarch64','memtotal_bytes':8*2**30,'memavailable_bytes':7*2**30,
            'thermal_c':42,'process_scan_complete':True,'processes':[]}


def test_free_ram_does_not_override_busy_python():
    sample=idle()
    sample['processes']=[{'pid':1868,'name':'python3','rss_bytes':3*2**30,'cpu_percent':0}]
    result=evaluate(sample)
    assert result['status']=='WAIT'
    assert any('1868' in r for r in result['reasons'])


def test_busy_board_fails_projected_budget():
    sample=idle()
    sample['memavailable_bytes']=3*2**30
    assert evaluate(sample)['status']=='WAIT'


def test_idle_board_requires_ownership_check():
    result=evaluate(idle())
    assert result['status']=='ELIGIBLE_FOR_OWNERSHIP_CHECK'
    assert result['launch_authorized'] is False


def test_unknown_thermal_or_process_inventory_is_not_ready():
    sample=idle()
    sample['thermal_c']=None
    assert evaluate(sample)['status']=='INCONCLUSIVE'
    sample=idle()
    sample['process_scan_complete']=False
    assert evaluate(sample)['status']=='INCONCLUSIVE'
