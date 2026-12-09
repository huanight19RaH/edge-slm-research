from benchmarks.run_npu_context_sequence import remaining_cases, wait_without_killing, case_command


def test_sequence_keeps_completed_pilot_and_reserves_output():
    cases=remaining_cases()
    assert len(cases)==7
    assert ('W8A8',512) not in [(x['model_key'],x['input_tokens']) for x in cases]
    assert len({(x['model_key'],x['input_tokens']) for x in cases})==7
    assert all(x['context_tokens']==x['input_tokens']+128 for x in cases)
    assert [x['input_tokens'] for x in cases if x['model_key']=='G256']==[512,1024,2048,4096]
    command=case_command('/base','/case',cases[-1])
    assert command[command.index('--input-tokens')+1]=='4096'
    assert command[command.index('--context-tokens')+1]=='4224'


def test_stop_request_does_not_kill_guarded_child():
    class Child:
        def __init__(self):self.polls=iter([None,None,0])
        def poll(self):return next(self.polls)
        def wait(self):return 0
        def kill(self):raise AssertionError('must not kill wrapper')
        def terminate(self):raise AssertionError('must not terminate wrapper')
    ticks=[]
    assert wait_without_killing(Child(),on_tick=lambda:ticks.append('stop_requested'),sleep=lambda _:None)==0
    assert len(ticks)==2
