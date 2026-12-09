from benchmarks.cpu_observation import parse_thread_stat, active_pinned_cores


def test_proc_stat_command_with_spaces_and_parentheses():
    rest=['0']*50; rest[0]='R'; rest[11]='130'; rest[12]='7'; rest[36]='6'
    row=parse_thread_stat('123 (llama worker (6)) '+' '.join(rest))
    assert row=={'cpu_ticks':137,'last_cpu':6}


def test_core_evidence_needs_cpu_time_and_single_core_affinity():
    first={'threads':{'1':{'cpu_ticks':10,'affinity':[0]},'2':{'cpu_ticks':10,'affinity':[1]},'3':{'cpu_ticks':10,'affinity':[2,3]}}}
    last={'threads':{'1':{'cpu_ticks':12,'affinity':[0]},'2':{'cpu_ticks':10,'affinity':[1]},'3':{'cpu_ticks':15,'affinity':[2,3]}}}
    assert active_pinned_cores([first,last])==[0]
