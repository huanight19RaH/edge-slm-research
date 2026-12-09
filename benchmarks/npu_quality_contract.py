"""Provisional raw RKLLM quality-event contract; requires a real SDK pilot.

Pinned header states: NORMAL0, WAITING1 (incomplete UTF8), FINISH2, ERROR3.
The repository demo prints NORMAL text only. WAITING bytes/IDs are preserved
separately, never blindly concatenated into a second copy of NORMAL text.
"""
import math


def decode_native_quality(events,summary,output_limit,eos_ids=(151645,151643)):
    if output_limit not in (96,128,160,256):raise ValueError('Unregistered output cap')
    if (summary.get('return_code')!=0 or summary.get('finished') is not True
            or summary.get('error',False)):
        raise ValueError('Native run did not finish normally')
    normal=[];waiting=[];text=[];waiting_bytes=[];finished=False;last=-1;waiting_count=0
    for e in events:
        state=e['state'];t=e['arrival_ms'];token=e['token_id']
        if state not in (0,1,2,3) or not math.isfinite(t) or t<last:raise ValueError('Invalid callback order/state')
        if type(token) is not int:raise ValueError('Invalid native token ID')
        last=t
        if state==3:raise ValueError('Native callback error')
        if finished:raise ValueError('Callback after finish')
        if state==2:finished=True;continue
        piece=bytes.fromhex(e['text_hex'])
        if state==0:
            text.append(piece)
            if token>=0:normal.append(token)
        elif state==1:
            waiting_count+=1;waiting_bytes.append(piece.hex())
            if token>=0:waiting.append(token)
    if not finished:raise ValueError('Missing FINISH callback')
    if summary.get('callback_tokens')!=len(normal) or len(normal)>output_limit:
        raise ValueError('Normal callback count mismatch/overflow')
    native=summary.get('generate_tokens')
    if type(native) is not int or not 0<=native<=output_limit:raise ValueError('Invalid native generation count')
    observed=[t for t in normal+waiting if t in eos_ids]
    if observed:reason='eos_token_observed'
    elif len(normal)>=output_limit or native>=output_limit-1:
        # The performance pilot reports127 generate tokens for128 callbacks.
        # Keep the boundary ambiguous rather than asserting a reported limit.
        reason='limit_or_eos_at_limit'
    elif waiting:reason='finish_reason_unobserved_with_waiting_tokens'
    else:reason='eos_inferred_below_limit'
    return {'text':b''.join(text).decode('utf-8',errors='strict'),
            'normal_text_hex':b''.join(text).hex(),'normal_token_ids':normal,
            'waiting_token_ids':waiting,'waiting_text_hex_fragments':waiting_bytes,'waiting_events':waiting_count,
            'native_generate_tokens':native,'native_minus_normal_callbacks':native-len(normal),
            'eos_token_ids_observed':observed,'stop_reason':reason,'stop_reason_reported_by_sdk':False,
            'stop_reason_method':'callback state/IDs/cap interpretation; SDK1.3.1 exposes no finish_reason',
            'text_reconstruction':'NORMAL bytes only, joined before UTF8 decode; WAITING retained separately',
            'contract_status':'HOST_TESTED_PENDING_REAL_SDK_PILOT'}
