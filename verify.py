"""Optional offline integrity check for the supplied release. Uses Python 3 only; never writes."""
import sys, hashlib
from pathlib import Path

def sha(f):
    h=hashlib.sha256()
    with f.open('rb') as source:
        for block in iter(lambda:source.read(1<<20), b''):
            h.update(block)
    return h.hexdigest()

def verify():
    root=Path(__file__).resolve().parent
    index=root/'SHA256SUMS'
    entries={}
    for line in index.read_text(encoding='utf-8').splitlines():
        digest,rel=line.split('  ',1)
        p=root/rel
        if len(digest)!=64 or p.is_symlink() or root not in p.resolve().parents or rel in entries or p==index:
            raise ValueError('Invalid record '+rel)
        entries[rel]=digest
    if sum(i.startswith('bake/')for i in entries)!=1848 or not {'Divide.blend','Divide.mp4','inspect_flow.py','verify.py'}<=set(entries):
        raise ValueError('Incomplete list')
    errors=[]
    for rel,expected in entries.items():
        p=root/rel
        if not p.is_file() or sha(p)!=expected:
            errors.append(rel)
    if errors:
        print('Missing or changed:',len(errors))
        print('\n'.join(errors[:20]))
        return 1
    print('OK',len(entries),'listed files, including 1848 cache entries. Extra files are ignored.')
    return 0

if __name__=='__main__':
    sys.exit(verify())
