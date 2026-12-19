"""Offline manuscript, reference and publication asset validation."""
import csv, sys, re, hashlib, json
from counts import root,parts,lengths
from PIL import Image
from pathlib import Path
from tables import check
def read(path):return (root/path).read_text()
check()
expected=[250,900,1200,700,1800,900,1600,1100,500,400]
assert lengths()==expected
raw=read('manuscript/manuscript.md')
formatted=read('manuscript/manuscript_formatted.md')
body=raw.split('## Declarations')[0]
abstract=body.split('## Abstract')[1].split('**Keywords')[0]
assert len(abstract.split())==250
assert all('**'+t+'.**' in abstract for t in ('Context','Objective','Method','Results','Conclusion'))
keys=raw.split('**Keywords** — ')[1].splitlines()[0].split(', ')
assert len(keys)==len(set(keys))==6
assert len(re.findall('^## [1-9][.] ',body,re.M))==9
assert not re.search('^[-*] ',body,re.M)
assert not re.search(r'(?i)\b(revolutionary|cutting-edge|delve|underscore|pivotal)\b',body)
n=sum(len(re.findall(r'[.!?](?=\s|$)',s.replace('et al.', 'et al'))) for _,s in parts())
assert sum(expected)/n<25
print('Words by section',lengths(),'total',sum(expected),'excluding abstract',sum(expected[1:]))
print('Keywords',len(keys),'sentence endings',n,'mean words',round(sum(expected)/n,2))
for line in raw.splitlines():
    if line and not line.startswith('<!--'):assert line in formatted,line[:50]
bib=read('references.bib')
rec=json.loads(read('audit/records.json'))['records']
dois=re.findall(r'^  doi = \{([^}]+)\}',bib,re.M)
assert len(set(dois))==len(dois)==bib.count('% VERIFIED')==len(rec)==28
assert len(re.findall(r'^@',bib,re.M))==28
assert [r['doi'] for r in rec]==dois
with open(root/'audit/doi_recheck.csv') as h:
    evidence=list(csv.DictReader(h))
assert [r['doi'] for r in evidence]==dois and all(r['resolves']=='True' for r in evidence)
assert all(r['status']==302 and len(r['claim'])>40 and r['location'] for r in rec)
assert [r['no'] for r in rec]==list(range(1,29))
refs=[int(x) for x in re.findall(r'\[(\d+)\]',body)]
assert list(dict.fromkeys(refs))==list(range(1,29))
assert all(raw.count('https://doi.org/'+d)>=1 for d in dois)
recent=sum(2019<=r['year']<=2026 for r in rec)
journals=[r for r in rec if r['kind']=='journal']
assert recent>=20 and len(journals)>=10 and all(r['source_id'] and r['coverage'] and r['issn'] for r in journals)
print('References',len(dois),'recent',recent,'Scopus journal articles',len(journals),'distinct journals',len(set(r['source_id'] for r in journals)),'DOI redirects',len(evidence))
assert re.findall(r'Figure (\d+)',body)==list('123456')
assert re.findall(r'Table (\d+)',body)==list('12345678')
assert raw.count('Table A.1')==2
assert len(list((root/'tables/publication').glob('table_*.csv')))==9
assert len(list((root/'tables/publication').glob('table_*.tex')))==9
for x in list('12345678')+['A1']:
    assert (root/f'tables/publication/table_{x}.tex').is_file()
    assert '<!-- T'+x+' -->' in raw
    assert '**Table '+x.replace('A1','A.1')+'.**' in formatted
for x in ['figure_'+str(i) for i in range(1,7)]+['graphical_abstract']:
    with Image.open(root/f'figures/{x}.png') as im:
        assert min(im.info['dpi'])>299.9
        im.verify()
    assert (root/f'figures/{x}.pdf').read_bytes().startswith(b'%PDF')
assert re.findall(r'\!\[Figure (\d+)\]',formatted)==list('123456')
assert '<!--' not in formatted
print('PASS consistent manuscript text, 9 tables including notation, 6 figures and 1 graphical abstract with 300 dpi and vector copies')
assert len(re.findall('^## [0-9]+[.] ',read('reviewer_qa.md'),re.M))==12
highlights=[len(s[2:]) for s in read('highlights.md').splitlines() if s.startswith('- ')]
assert len(highlights)==5 and max(highlights)<85
for key in ('Author contributions','Funding','Competing interests','Data availability','Ethics','Artificial intelligence assistance'):
    assert '**'+key+'.**' in raw
assert read('logs/text_overlap.txt').strip().endswith('Total 0')
assert read('tables/hypotheses.csv').strip().splitlines()[1:]==['H1,inconclusive','H2,not supported','H3,not supported']
print('PASS declarations, hypothesis labels, 12 reviewer questions and highlight lengths',highlights)
if (root/'file_tree.txt').exists():
    for row in read('file_tree.txt').splitlines():
        if row:assert (root/row).is_file(),row
    print('PASS file tree from extracted package')

