"""Count whitespace-separated prose words including inline symbols and abstract labels."""
import re
from pathlib import Path
root=Path(__file__).resolve().parents[2]
def parts():
    source=(root/'manuscript/manuscript.md').read_text().split('## Declarations')[0]
    for section in re.split('^## ',source,flags=re.M)[1:]:
        heading,body=section.strip().split('\n',1)
        body=body.split('**Keywords')[0]
        body=re.sub(r'\$\$.*?\$\$|<!--.*?-->|^### .*?$|\[\d+\]', ' ',body,flags=re.S|re.M)
        yield heading,body
def count(body):
    return sum(bool(re.search(r'\w',t)) for t in body.split())
def lengths():
    return [count(s) for k,s in parts()]
if __name__=='__main__':
    a=lengths()
    print(a,sum(a),[b-k for k,b in zip(a,[250,900,1200,700,1800,900,1600,1100,500,400])])
    print(len(next(parts())[1].split()))
