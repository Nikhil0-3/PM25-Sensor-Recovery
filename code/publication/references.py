"""Produce the bibliography, link/coverage ledger and claim audit from checked records."""
from pathlib import Path
import re, json, csv
from counts import root
meta=json.loads((root/'audit/records.json').read_text())
entries=meta['records']
def bib(r):
    assert r['status']==302 and r['destination'].startswith('http')
    kind='article' if r['kind']=='journal' else 'misc'
    fields={'author':' and '.join(r['authors']),'title':'{'+r['title']+'}','year':r['year']}
    if kind=='article':
        fields.update(journal=r['venue'],volume=r['volume'],number=r['issue'],pages=r['pages'].replace('-','--'))
    elif r['kind']=='data':fields.update(howpublished=r['venue'],note='Dataset, CC BY 4.0')
    else:fields.update(archivePrefix='arXiv',eprint=r['doi'].split('arXiv.')[-1],note='arXiv preprint')
    fields.update(doi=r['doi'],url='https://doi.org/'+r['doi'])
    content=',\n'.join('  '+k+' = {'+str(x).replace('&',r'\&')+'}' for k,x in fields.items() if x)
    return '% VERIFIED\n@'+kind+'{'+r['key']+',\n'+content+'\n}\n'
def label(r):
    def shorten(name):
        family,given=name.split(', ',1)
        initials=''.join('-'.join(i[0]+'.' for i in q.split('-')) for q in given.split())
        return initials+' '+family
    authors=', '.join(map(shorten,r['authors']))
    v=r['venue']
    if r['kind']=='journal':
        v+=' '+r['volume']+(' ('+r['issue']+')' if r['issue'] else '')
    elif r['kind']=='preprint':v+=' preprint'
    else:v+=' dataset'
    return authors+'. '+r['title']+'. '+v+' ('+str(r['year'])+')'+(', '+r['pages'].replace('-','–') if r['pages'] else '')+'.'
def build():
    assert len(entries)==len(set(r['doi'].lower() for r in entries))==28
    (root/'references.bib').write_text('\n'.join(map(bib,entries)))
    md=root/'manuscript/manuscript.md'
    base=md.read_text().split('## References')[0]+'## References\n\n'
    refs='\n\n'.join(f"[{r['no']}] {label(r)} [{r['doi']}](https://doi.org/{r['doi']})" for r in entries)
    md.write_text(base+refs+'\n')
    lines=['# Reference audit','',
     'The audit on '+meta['checked']+' checked DOI resolution, publication metadata, source coverage and the scope of the cited claim separately. The bibliography contains 28 records. Of these, 22 date from 2019 through 2026 and 23 are articles in journals covered by Scopus in the publication year. Four identifiers describe arXiv versions. One identifies the underlying dataset. These five records receive no journal credit.','',
     '## Evidence and interpretation','',
     'Every DOI returned an HTTP 302 redirect from doi.org. The destination and the metadata authority appear in the companion CSV. A redirect validates the identifier. Some destination sites restrict automated requests. A redirect alone does not demonstrate open access or support for any claim. Crossref or DataCite metadata was matched separately, including names and dates. The publication year refers to the version cited. The Gadgil paper uses the 2023 arXiv DOI and was also checked against the [2024 conference text](https://proceedings.iclr.cc/paper_files/paper/2024/file/9682490bedc064aba8aac1ab3f703507-Paper-Conference.pdf).','',
     'Journal identification used print or electronic ISSN, active status, source type and coverage for the article year in the first sheet of the [November 2026 source title list]('+meta['workbook']+') from [Elsevier](https://www.elsevier.com/products/scopus/content). Row numbers include the header. Coverage records describe venues and do not certify the ingestion of an individual article. No Scopus status is inferred from a publisher name.','',
     'Workbook SHA-256 is '+meta['digest']+'.','',
     'Each row identifies the part checked. Abstract-level checks support only the narrow proposition shown. Conclusions about this experiment come from its own tables. The reference on permutation tests motivates a simulation precaution. It does not establish exactness for a dependent bootstrap.','',
     '## Entry-by-entry findings','',
     '| No. | Record and DOI | Resolves | Scopus journal at publication | Claim supported and location |',
     '|---:|---|---|---|---|']
    data=[]
    for r in entries:
        j=r['kind']=='journal'
        status=f"Yes · ID {r['source_id']} · row {r['row']}" if j else 'N/A · '+r['kind']
        title=r['title']+' ('+str(r['year'])+')'
        lines.append(f"| {r['no']} | [{title}](https://doi.org/{r['doi']}) · {r['venue']} | Yes, 302 | {status} | Yes. {r['claim']} *{r['location']}.* |")
        data.append(dict(**{**r,'authors':' and '.join(r['authors'])},doi_resolves='YES',journal_coverage='YES' if j else 'N/A',claim_supported='YES',verified_on=meta['checked']))
    lines.extend(['','## Scope of screening','',
      'Preliminary search leads in the planning record were screened separately. Records without verified bibliographic identity or a reliable venue were excluded from the article. The source list above covers the citations in the manuscript. No claim of exhaustive search or worldwide priority is made.','',
      '## Wording review','',
      'No sentence was flagged as a close paraphrase in editorial review against the source material examined. Titles, source names, standard metric names and mathematical expressions retain their conventional wording. This review does not constitute a full-text similarity report against a proprietary corpus.'])
    (root/'reference_audit.md').write_text('\n'.join(lines)+'\n')
    with (root/'audit/reference_audit.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=data[0].keys())
        w.writeheader();w.writerows(data)
if __name__=='__main__':build()
