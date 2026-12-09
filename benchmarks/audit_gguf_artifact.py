"""Read GGUF metadata and hash local artifact without loading model tensors."""
import hashlib
import json
from pathlib import Path
import struct
import sys

SIZES={0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}
FORMATS={0:'B',1:'b',2:'H',3:'h',4:'I',5:'i',6:'f',7:'?',10:'Q',11:'q',12:'d'}


def audit(path):
    path=Path(path)
    def number(handle,fmt):
        return struct.unpack('<'+fmt,handle.read(struct.calcsize(fmt)))[0]
    def string(handle):
        length=number(handle,'Q')
        if length>16*2**20: raise ValueError('Metadata string exceeds audit bound')
        return handle.read(length).decode('utf-8')
    def value(handle,kind,keep=True):
        if kind==8:
            return string(handle)
        if kind==9:
            subtype=number(handle,'I'); count=number(handle,'Q')
            if count>10_000_000: raise ValueError('Metadata array exceeds audit bound')
            if subtype in SIZES: handle.seek(SIZES[subtype]*count,1)
            else:
                for _ in range(count): value(handle,subtype,False)
            return {'array_type':subtype,'count':count}
        if kind not in FORMATS: raise ValueError('Unsupported GGUF metadata type')
        return number(handle,FORMATS[kind])
    result={'path':str(path),'bytes':path.stat().st_size,'metadata':{}}
    with path.open('rb') as f:
        if f.read(4)!=b'GGUF': raise ValueError('Not GGUF')
        result['gguf_version']=number(f,'I')
        result['tensor_count']=number(f,'Q')
        count=number(f,'Q')
        if count>100_000: raise ValueError('Metadata count exceeds audit bound')
        for _ in range(count):
            key=string(f); kind=number(f,'I'); entry=value(f,kind)
            if not key.startswith('tokenizer.') or key in ('tokenizer.ggml.model','tokenizer.chat_template'):
                result['metadata'][key]=entry
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(8*2**20),b''): digest.update(block)
    result['sha256']=digest.hexdigest()
    result['identity_status']='metadata_and_hash_only_not_source_revision_proof'
    return result


if __name__=='__main__':
    print(json.dumps([audit(p) for p in sys.argv[1:]],indent=2))
