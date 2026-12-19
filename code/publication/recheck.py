"""Optional online DOI and Scopus source-list recheck. No changes to the audit or frozen data."""
import concurrent.futures as futures, csv, hashlib, io, json, re, sys
import urllib.request as http
from urllib.error import HTTPError
from pathlib import Path
root=Path(__file__).resolve().parents[2]
data=json.loads((root/'audit/records.json').read_text())
records=data['records']
def cite(r):
    u='https://doi.org/'+r['doi']
    class Capture(http.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    try:
        try:resp=http.build_opener(Capture).open(u,timeout=35)
        except HTTPError as e:resp=e
        with resp:
            target=resp.headers.get('Location','')
            ok=resp.code in [301,302,303,307,308] and target.startswith(('http://','https://'))
            return (r['no'],r['doi'],resp.code,ok,target)
    except OSError as ex:return (r['no'],r['doi'],'error',False,str(ex))
if __name__=='__main__':
    bib=(root/'references.bib').read_text()
    assert re.findall(r'^  doi = \{([^}]+)\}',bib,re.M)==[r['doi'] for r in records]
    writer=csv.writer(sys.stdout)
    writer.writerow(['number','doi','resolver_status','resolves','target'])
    with futures.ThreadPoolExecutor(5) as pool:
        rows=list(pool.map(cite,records))
        writer.writerows(rows)
    assert all(r[3] for r in rows),'Some DOI checks failed or timed out. Inspect standard output.'
    if '--scopus' in sys.argv:
        from openpyxl import load_workbook
        with http.urlopen(data['workbook'],timeout=120) as stream:buf=stream.read()
        assert hashlib.sha256(buf).hexdigest()==data['digest'],'Workbook has changed'
        sheet=load_workbook(io.BytesIO(buf),read_only=True,data_only=True).worksheets[0]
        byrow={int(r['row']):r for r in records if r['kind']=='journal'}
        checked=set()
        for i,row in enumerate(sheet.values,1):
            if i not in byrow:continue
            r=byrow[i]
            assert str(r['source_id'])==str(row[0]) and row[4]=='Active' and row[12]=='Journal'
            assert row[1]==r['source_title'] and row[5]==r['coverage'] and not row[6]
            checked.add(i)
        for r in records:
            if r['kind']!='journal':continue
            assert int(r['row']) in checked
            assert any(int(g.split('-')[0])<=r['year']<=int(g.split('-')[-1]) for g in r['coverage'].split(';'))
        print('Source IDs and coverage checked',file=sys.stderr)
